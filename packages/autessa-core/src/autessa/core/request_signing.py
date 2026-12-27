# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Signed API requests (opt-in): Autessa Identity wire spec v1, "Request signatures".

RFC 9421 HTTP Message Signatures with the ``sig-b1`` suite: ECDSA P-256/SHA-256 and ML-DSA-44 (FIPS 204, pure,
empty context) over the same signature base::

    Signature-Input: a=<params>, b=<params>
    Signature: a=:<P-256 r||s, base64>:, b=:<ML-DSA-44, base64>:
    <params> = ("@method" "@authority" "@path" "@query" "content-digest" "autessa-session");created=<s>;nonce="<b64url 16 bytes>";keyid="<label>";tag="autessa-v1"

The signing side of Autessa's internal identity crypto library (the same code in TypeScript, Python and Java), kept
byte for byte the same and checked against the same cross-language vectors (autessa-identity ``vectors/v1.json``).
Keep the three Autessa libraries (JS, Python, Java) in step.

Needs the ``signing`` extra (``pip install "autessa-core[signing]"``), which adds ``cryptography>=50``.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .errors import AutessaError, ConfigError

REQUEST_SIGNING_KEY_ENV = "AUTESSA_REQUEST_SIGNING_KEY"
SIGNATURE_COMPONENTS = '("@method" "@authority" "@path" "@query" "content-digest" "autessa-session")'
SIGNATURE_TAG = "autessa-v1"
#: The ``Autessa-Session`` value an API-key client signs.
API_KEY_SESSION = "apikey"
SIG_B1 = "sig-b1"

_P256_N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551


def _crypto() -> Any:
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, mldsa
        from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise ConfigError(
            'Signed requests need the "signing" extra: pip install "autessa-core[signing]" '
            f"(cryptography 50 or later, with ML-DSA). {exc}",
            code="INVALID_SIGNING_KEY",
        ) from None
    return hashes, serialization, ec, mldsa, decode_dss_signature


@dataclass(frozen=True)
class SignatureParams:
    created: int
    #: base64url without padding of 16 random bytes (22 characters).
    nonce: str
    keyid: str

    def serialize(self) -> str:
        return (
            f'{SIGNATURE_COMPONENTS};created={self.created};nonce="{self.nonce}";'
            f'keyid="{self.keyid}";tag="{SIGNATURE_TAG}"'
        )


def serialize_signature_params(params: SignatureParams) -> str:
    """One ``Signature-Input`` member's parameters, in the one v1 form (same as ``params.serialize()``)."""
    return params.serialize()


def _ascii_lower(s: str) -> str:
    return re.sub(r"[A-Z]", lambda m: m.group(0).lower(), s)


def _trim_sp_tab(s: str) -> str:
    return s.strip(" \t")


def signature_base(
    *, method: str, authority: str, path: str, query: str, content_digest: str, session: str, params: SignatureParams
) -> str:
    """The RFC 9421 signature base: one line per component, ``@signature-params`` last, joined by LF, no trailing LF.

    ``@authority`` is lowercased, ``@query`` is ``?`` plus the query (``?`` alone when there is none; ``query`` has
    no leading ``?``), field values are trimmed of surrounding spaces and tabs.
    """
    for f in (method, authority, path, query, content_digest, session):
        if any(c in f for c in "\n\r\0"):
            raise ValueError("A signed request part contains a line break or NUL.")
    return "\n".join(
        [
            f'"@method": {method}',
            f'"@authority": {_ascii_lower(authority)}',
            f'"@path": {path}',
            f'"@query": ?{query}',
            f'"content-digest": {_trim_sp_tab(content_digest)}',
            f'"autessa-session": {_trim_sp_tab(session)}',
            f'"@signature-params": {params.serialize()}',
        ]
    )


def content_digest(body: bytes) -> str:
    """``sha-256=:<base64 of SHA-256(body)>:`` (RFC 9530; an empty body is the digest of zero bytes)."""
    return "sha-256=:" + base64.b64encode(hashlib.sha256(body).digest()).decode("ascii") + ":"


def _b64decode_strict(s: Any, name: str) -> bytes:
    if not isinstance(s, str) or not re.fullmatch(r"[A-Za-z0-9+/]*={0,2}", s) or len(s) % 4:
        raise ConfigError(f'The request signing key\'s "{name}" must be standard base64.', code="INVALID_SIGNING_KEY")
    return base64.b64decode(s)


class RequestSigningKey:
    """A client's ``sig-b1`` request-signing key: the 32-byte ML-DSA-44 seed and the 32-byte P-256 private scalar.

    Its public key (P-256 SEC1 uncompressed, then ML-DSA-44) is what the API key's owner registers.
    """

    def __init__(self, mldsa_seed: bytes, ecdsa_p256: bytes) -> None:
        hashes, serialization, ec, mldsa, _ = _crypto()
        if len(mldsa_seed) != 32:
            raise ConfigError("mldsaSeed must be 32 bytes.", code="INVALID_SIGNING_KEY")
        if len(ecdsa_p256) != 32:
            raise ConfigError("ecdsaP256 must be a 32-byte private scalar.", code="INVALID_SIGNING_KEY")
        scalar = int.from_bytes(ecdsa_p256, "big")
        if not 0 < scalar < _P256_N:
            raise ConfigError("ecdsaP256 is not a valid P-256 private scalar.", code="INVALID_SIGNING_KEY")
        self._mldsa_seed = bytes(mldsa_seed)
        self._ec_scalar = bytes(ecdsa_p256)
        self._pq = mldsa.MLDSA44PrivateKey.from_seed_bytes(self._mldsa_seed)
        self._ec = ec.derive_private_key(scalar, ec.SECP256R1())
        ec_pub = self._ec.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
        )
        self._public_key = ec_pub + self._pq.public_key().public_bytes_raw()
        self._label = f"{SIG_B1}." + hashlib.sha384(self._public_key).digest()[:8].hex()

    @classmethod
    def generate(cls) -> RequestSigningKey:
        """A new random key."""
        while True:
            scalar = secrets.token_bytes(32)
            if 0 < int.from_bytes(scalar, "big") < _P256_N:
                return cls(secrets.token_bytes(32), scalar)

    @classmethod
    def from_seeds(cls, mldsa_seed: bytes, ecdsa_p256: bytes) -> RequestSigningKey:
        """From the key's parts (tests, or keys kept elsewhere): the ML-DSA-44 seed and the P-256 scalar."""
        return cls(mldsa_seed, ecdsa_p256)

    @classmethod
    def from_json(cls, text: str) -> RequestSigningKey:
        """From the key file's JSON: ``{"suite":"sig-b1","mldsaSeed":"<base64>","ecdsaP256":"<base64>"}``."""
        try:
            o = json.loads(text)
        except ValueError:
            raise ConfigError("The request signing key is not valid JSON.", code="INVALID_SIGNING_KEY") from None
        if not isinstance(o, dict):
            raise ConfigError("The request signing key must be a JSON object.", code="INVALID_SIGNING_KEY")
        if o.get("suite") != SIG_B1:
            raise ConfigError(f'The request signing key\'s suite must be "{SIG_B1}".', code="INVALID_SIGNING_KEY")
        return cls(_b64decode_strict(o.get("mldsaSeed"), "mldsaSeed"), _b64decode_strict(o.get("ecdsaP256"), "ecdsaP256"))

    @classmethod
    def load(cls, value_or_path: str | os.PathLike[str]) -> RequestSigningKey:
        """The key's JSON text, or the path of a file holding it."""
        v = str(value_or_path).strip()
        if v.startswith("{"):
            return cls.from_json(v)
        try:
            text = Path(v).read_text(encoding="utf-8")
        except OSError as exc:
            raise ConfigError(
                f"Could not read the request signing key file: {exc.strerror or exc}", code="INVALID_SIGNING_KEY"
            ) from None
        return cls.from_json(text)

    def public_key(self) -> bytes:
        """The two-part public key: P-256 SEC1 uncompressed (65 bytes), then ML-DSA-44 (1312 bytes)."""
        return self._public_key

    def public_key_base64(self) -> str:
        """The public key in standard base64: what you register for the API key."""
        return base64.b64encode(self._public_key).decode("ascii")

    def label(self) -> str:
        """``sig-b1.<first 8 bytes of SHA-384 over the public key, hex>``: the ``keyid`` every signature names."""
        return self._label

    def to_json(self) -> str:
        """The key file's JSON. It holds the private key: keep it like a password."""
        return json.dumps(
            {
                "suite": SIG_B1,
                "mldsaSeed": base64.b64encode(self._mldsa_seed).decode("ascii"),
                "ecdsaP256": base64.b64encode(self._ec_scalar).decode("ascii"),
            },
            separators=(",", ":"),
        )

    def sign_halves(self, msg: bytes) -> tuple[bytes, bytes]:
        """Both halves over ``msg``: P-256 ``r || s`` (64 bytes, never DER) and ML-DSA-44 (hedged)."""
        hashes, _, ec, _, decode_dss_signature = _crypto()
        r, s = decode_dss_signature(self._ec.sign(msg, ec.ECDSA(hashes.SHA256())))
        return r.to_bytes(32, "big") + s.to_bytes(32, "big"), self._pq.sign(msg)

    def sign_request(
        self,
        *,
        method: str,
        authority: str,
        path: str,
        query: str,
        body: bytes,
        session: str = API_KEY_SESSION,
        created: int | None = None,
        nonce: bytes | None = None,
    ) -> dict[str, str]:
        """The headers for one request: ``Content-Digest``, ``Autessa-Session``, ``Signature-Input``, ``Signature``.

        ``body`` is the exact bytes sent; ``query`` has no leading ``?``. Each call uses a fresh nonce and
        ``created``, so sign every attempt.
        """
        nonce = secrets.token_bytes(16) if nonce is None else nonce
        if len(nonce) != 16:
            raise ValueError("nonce must be 16 bytes.")
        params = SignatureParams(
            created=int(time.time()) if created is None else created,
            nonce=base64.urlsafe_b64encode(nonce).decode("ascii").rstrip("="),
            keyid=self._label,
        )
        digest = content_digest(body)
        base = signature_base(
            method=method, authority=authority, path=path, query=query, content_digest=digest, session=session,
            params=params,
        )
        a, b = self.sign_halves(base.encode("utf-8"))
        p = params.serialize()
        return {
            "Content-Digest": digest,
            "Autessa-Session": session,
            "Signature-Input": f"a={p}, b={p}",
            "Signature": f"a=:{base64.b64encode(a).decode('ascii')}:, b=:{base64.b64encode(b).decode('ascii')}:",
        }


def generate_request_signing_key() -> RequestSigningKey:
    """A new random request-signing key. Save ``to_json()`` somewhere safe and register ``public_key_base64()``."""
    return RequestSigningKey.generate()


def resolve_request_signing_key(
    option: RequestSigningKey | str | os.PathLike[str] | None, env: Mapping[str, str] | None = None
) -> RequestSigningKey | None:
    """The option's key, else ``AUTESSA_REQUEST_SIGNING_KEY``; None when neither is set."""
    if isinstance(option, RequestSigningKey):
        return option
    value = option if option is not None else (env if env is not None else os.environ).get(REQUEST_SIGNING_KEY_ENV)
    if value is None or str(value).strip() == "":
        return None
    return RequestSigningKey.load(value)


def sign_httpx_request(key: RequestSigningKey, request: Any) -> None:
    """Adds the signature headers to a built ``httpx.Request``, over the bytes it will send.

    Raises ``AutessaError`` with code ``SIGNING_FAILED`` when the request can't be signed; nothing is sent then.
    """
    try:
        body = request.read()
        raw = request.url.raw_path.decode("ascii")
        path, _, query = raw.partition("?")
        authority = request.headers.get("host") or request.url.netloc.decode("ascii")
        headers = key.sign_request(method=request.method, authority=authority, path=path, query=query, body=body)
    except AutessaError:
        raise
    except Exception as exc:
        raise AutessaError(f"Could not sign the request: {exc}", code="SIGNING_FAILED") from exc
    for name, value in headers.items():
        request.headers[name] = value

# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Signed API requests: the cross-language vectors (autessa-identity vectors/v1.json) and the client."""

from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path

import httpx
import pytest
import respx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, mldsa
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from autessa.core import (
    REQUEST_SIGNING_KEY_ENV,
    AsyncAutessaClient,
    AutessaClient,
    ConfigError,
    RequestSigningKey,
    SignatureParams,
    content_digest,
    generate_request_signing_key,
    signature_base,
)

BASE = "https://api.test"
KEY = "kid_test:secret_test"
VECTORS = Path(__file__).parent / "vectors" / "identity-v1.json"
VECTORS_SHA256 = "d472ab54f8414691a61d865f635ccce48895af807fc65771c81d01716d928553"
RAW = VECTORS.read_bytes()
V = json.loads(RAW)


def params_of(member: str) -> SignatureParams:
    m = re.search(r';created=(\d+);nonce="([^"]*)";keyid="([^"]*)"', member)
    assert m, member
    return SignatureParams(created=int(m.group(1)), nonce=m.group(2), keyid=m.group(3))


def members(header: str) -> tuple[str, str | None]:
    i = header.find(", b=")
    return (header[2:], None) if i < 0 else (header[2:i], header[i + 4 :])


def verify_halves(public_key: bytes, base: str, signature: str) -> tuple[bool, bool | None]:
    a, b = members(signature)
    msg = base.encode()
    sig_a = base64.b64decode(a[1:-1])
    k = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), public_key[:65])
    try:
        k.verify(encode_dss_signature(int.from_bytes(sig_a[:32], "big"), int.from_bytes(sig_a[32:], "big")), msg,
                 ec.ECDSA(hashes.SHA256()))
        ok_a = True
    except InvalidSignature:
        ok_a = False
    if b is None:
        return ok_a, None
    try:
        mldsa.MLDSA44PublicKey.from_public_bytes(public_key[65:]).verify(base64.b64decode(b[1:-1]), msg)
        ok_b = True
    except InvalidSignature:
        ok_b = False
    return ok_a, ok_b


def base_for(v: dict, params: SignatureParams) -> str:
    return signature_base(method=v["method"], authority=v["authority"], path=v["path"], query=v["query"],
                          content_digest=v["content_digest"], session=v["session"], params=params)


# -- vectors ----------------------------------------------------------------


def test_vectors_are_the_expected_copy():
    assert hashlib.sha256(RAW).hexdigest() == VECTORS_SHA256
    assert len(V["http_signatures"]) == 15


def test_every_vector_signature_base_byte_for_byte():
    entries = list(V["http_signatures"]) + [s for seq in V["http_signature_sequences"] for s in seq["steps"]]
    checked = 0
    for v in entries:
        a = members(v["signature_input"])[0]
        p = params_of(a)
        if v["signature_base"] is None:
            assert p.serialize() != a  # not the v1 form: we never write it
            continue
        assert p.serialize() == a
        assert base_for(v, p) == v["signature_base"], v["id"] if "id" in v else v
        checked += 1
    assert checked >= 14


def test_vector_signatures_read_as_we_write_them():
    for v in V["http_signatures"]:
        if v["signature_base"] is None or not v["expect"]["valid"] or v["expect"].get("mldsa") != "valid":
            continue
        assert verify_halves(bytes.fromhex(v["trusted_keys"][0]), v["signature_base"], v["signature"]) == (True, True)


def test_sig_b1_label_as_the_vectors():
    b1 = next(x for x in V["labels"] if x["suite"] == "sig-b1")
    assert "sig-b1." + hashlib.sha384(bytes.fromhex(b1["public_key"])).digest()[:8].hex() == b1["label"]


def test_content_digest_as_the_vectors():
    for r in V["rfp"]:
        assert content_digest(bytes.fromhex(r["body"])) == r["content_digest"]


# -- the key ------------------------------------------------------------------


def test_signs_a_request_that_verifies_with_a_fresh_nonce():
    key = generate_request_signing_key()
    assert len(key.public_key()) == 65 + 1312
    assert re.fullmatch(r"sig-b1\.[0-9a-f]{16}", key.label())
    body = b'{"a":1}'
    kw = dict(method="POST", authority="API.Autessa.com:8443", path="/clients/aaf/inspect", query="x=1&y=2", body=body)
    h1, h2 = key.sign_request(**kw), key.sign_request(**kw)
    assert h1["Autessa-Session"] == "apikey"
    assert h1["Content-Digest"] == "sha-256=:" + base64.b64encode(hashlib.sha256(body).digest()).decode() + ":"
    a, b = members(h1["Signature-Input"])
    assert a == b
    p = params_of(a)
    assert p.keyid == key.label()
    assert re.fullmatch(r"[A-Za-z0-9_-]{22}", p.nonce)
    assert params_of(h2["Signature-Input"]).nonce != p.nonce
    base = signature_base(method="POST", authority="api.autessa.com:8443", path="/clients/aaf/inspect",
                          query="x=1&y=2", content_digest=h1["Content-Digest"], session="apikey", params=p)
    assert base.split("\n")[1] == '"@authority": api.autessa.com:8443'
    assert verify_halves(key.public_key(), base, h1["Signature"]) == (True, True)
    changed = base.replace("/clients/aaf/inspect", "/clients/aaf/other")
    assert verify_halves(key.public_key(), changed, h1["Signature"]) == (False, False)


def test_question_mark_alone_without_a_query():
    key = generate_request_signing_key()
    h = key.sign_request(method="GET", authority="api.autessa.com", path="/x", query="", body=b"")
    assert h["Content-Digest"] == "sha-256=:47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU=:"
    base = signature_base(method="GET", authority="api.autessa.com", path="/x", query="",
                          content_digest=h["Content-Digest"], session="apikey", params=params_of(h["Signature-Input"]))
    assert '\n"@query": ?\n' in base
    assert verify_halves(key.public_key(), base, h["Signature"])[0]


def test_key_file_round_trip_as_json_and_path(tmp_path):
    key = generate_request_signing_key()
    text = key.to_json()
    assert json.loads(text)["suite"] == "sig-b1"
    assert RequestSigningKey.load(text).public_key_base64() == key.public_key_base64()
    f = tmp_path / "key.json"
    f.write_text(text)
    assert RequestSigningKey.load(f).label() == key.label()
    assert RequestSigningKey.load(str(f)).label() == key.label()


def test_key_from_seeds_is_deterministic():
    seed, scalar = bytes([7]) * 32, bytes([1]) * 32
    a, b = RequestSigningKey.from_seeds(seed, scalar), RequestSigningKey(seed, scalar)
    assert a.public_key() == b.public_key()
    assert a.public_key()[65:] == mldsa.MLDSA44PrivateKey.from_seed_bytes(seed).public_key().public_bytes_raw()


@pytest.mark.parametrize(
    "text, match",
    [
        ('{"suite":"sig-h1","mldsaSeed":"","ecdsaP256":""}', "suite"),
        ('{"suite":"sig-b1","mldsaSeed":"AAAA","ecdsaP256":"AAAA"}', "32"),
        ("{not json", "JSON"),
        ('{"suite":"sig-b1","mldsaSeed":"not base64!","ecdsaP256":""}', "base64"),
    ],
)
def test_malformed_key_file_is_a_clear_error(text, match):
    with pytest.raises(ConfigError, match=match) as err:
        RequestSigningKey.load(text)
    assert err.value.code == "INVALID_SIGNING_KEY"


# -- the client -----------------------------------------------------------------


def signed_base_of(req: httpx.Request) -> tuple[str, SignatureParams]:
    p = params_of(req.headers["Signature-Input"])
    raw = req.url.raw_path.decode()
    path, _, query = raw.partition("?")
    base = signature_base(method=req.method, authority=req.headers["host"], path=path, query=query,
                          content_digest=req.headers["Content-Digest"], session=req.headers["Autessa-Session"],
                          params=p)
    return base, p


@respx.mock
def test_unset_sends_no_new_headers():
    route = respx.post(f"{BASE}/clients/aaf/inspect").mock(return_value=httpx.Response(200, json={}))
    AutessaClient(KEY, base_url=BASE).request("POST", "/clients/aaf/inspect", json={"a": 1})
    h = route.calls.last.request.headers
    for name in ("Signature", "Signature-Input", "Content-Digest", "Autessa-Session"):
        assert name not in h


@respx.mock
def test_signs_the_exact_bytes_and_every_retry_afresh():
    key = generate_request_signing_key()
    route = respx.post(f"{BASE}/clients/aaf/inspect").mock(
        side_effect=[httpx.Response(503, json={}), httpx.Response(200, json={"ok": True})]
    )
    c = AutessaClient(KEY, base_url=BASE, request_signing_key=key)
    assert c.request("POST", "/clients/aaf/inspect", json={"sessionId": "s1"}, params={"q": "a b"}) == {"ok": True}
    assert route.call_count == 2
    nonces = set()
    for call in route.calls:
        req = call.request
        assert req.headers["Authorization"] == KEY
        assert req.headers["Content-Digest"] == content_digest(req.content)
        base, p = signed_base_of(req)
        nonces.add(p.nonce)
        assert verify_halves(key.public_key(), base, req.headers["Signature"]) == (True, True)
    assert len(nonces) == 2


@respx.mock
def test_reads_the_key_from_the_environment(monkeypatch):
    key = generate_request_signing_key()
    monkeypatch.setenv(REQUEST_SIGNING_KEY_ENV, key.to_json())
    route = respx.get(f"{BASE}/clients/aaf/events").mock(return_value=httpx.Response(200, json={}))
    AutessaClient(KEY, base_url=BASE).request("GET", "/clients/aaf/events")
    assert params_of(route.calls.last.request.headers["Signature-Input"]).keyid == key.label()


def test_bad_key_fails_when_the_client_is_made():
    with pytest.raises(ConfigError) as err:
        AutessaClient(KEY, base_url=BASE, request_signing_key='{"suite":"sig-b1"}')
    assert err.value.code == "INVALID_SIGNING_KEY"


@respx.mock
def test_multipart_body_is_signed_as_sent():
    key = generate_request_signing_key()
    route = respx.post(f"{BASE}/clients/upload").mock(return_value=httpx.Response(200, json={}))
    AutessaClient(KEY, base_url=BASE, request_signing_key=key).request(
        "POST", "/clients/upload", files={"file": ("a.txt", b"hello")}
    )
    req = route.calls.last.request
    assert req.headers["Content-Type"].startswith("multipart/form-data; boundary=")
    assert b"hello" in req.content
    assert req.headers["Content-Digest"] == content_digest(req.content)
    base, _ = signed_base_of(req)
    assert verify_halves(key.public_key(), base, req.headers["Signature"])[0]


@respx.mock
def test_unsigned_storage_calls_stay_unsigned():
    key = generate_request_signing_key()
    route = respx.put("https://bucket.test/obj").mock(return_value=httpx.Response(200))
    AutessaClient(KEY, base_url=BASE, request_signing_key=key).request(
        "PUT", "https://bucket.test/obj", content=b"x", auth=False, raw=True
    )
    assert "Signature" not in route.calls.last.request.headers


@respx.mock
async def test_async_client_signs():
    key = generate_request_signing_key()
    route = respx.post(f"{BASE}/clients/aaf/inspect").mock(return_value=httpx.Response(200, json={}))
    async with AsyncAutessaClient(KEY, base_url=BASE, request_signing_key=key) as c:
        await c.request("POST", "/clients/aaf/inspect", json={"a": 1})
    req = route.calls.last.request
    base, _ = signed_base_of(req)
    assert verify_halves(key.public_key(), base, req.headers["Signature"]) == (True, True)

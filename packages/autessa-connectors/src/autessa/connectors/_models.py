# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from base64 import b64decode
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from typing_extensions import NotRequired, Required, TypedDict

#: How a setup connects. SIGN_IN: each person signs in (OAuth). CLIENT_CREDENTIALS: a client ID and secret get the
#: token. SIGNED_KEY: a private key gets it. API_KEY: a fixed key or token. BASIC: a username and password.
ConnectMethod = Literal["SIGN_IN", "CLIENT_CREDENTIALS", "SIGNED_KEY", "API_KEY", "BASIC"]
AccessLevel = Literal["READ", "WRITE", "PUBLISH", "ADMIN"]


class SetupSettings(TypedDict, total=False):
    """What a setup is made of. Which settings matter depends on ``method``."""

    #: What to call it, usually the service.
    name: Required[str]
    #: Fixed once created.
    method: Required[ConnectMethod]
    #: Where the API is, starting with https://. Request paths are relative to it.
    api_base_url: str | None
    #: SIGN_IN: the address people sign in at.
    authorize_url: str | None
    #: Where tokens come from. Optional when ``script`` defines ``getToken``.
    token_url: str | None
    #: Separated by spaces.
    scopes: str | None
    #: Extra parameters for the sign-in address.
    authorize_params: dict[str, str] | None
    #: Extra fields for the token request.
    token_params: dict[str, str] | None
    #: The client ID, the signed key's issuer, or the username.
    client_id: str | None
    #: How the client ID and secret are sent: in a header (BASIC, the default), in the form, or as a signed key.
    client_auth: Literal["BASIC", "BODY", "SIGNED_KEY"] | None
    #: SIGN_IN: on by default.
    use_pkce: bool | None
    subject: str | None
    audience: str | None
    key_id: str | None
    #: The header the credential goes in (default Authorization).
    header_name: str | None
    #: What comes before the credential in the header (default "Bearer " for Authorization).
    header_prefix: str | None
    #: The client secret, API key or password. Stored encrypted and never returned.
    secret: str | None
    #: PEM, or a Google service account key file. Stored encrypted and never returned.
    private_key: str | None
    #: API_KEY, BASIC and CLIENT_CREDENTIALS: each person gives their own to ``connect``, so the setup holds none.
    own_credentials: bool | None
    #: For a service that asks for a certificate (mutual TLS): PEM with the certificate and its private key.
    client_certificate: str | None
    #: On update: removes the saved certificate.
    remove_client_certificate: bool | None
    #: Custom logic: JavaScript that defines any of signInUrl, getToken and prepareRequest.
    script: str | None


class AccessChange(TypedDict):
    """Who to share with, and what they get.

    ``{"type": "TEAM", "id": team_id, "level": "READ"}``. ``type`` is USER, TEAM,
    ROLE or COMPANY (which needs no id). READ uses it, WRITE also changes it,
    ADMIN also shares it. ``level`` None takes their access away.
    """

    type: Literal["USER", "TEAM", "ROLE", "COMPANY"]
    id: NotRequired[str]
    level: AccessLevel | None


class FormPart(TypedDict):
    """A field (``value``) or a file (``content``) of a form."""

    name: str
    value: NotRequired[str]
    content: NotRequired[bytes]
    file_name: NotRequired[str]
    content_type: NotRequired[str]


class _Model(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, alias_generator=to_camel)


class Setup(_Model):
    """How to connect to one service. The settings are present only if you can change it; the secret and key never are."""

    provider_id: str
    name: str
    method: str
    owner_id: str | None = None
    is_owner: bool = False
    current_user_access_level: str | None = None
    has_secret: bool | None = None
    has_private_key: bool | None = None
    has_client_certificate: bool | None = None
    own_credentials: bool = False
    #: With ``own_credentials``: ``connect`` also needs a ``client_id``.
    needs_client_id: bool = False
    api_base_url: str | None = None
    authorize_url: str | None = None
    token_url: str | None = None
    scopes: str | None = None
    authorize_params: dict[str, str] | None = None
    token_params: dict[str, str] | None = None
    client_id: str | None = None
    client_auth: str | None = None
    use_pkce: bool | None = None
    subject: str | None = None
    audience: str | None = None
    key_id: str | None = None
    header_name: str | None = None
    header_prefix: str | None = None
    script: str | None = None


class Connection(_Model):
    """A connection made with a setup. ``provider_id`` is None when that setup was deleted."""

    connector_id: str
    connector_name: str | None = None
    provider_id: str | None = None
    provider_name: str | None = None
    method: str | None = None
    api_base_url: str | None = None
    #: True when it uses its owner's own key, password or client ID and secret.
    own_credentials: bool = False
    scopes: str | None = None
    owner_id: str | None = None
    is_active: bool = True
    #: True when its owner has to connect it again; ``needs_reconnect_reason`` says why.
    needs_reconnect: bool = False
    needs_reconnect_reason: str | None = None
    #: PRIVATE, SPECIFIC_MEMBER or COMPANY.
    sharing_level: str | None = None
    current_user_access_level: str | None = None


class ConnectResult(_Model):
    """SIGN_IN setups give ``authorization_url`` to open in a browser. Every other method gives the ``connection``."""

    authorization_url: str | None = None
    connection: Connection | None = Field(default=None, alias="connector")


class ServiceResponse(_Model):
    """The service's answer, whatever its status: check ``ok``."""

    status: int
    headers: dict[str, str] = Field(default_factory=dict)
    body: str = ""
    #: ``base64`` when the request asked for a file.
    body_encoding: str | None = None

    @property
    def ok(self) -> bool:
        """True for a 2xx status."""
        return 200 <= self.status < 300

    def data(self) -> Any:
        """The body read as JSON."""
        return json.loads(self.body)

    @property
    def content(self) -> bytes:
        """The body as bytes. Ask for a file with ``binary=True``."""
        return b64decode(self.body) if self.body_encoding == "base64" else self.body.encode()

# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json as _json
from base64 import b64encode
from collections.abc import Mapping, Sequence
from typing import Any, List  # noqa: UP035  (each class has a method named list)

from typing_extensions import Unpack

from autessa.core import AsyncFeature, SyncFeature

from ._models import AccessChange, Connection, ConnectResult, FormPart, ServiceResponse, Setup, SetupSettings

_ROOT = "/autessa_poweruser/connectors"
_TYPE = {"connectorType": "CUSTOM_API"}
# These bodies go out as they are: the client leaves out None, which a service may need to clear a field.
_JSON = {"Content-Type": "application/json"}
_WIRE = {
    "name": "name", "method": "method", "api_base_url": "apiBaseUrl", "authorize_url": "authorizeUrl",
    "token_url": "tokenUrl", "scopes": "scopes", "authorize_params": "authorizeParams", "token_params": "tokenParams",
    "client_id": "clientId", "client_auth": "clientAuth", "use_pkce": "usePkce", "subject": "subject",
    "audience": "audience", "key_id": "keyId", "header_name": "headerName", "header_prefix": "headerPrefix",
    "secret": "secret", "private_key": "privateKey", "own_credentials": "ownCredentials",
    "client_certificate": "clientCertificate", "remove_client_certificate": "removeClientCertificate", "script": "script",
}


def _id(value: str, what: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{what} is required.")
    return value.strip()


def _given(**fields: Any) -> dict[str, Any]:
    return {k: v for k, v in fields.items() if v is not None}


def _setup(settings: Mapping[str, Any]) -> dict[str, Any]:
    unknown = [k for k in settings if k not in _WIRE]
    if unknown:
        raise TypeError(f"Unknown setup setting: {', '.join(unknown)}")
    for needed in ("name", "method"):
        if not settings.get(needed):
            raise ValueError(f"{needed} is required.")
    return _given(**{_WIRE[k]: v for k, v in settings.items()})


def _access(target: dict[str, str], changes: Sequence[AccessChange], replace: bool) -> dict[str, Any]:
    wire = [{"principal": _given(type=c["type"], id=c.get("id")), "level": c["level"]} for c in changes]
    return {**target, "changes": wire, "mode": "REPLACE" if replace else "MERGE"}


def _request_body(connector_id: str, method: str, path: str | None, query: Mapping[str, Any] | None,
                  headers: Mapping[str, str] | None, json: Any, file: bytes | None,
                  form: Sequence[FormPart] | None, binary: bool, timeout_seconds: int | None) -> dict[str, Any]:
    return _given(
        connectorId=_id(connector_id, "connector_id"),
        method=method,
        path=path,
        query=None if query is None else dict(query),
        headers=None if headers is None else dict(headers),
        body=json,
        bodyBase64=None if file is None else b64encode(file).decode(),
        form=None if form is None else [_part(p) for p in form],
        responseEncoding="base64" if binary else None,
        timeoutSeconds=timeout_seconds,
    )


def _part(part: FormPart) -> dict[str, Any]:
    content = part.get("content")
    return _given(name=part["name"], value=part.get("value"), fileName=part.get("file_name"),
                  contentType=part.get("content_type"),
                  contentBase64=None if content is None else b64encode(content).decode())


class Setups:
    """How to connect to each service. Use it as ``connectors.setups``."""

    def __init__(self, feature: Connectors) -> None:
        self._feature = feature

    def list(self) -> List[Setup]:
        """The setups you can use: yours and the ones shared with you."""
        out = self._feature._post("custom-api/setup-list", {})
        return [Setup.model_validate(s) for s in out.get("providers") or []]

    def redirect_url(self) -> str:
        """The redirect (callback) address to register at a service people sign in to."""
        return self._feature._post("custom-api/setup-list", {})["redirectUrl"]

    def get(self, provider_id: str) -> Setup:
        out = self._feature._post("custom-api/setup-get", {"providerId": _id(provider_id, "provider_id")})
        return Setup.model_validate(out["provider"])

    def create(self, **settings: Unpack[SetupSettings]) -> Setup:
        """Creates a setup, private to you until you share it. ``name`` and ``method`` are required."""
        out = self._feature._once("custom-api/setup-create", _setup(settings))
        return Setup.model_validate(out["provider"])

    def update(self, provider_id: str, **settings: Unpack[SetupSettings]) -> Setup:
        """Saves a setup. Give every setting: one you leave out is cleared, except the secret, key and certificate.

        Changing the token address, API address or script needs the secret or key
        again, and people who signed in sign in again.
        """
        body = {**_setup(settings), "providerId": _id(provider_id, "provider_id")}
        out = self._feature._once("custom-api/setup-update", body)
        return Setup.model_validate(out["provider"])

    def delete(self, provider_id: str) -> None:
        """Deletes a setup you own. Connections made with it stop working."""
        self._feature._post("custom-api/setup-delete", {"providerId": _id(provider_id, "provider_id")})

    def share(self, provider_id: str, changes: Sequence[AccessChange], *, replace: bool = False) -> None:
        """Shares a setup, or takes access away. READ lets people connect with it; nobody sees the saved secret or key.

        ``replace=True`` also removes everyone you don't name.
        """
        target = {"providerId": _id(provider_id, "provider_id")}
        self._feature._once("custom-api/set-access", _access(target, changes, replace))


class Connectors(SyncFeature):
    """Connect any service that has an API, and call it with the credential handled for you.

    Example::

        from autessa.connectors import Connectors

        connectors = Connectors()
        for c in connectors.list():
            print(c.connector_name, connectors.request(c.connector_id, "/v2/me").status)
    """

    feature = "connectors"

    def __init__(self, *args: Any, **options: Any) -> None:
        super().__init__(*args, **options)
        #: How to connect to each service.
        self.setups = Setups(self)

    def _post(self, route: str, body: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"{_ROOT}/{route}", json=body) or {}

    # Never retried: a request that timed out may still have reached the service, or made the connection.
    def _once(self, route: str, body: dict[str, Any], timeout: float | None = None) -> dict[str, Any]:
        return self._request("POST", f"{_ROOT}/{route}", headers=_JSON, content=_json.dumps(body).encode(),
                             idempotency_key=False, timeout=timeout) or {}

    def list(self) -> List[Connection]:
        """The connections you can use."""
        out = self._post("all", _TYPE)
        return [Connection.model_validate(c) for c in out.get("connectors") or []]

    def get(self, connector_id: str) -> Connection:
        out = self._post("get", {**_TYPE, "connectorId": _id(connector_id, "connector_id")})
        return Connection.model_validate(out["connector"])

    def connect(self, provider_id: str, *, name: str | None = None, client_id: str | None = None,
                secret: str | None = None) -> ConnectResult:
        """Connects with a setup.

        A SIGN_IN setup gives an address to open in a browser; every other method connects now.
        For a setup with ``own_credentials``, give your own key or password as ``secret``, and
        your ``client_id`` or username when the setup's ``needs_client_id`` is true.
        """
        body = _given(providerId=_id(provider_id, "provider_id"), connectorName=name,
                      clientId=client_id, secret=secret)
        return ConnectResult.model_validate(self._once("custom-api/connect", body))

    def reconnect(self, connector_id: str, *, client_id: str | None = None, secret: str | None = None) -> ConnectResult:
        """Connects again, keeping the connection's ID and sharing. Only its owner can."""
        body = _given(connectorId=_id(connector_id, "connector_id"), clientId=client_id, secret=secret)
        return ConnectResult.model_validate(self._once("custom-api/reconnect", body))

    def update(self, connector_id: str, *, name: str | None = None, is_active: bool | None = None) -> Connection:
        """Renames a connection, or turns it on or off."""
        body = _given(connectorId=_id(connector_id, "connector_id"), connectorName=name, isActive=is_active)
        return Connection.model_validate(self._post("custom-api/update", body)["connector"])

    def delete(self, connector_id: str) -> None:
        self._post("delete", {**_TYPE, "connectorId": _id(connector_id, "connector_id")})

    def request(
        self,
        connector_id: str,
        path: str | None = None,
        *,
        method: str = "GET",
        query: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        json: Any = None,
        file: bytes | None = None,
        form: Sequence[FormPart] | None = None,
        binary: bool = False,
        timeout_seconds: int | None = None,
    ) -> ServiceResponse:
        """Calls the service through a connection.

        ``path`` is on the setup's API address. Autessa adds the credential, renews
        it when needed, and applies the setup's custom logic. The answer has the
        service's own status; only a failure to reach it raises.
        ``file`` sends bytes as the whole body, ``form`` a form with files, and
        ``binary=True`` gets a file back, read with ``content``.
        ``timeout_seconds`` is how long to wait for the service (default 60).
        """
        body = _request_body(connector_id, method, path, query, headers, json, file, form, binary, timeout_seconds)
        out = self._once("custom-api/request", body, timeout=(timeout_seconds or 60) + 30)
        return ServiceResponse.model_validate({k: v for k, v in out.items() if v is not None})

    def share(self, connector_id: str, changes: Sequence[AccessChange], *, replace: bool = False) -> None:
        """Shares a connection, or takes access away. ``replace=True`` also removes everyone you don't name."""
        target = {"connectorId": _id(connector_id, "connector_id")}
        self._once("custom-api/set-access", _access(target, changes, replace))


class AsyncSetups:
    """Async version of :class:`Setups`."""

    def __init__(self, feature: AsyncConnectors) -> None:
        self._feature = feature

    async def list(self) -> List[Setup]:
        """The setups you can use: yours and the ones shared with you."""
        out = await self._feature._post("custom-api/setup-list", {})
        return [Setup.model_validate(s) for s in out.get("providers") or []]

    async def redirect_url(self) -> str:
        """The redirect (callback) address to register at a service people sign in to."""
        return (await self._feature._post("custom-api/setup-list", {}))["redirectUrl"]

    async def get(self, provider_id: str) -> Setup:
        out = await self._feature._post("custom-api/setup-get", {"providerId": _id(provider_id, "provider_id")})
        return Setup.model_validate(out["provider"])

    async def create(self, **settings: Unpack[SetupSettings]) -> Setup:
        """Creates a setup, private to you until you share it. ``name`` and ``method`` are required."""
        out = await self._feature._once("custom-api/setup-create", _setup(settings))
        return Setup.model_validate(out["provider"])

    async def update(self, provider_id: str, **settings: Unpack[SetupSettings]) -> Setup:
        """Saves a setup. Give every setting: one you leave out is cleared, except the secret, key and certificate.

        Changing the token address, API address or script needs the secret or key
        again, and people who signed in sign in again.
        """
        body = {**_setup(settings), "providerId": _id(provider_id, "provider_id")}
        out = await self._feature._once("custom-api/setup-update", body)
        return Setup.model_validate(out["provider"])

    async def delete(self, provider_id: str) -> None:
        """Deletes a setup you own. Connections made with it stop working."""
        await self._feature._post("custom-api/setup-delete", {"providerId": _id(provider_id, "provider_id")})

    async def share(self, provider_id: str, changes: Sequence[AccessChange], *, replace: bool = False) -> None:
        """Shares a setup, or takes access away. READ lets people connect with it; nobody sees the saved secret or key.

        ``replace=True`` also removes everyone you don't name.
        """
        target = {"providerId": _id(provider_id, "provider_id")}
        await self._feature._once("custom-api/set-access", _access(target, changes, replace))


class AsyncConnectors(AsyncFeature):
    """Async version of :class:`Connectors`."""

    feature = "connectors"

    def __init__(self, *args: Any, **options: Any) -> None:
        super().__init__(*args, **options)
        #: How to connect to each service.
        self.setups = AsyncSetups(self)

    async def _post(self, route: str, body: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", f"{_ROOT}/{route}", json=body) or {}

    # Never retried: a request that timed out may still have reached the service, or made the connection.
    async def _once(self, route: str, body: dict[str, Any], timeout: float | None = None) -> dict[str, Any]:
        return await self._request("POST", f"{_ROOT}/{route}", headers=_JSON, content=_json.dumps(body).encode(),
                                   idempotency_key=False, timeout=timeout) or {}

    async def list(self) -> List[Connection]:
        """The connections you can use."""
        out = await self._post("all", _TYPE)
        return [Connection.model_validate(c) for c in out.get("connectors") or []]

    async def get(self, connector_id: str) -> Connection:
        out = await self._post("get", {**_TYPE, "connectorId": _id(connector_id, "connector_id")})
        return Connection.model_validate(out["connector"])

    async def connect(self, provider_id: str, *, name: str | None = None, client_id: str | None = None,
                      secret: str | None = None) -> ConnectResult:
        """Connects with a setup.

        A SIGN_IN setup gives an address to open in a browser; every other method connects now.
        For a setup with ``own_credentials``, give your own key or password as ``secret``, and
        your ``client_id`` or username when the setup's ``needs_client_id`` is true.
        """
        body = _given(providerId=_id(provider_id, "provider_id"), connectorName=name,
                      clientId=client_id, secret=secret)
        return ConnectResult.model_validate(await self._once("custom-api/connect", body))

    async def reconnect(self, connector_id: str, *, client_id: str | None = None,
                        secret: str | None = None) -> ConnectResult:
        """Connects again, keeping the connection's ID and sharing. Only its owner can."""
        body = _given(connectorId=_id(connector_id, "connector_id"), clientId=client_id, secret=secret)
        return ConnectResult.model_validate(await self._once("custom-api/reconnect", body))

    async def update(self, connector_id: str, *, name: str | None = None, is_active: bool | None = None) -> Connection:
        """Renames a connection, or turns it on or off."""
        body = _given(connectorId=_id(connector_id, "connector_id"), connectorName=name, isActive=is_active)
        return Connection.model_validate((await self._post("custom-api/update", body))["connector"])

    async def delete(self, connector_id: str) -> None:
        await self._post("delete", {**_TYPE, "connectorId": _id(connector_id, "connector_id")})

    async def request(
        self,
        connector_id: str,
        path: str | None = None,
        *,
        method: str = "GET",
        query: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        json: Any = None,
        file: bytes | None = None,
        form: Sequence[FormPart] | None = None,
        binary: bool = False,
        timeout_seconds: int | None = None,
    ) -> ServiceResponse:
        """Calls the service through a connection.

        ``path`` is on the setup's API address. Autessa adds the credential, renews
        it when needed, and applies the setup's custom logic. The answer has the
        service's own status; only a failure to reach it raises.
        ``file`` sends bytes as the whole body, ``form`` a form with files, and
        ``binary=True`` gets a file back, read with ``content``.
        ``timeout_seconds`` is how long to wait for the service (default 60).
        """
        body = _request_body(connector_id, method, path, query, headers, json, file, form, binary, timeout_seconds)
        out = await self._once("custom-api/request", body, timeout=(timeout_seconds or 60) + 30)
        return ServiceResponse.model_validate({k: v for k, v in out.items() if v is not None})

    async def share(self, connector_id: str, changes: Sequence[AccessChange], *, replace: bool = False) -> None:
        """Shares a connection, or takes access away. ``replace=True`` also removes everyone you don't name."""
        target = {"connectorId": _id(connector_id, "connector_id")}
        await self._once("custom-api/set-access", _access(target, changes, replace))

# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Extra headers for every API request, from the environment or the client's ``headers`` option."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from typing import Any

from .errors import ConfigError

#: The environment variable with extra headers: a JSON object of header names to values.
EXTRA_HEADERS_ENV = "AUTESSA_EXTRA_HEADERS"

_EXAMPLE = '{"X-Example": "value"}'
_NAME = re.compile(r"[A-Za-z0-9!#$%&'*+.^_`|~-]+")
#: Printable ASCII on one line, with no space at either end.
_VALUE = re.compile(r"[\x21-\x7e](?:[\x20-\x7e\t]*[\x21-\x7e])?")
#: Set by the client for each request. An extra one would break the request or change who it signs in as.
_RESERVED = frozenset({
    "authorization", "connection", "content-length", "content-type", "expect", "host", "idempotency-key", "keep-alive",
    "proxy-authorization", "proxy-connection", "te", "trailer", "transfer-encoding", "upgrade", "x-autessa-api-key",
})


def _invalid(message: str) -> ConfigError:
    """Names the header and never its value: the value can be a secret."""
    return ConfigError(message, code="INVALID_HEADERS")


def _check(headers: Any, source: str) -> dict[str, str]:
    if not isinstance(headers, Mapping):
        raise _invalid(f"{source} must be an object of header names to values, like {_EXAMPLE}.")
    out: dict[str, str] = {}
    seen: set[str] = set()
    for name, value in headers.items():
        if not isinstance(name, str) or not _NAME.fullmatch(name):
            raise _invalid(f"{source} has a name that is not a valid header name.")
        lower = name.lower()
        if lower in _RESERVED or lower.startswith("sec-"):
            raise _invalid(f"{source} can't set {name}.")
        if lower in seen:
            raise _invalid(f"{source} sets {name} twice.")
        if not isinstance(value, str) or not _VALUE.fullmatch(value):
            raise _invalid(
                f"{source}: the value of {name} must be plain ASCII text on one line, with no space at either end."
            )
        seen.add(lower)
        out[name] = value
    return out


def extra_headers_from_env(environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """The headers in ``AUTESSA_EXTRA_HEADERS``, checked. Empty when it isn't set."""
    text = (os.environ if environ is None else environ).get(EXTRA_HEADERS_ENV, "").strip()
    if not text:
        return {}
    try:
        parsed = json.loads(text)
    except ValueError:
        parsed = None
    if not isinstance(parsed, dict):
        # Raised outside the except block: the parser's error carries the text.
        raise _invalid(f"{EXTRA_HEADERS_ENV} must be a JSON object of header names to values, like {_EXAMPLE}.")
    return _check(parsed, EXTRA_HEADERS_ENV)


def resolve_extra_headers(option: Mapping[str, str] | None) -> dict[str, str]:
    """The environment's extra headers with the client's ``headers`` option over them."""
    return merge_headers(extra_headers_from_env(), _check(option or {}, "The headers option"))


def merge_headers(*sets: Mapping[str, str]) -> dict[str, str]:
    """One set of headers: a later set replaces an earlier one's header of the same name, in any letter case."""
    merged: dict[str, tuple[str, str]] = {}
    for headers in sets:
        for name, value in headers.items():
            merged[name.lower()] = (name, value)
    return dict(merged.values())

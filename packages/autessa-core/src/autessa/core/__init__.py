# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Autessa core: the client, errors, pagination and webhook checks shared by every Autessa package."""

from . import pagination
from ._client import DEFAULT_BASE_URL, AsyncAutessaClient, AutessaClient, path
from ._extra_headers import EXTRA_HEADERS_ENV, extra_headers_from_env, merge_headers
from ._feature import AsyncFeature, SyncFeature, build_body, json_content, to_json_value
from ._version import __version__
from .agent_tools import BUILTIN_TOOLS, AgentTools, AsyncAgentTools
from .keys import DEVELOPER_KEY_URL, KEY_REQUIREMENTS, KeyRequirement, key_hint_for, key_requirement_for
from .errors import (
    AgentToolError,
    AuthError,
    AutessaConnectionError,
    AutessaError,
    AutessaTimeoutError,
    BudgetError,
    ConfigError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
    ValidationError,
)
from .polling import async_wait_until, wait_until
from .request_signing import (
    API_KEY_SESSION,
    REQUEST_SIGNING_KEY_ENV,
    SIGNATURE_COMPONENTS,
    SIGNATURE_TAG,
    RequestSigningKey,
    SignatureParams,
    content_digest,
    generate_request_signing_key,
    serialize_signature_params,
    signature_base,
)
from .webhooks import sign_webhook, verify_webhook

__all__ = [
    "__version__",
    "DEFAULT_BASE_URL",
    "AutessaClient",
    "AsyncAutessaClient",
    "EXTRA_HEADERS_ENV",
    "extra_headers_from_env",
    "merge_headers",
    "SyncFeature",
    "build_body",
    "json_content",
    "to_json_value",
    "AsyncFeature",
    "AgentTools",
    "AsyncAgentTools",
    "BUILTIN_TOOLS",
    "AutessaError",
    "AuthError",
    "PermissionDeniedError",
    "NotFoundError",
    "ConflictError",
    "RateLimitError",
    "ValidationError",
    "ServerError",
    "BudgetError",
    "AutessaConnectionError",
    "AutessaTimeoutError",
    "AgentToolError",
    "ConfigError",
    "KEY_REQUIREMENTS",
    "KeyRequirement",
    "DEVELOPER_KEY_URL",
    "key_requirement_for",
    "key_hint_for",
    "pagination",
    "path",
    "verify_webhook",
    "sign_webhook",
    "wait_until",
    "async_wait_until",
    "API_KEY_SESSION",
    "REQUEST_SIGNING_KEY_ENV",
    "SIGNATURE_COMPONENTS",
    "SIGNATURE_TAG",
    "RequestSigningKey",
    "SignatureParams",
    "content_digest",
    "generate_request_signing_key",
    "serialize_signature_params",
    "signature_base",
]

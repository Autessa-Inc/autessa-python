# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Connect Autessa to any service that has an API, and call it with the sign-in handled for you.

A **setup** says how to connect to one service (people sign in, a client ID and
secret, a private key, an API key, or a username and password) and can carry
custom logic for a service with a twist. A **connection** is made with a setup.
Both are private to you until you share them. Autessa keeps the credential,
renews it, and adds it to each request.
"""

from __future__ import annotations

from autessa.core import AsyncAutessaClient, AutessaClient, AutessaError

from ._connectors import AsyncConnectors, AsyncSetups, Connectors, Setups
from ._models import (
    AccessChange,
    AccessLevel,
    Connection,
    ConnectMethod,
    ConnectResult,
    FormPart,
    ServiceResponse,
    Setup,
    SetupSettings,
)

__version__ = "0.5.0"

__all__ = [
    "Connectors",
    "AsyncConnectors",
    "Setups",
    "AsyncSetups",
    "AccessChange",
    "AccessLevel",
    "Connection",
    "ConnectMethod",
    "ConnectResult",
    "FormPart",
    "ServiceResponse",
    "Setup",
    "SetupSettings",
    "AutessaClient",
    "AsyncAutessaClient",
    "AutessaError",
]

# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Every Autessa feature in one install.

The main classes of each feature are here at the top level::

    from autessa.sdk import Firewall, Redact, stops

Each feature's full API is here under its own name, and is the same module as
the single-feature package (``autessa.sdk.redact`` is ``autessa.redact``)::

    from autessa.sdk import redact
    from autessa.sdk.firewall import tool_definition
"""

from __future__ import annotations

import sys as _sys

from autessa import agents, approvals, bank, cards, core, evals, firewall, messaging, phone, rag, redact, synth
from autessa.agents import AgentReply, Agents, AsyncAgents, AsyncConversation, Conversation
from autessa.approvals import Approvals, AsyncApprovals
from autessa.bank import AsyncBank, AsyncPayments, Bank, Payments
from autessa.cards import AsyncAutessaCards, AutessaCards, CardDetails
from autessa.core import (
    AgentToolError,
    AsyncAutessaClient,
    AuthError,
    AutessaClient,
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
    verify_webhook,
)
from autessa.evals import AsyncEvals, Evals
from autessa.firewall import (
    AsyncFirewall,
    Firewall,
    InspectResult,
    decide,
    fail_mode_applies,
    stops,
    withheld_tool_names,
)
from autessa.messaging import AsyncMessaging, Messaging
from autessa.phone import AsyncPhone, Phone
from autessa.rag import AsyncRag, Rag
from autessa.redact import AsyncRedact, Redact
from autessa.synth import AsyncSynth, Synth

__version__ = "0.2.0"

#: The feature modules, also importable as ``autessa.sdk.<name>``.
FEATURES = {
    "core": core,
    "firewall": firewall,
    "redact": redact,
    "rag": rag,
    "messaging": messaging,
    "phone": phone,
    "evals": evals,
    "approvals": approvals,
    "bank": bank,
    "cards": cards,
    "agents": agents,
    "synth": synth,
}
for _name, _module in FEATURES.items():
    _sys.modules.setdefault(f"{__name__}.{_name}", _module)
del _name, _module

__all__ = [
    "__version__",
    # Feature modules
    "core",
    "firewall",
    "redact",
    "rag",
    "messaging",
    "phone",
    "evals",
    "approvals",
    "bank",
    "cards",
    "agents",
    "synth",
    # Feature clients
    "Firewall",
    "AsyncFirewall",
    "InspectResult",
    "decide",
    "stops",
    "fail_mode_applies",
    "withheld_tool_names",
    "Redact",
    "AsyncRedact",
    "Rag",
    "AsyncRag",
    "Messaging",
    "AsyncMessaging",
    "Phone",
    "AsyncPhone",
    "Evals",
    "AsyncEvals",
    "Approvals",
    "AsyncApprovals",
    "Bank",
    "AsyncBank",
    "Payments",
    "AsyncPayments",
    "AutessaCards",
    "AsyncAutessaCards",
    "CardDetails",
    "Agents",
    "AsyncAgents",
    "Conversation",
    "AsyncConversation",
    "AgentReply",
    "Synth",
    "AsyncSynth",
    # Shared client and errors
    "AutessaClient",
    "AsyncAutessaClient",
    "verify_webhook",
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
]

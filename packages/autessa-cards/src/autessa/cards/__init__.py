# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Autessa Agent Cards: let your agent ask to pay, wait for the decision, and use the approved card.

The agent never holds a card up front. It asks to pay (a purchase, a subscription or a bill);
Autessa checks it against the card's limits, the company's rules and an optional AI review, and
may ask a person to approve it by push notification. Give a model only :func:`model_summary` text;
card details are for code (see :mod:`autessa.cards.playwright`).
"""

from autessa.core import AsyncAutessaClient, AutessaClient, AutessaError, AutessaTimeoutError
from autessa.core.models import AgentCard, AgentCardBalance, AgentCardIntent, AgentCardItem, AgentCardVendor

from ._cards import AsyncAutessaCards, AutessaCards, Cadence
from ._details import CardDetails
from ._summary import PENDING_STATUSES, format_money, is_pending, model_summary, scrub_card_numbers
from .tools import CARD_TOOL_NAMES, CardTool, card_tools

__version__ = "0.1.0"

__all__ = [
    "AutessaCards",
    "AsyncAutessaCards",
    "CardDetails",
    "model_summary",
    "is_pending",
    "scrub_card_numbers",
    "format_money",
    "card_tools",
    "CardTool",
    "CARD_TOOL_NAMES",
    "PENDING_STATUSES",
    "Cadence",
    "AgentCard",
    "AgentCardBalance",
    "AgentCardIntent",
    "AgentCardItem",
    "AgentCardVendor",
    "AutessaClient",
    "AsyncAutessaClient",
    "AutessaError",
    "AutessaTimeoutError",
    "__version__",
]

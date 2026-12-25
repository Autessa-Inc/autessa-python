# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Check prompts, replies, tool calls, tool definitions and voices with the Autessa AI Application Firewall."""

from autessa.core import AsyncAutessaClient, AutessaClient, AutessaError

from ._conversation import check_conversation_id
from ._decision import DEFAULT_SAFE_REPLY, Decision, Hold, decide, fail_mode_applies, stops
from ._firewall import (
    TOOL_DEFINITION_FINDINGS,
    AsyncFirewall,
    ChallengeMethod,
    ChallengeResult,
    ChallengeSource,
    Firewall,
    Finding,
    InspectResult,
    Phase,
    Profile,
    Timings,
    ToolDefinition,
    ToolPin,
    tool_definition,
    withheld_tool_names,
)
from ._sessions import AsyncFirewallSessions, FirewallSessions, is_signed_session_id

__version__ = "0.4.0"

__all__ = [
    "Firewall",
    "AsyncFirewall",
    "InspectResult",
    "ChallengeResult",
    "ChallengeSource",
    "Finding",
    "Timings",
    "ToolPin",
    "Phase",
    "Profile",
    "ChallengeMethod",
    "ToolDefinition",
    "tool_definition",
    "decide",
    "Decision",
    "Hold",
    "stops",
    "fail_mode_applies",
    "DEFAULT_SAFE_REPLY",
    "FirewallSessions",
    "AsyncFirewallSessions",
    "is_signed_session_id",
    "check_conversation_id",
    "withheld_tool_names",
    "TOOL_DEFINITION_FINDINGS",
    "AutessaClient",
    "AsyncAutessaClient",
    "AutessaError",
    "__version__",
]

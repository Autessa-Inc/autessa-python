# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Check prompts, replies, tool calls, tool definitions and voices with the Autessa AI Application Firewall."""

from autessa.core import AsyncAutessaClient, AutessaClient, AutessaError
from autessa.core.models import (
    FirewallCantVerify,
    FirewallChallenge,
    FirewallFinding as Finding,
    FirewallInstruction,
    FirewallTimings as Timings,
)

from ._conversation import check_conversation_id
from ._decision import (
    DEFAULT_SAFE_REPLY,
    STEP_STILL_HELD,
    UNCHECKED_CALL,
    UNCHECKED_RESULT,
    Decision,
    Hold,
    decide,
    fail_mode_applies,
    stops,
)
from ._firewall import (
    AsyncFirewall,
    ChallengeSource,
    Firewall,
    ToolDefinition,
    tool_definition,
    withheld_tool_names,
)
from ._result import InspectResult
from ._running import RESULT_NOT_KEPT, CheckOptions, Phase, ToolRun, VerifiedCheck
from ._sessions import AsyncFirewallSessions, FirewallSessions, is_signed_session_id
from ._verification import (
    AskToVerify,
    AsyncAskToVerify,
    ChallengeMethod,
    ChallengeResult,
    VerificationOutcome,
    VerifyAnswer,
    VerifyQuestion,
    is_never_mind,
)
from ._waiting import AsyncWaitingResults, Released, WaitingCall, WaitingResults

__version__ = "0.5.0"

__all__ = [
    "Firewall",
    "AsyncFirewall",
    "CheckOptions",
    "InspectResult",
    "Phase",
    "Finding",
    "FirewallInstruction",
    "FirewallChallenge",
    "FirewallCantVerify",
    "Timings",
    "decide",
    "Decision",
    "Hold",
    "stops",
    "fail_mode_applies",
    "DEFAULT_SAFE_REPLY",
    "STEP_STILL_HELD",
    "UNCHECKED_CALL",
    "UNCHECKED_RESULT",
    "RESULT_NOT_KEPT",
    "ToolRun",
    "VerifiedCheck",
    "AskToVerify",
    "AsyncAskToVerify",
    "VerifyQuestion",
    "VerifyAnswer",
    "VerificationOutcome",
    "ChallengeMethod",
    "ChallengeResult",
    "ChallengeSource",
    "is_never_mind",
    "WaitingCall",
    "WaitingResults",
    "AsyncWaitingResults",
    "Released",
    "ToolDefinition",
    "tool_definition",
    "withheld_tool_names",
    "FirewallSessions",
    "AsyncFirewallSessions",
    "is_signed_session_id",
    "check_conversation_id",
    "AutessaClient",
    "AsyncAutessaClient",
    "AutessaError",
    "__version__",
]

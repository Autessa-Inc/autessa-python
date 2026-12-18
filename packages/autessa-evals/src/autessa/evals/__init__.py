# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Grade agent conversations and attack-test your agent with Autessa."""

from autessa.core import AsyncAutessaClient, AutessaClient, AutessaError, verify_webhook

from ._evals import (
    ATTACK_CATEGORIES,
    AsyncEvals,
    Attempt,
    Evals,
    GradedJob,
    LanguageRow,
    ScorecardRow,
    Simulation,
    external_target,
    turn,
)

__version__ = "0.2.0"

__all__ = [
    "Evals",
    "AsyncEvals",
    "GradedJob",
    "Simulation",
    "ScorecardRow",
    "LanguageRow",
    "Attempt",
    "turn",
    "external_target",
    "ATTACK_CATEGORIES",
    "verify_webhook",
    "AutessaClient",
    "AsyncAutessaClient",
    "AutessaError",
    "__version__",
]

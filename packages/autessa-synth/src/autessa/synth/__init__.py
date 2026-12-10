# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Generate synthetic data with Autessa, and turn it into eval cases and test seeds."""

from autessa.core import AsyncAutessaClient, AutessaClient, AutessaError

from ._synth import (
    DONE_STATUSES,
    REVIEW_STATUS,
    AsyncSynth,
    Synth,
    SynthError,
    SynthExport,
    SynthJob,
    to_eval_cases,
    to_seed,
)

__version__ = "0.1.0"

__all__ = [
    "Synth",
    "AsyncSynth",
    "SynthJob",
    "SynthExport",
    "SynthError",
    "DONE_STATUSES",
    "REVIEW_STATUS",
    "to_eval_cases",
    "to_seed",
    "AutessaClient",
    "AsyncAutessaClient",
    "AutessaError",
    "__version__",
]

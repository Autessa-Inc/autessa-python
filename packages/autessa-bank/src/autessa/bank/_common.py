# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any


def given(**fields: Any) -> dict[str, Any]:
    """A request body with only the fields that were given."""
    return {k: v for k, v in fields.items() if v is not None}


def data_of(answer: Any) -> Any:
    """Every answer comes as ``{"data": ...}``."""
    return answer.get("data") if isinstance(answer, dict) else None

# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Search Autessa tables and Drive files for retrieval-augmented generation."""

from autessa.core import AsyncAutessaClient, AutessaClient, AutessaError

from ._rag import AsyncRag, Hit, Rag, Row, SearchResult, from_column_value, to_column_value, where

__version__ = "0.1.0"

__all__ = [
    "Rag",
    "AsyncRag",
    "Hit",
    "SearchResult",
    "Row",
    "where",
    "to_column_value",
    "from_column_value",
    "AutessaClient",
    "AsyncAutessaClient",
    "AutessaError",
    "__version__",
]

# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Shared test fixtures. All test data is synthetic."""

from __future__ import annotations

import asyncio
import time

import pytest

BASE = "https://api.test"
KEY = "kid_test:secret_test"


@pytest.fixture(autouse=True)
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Record waits instead of sleeping, so retry and polling tests run instantly."""
    recorded: list[float] = []
    real_async_sleep = asyncio.sleep

    def fake_sleep(seconds: float) -> None:
        recorded.append(seconds)

    async def fake_async_sleep(seconds: float, *args: object, **kwargs: object) -> None:
        recorded.append(seconds)
        await real_async_sleep(0)

    monkeypatch.setattr(time, "sleep", fake_sleep)
    monkeypatch.setattr(asyncio, "sleep", fake_async_sleep)
    return recorded


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "AUTESSA_API_KEY", "AUTESSA_BASE_URL", "AUTESSA_DEPLOY_KEY", "AUTESSA_FIREWALL_ID", "AUTESSA_SESSION_SECRET",
        "AUTESSA_REQUEST_SIGNING_KEY",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def opts() -> dict[str, str]:
    """Client options pointing at the mock server."""
    return {"api_key": KEY, "base_url": BASE}

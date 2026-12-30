# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import re

import pytest

from autessa.core import KEY_REQUIREMENTS, AutessaClient, ConfigError, key_hint_for, key_requirement_for


def _kind(path):
    r = key_requirement_for(path)
    return r.key if r else None


def test_maps_every_feature_path_to_the_key_that_works():
    assert _kind("/clients/aaf/inspect") == "developer"
    assert _kind("/clients/call-redaction/redact") == "developer"
    assert _kind("/clients/evaluations/simulations") == "developer"
    assert _kind("/clients/synthetic-data/jobs") == "developer"
    assert _kind("/clients/agent-tools/invoke") == "developer"
    assert _kind("/clients/autessadb/query") == "developer"
    assert _kind("/clients/autessadb-drive/files") == "developer"
    assert _kind("/clients/agents/ag_1/messages") == "developer"
    assert _kind("/clients/agents/model-turn") == "developer"
    assert _kind("/clients/phone/numbers") == "developer"
    assert _kind("/clients/deploy/preview") == "deploy"
    assert _kind("/clients/unknown/x") is None
    assert _kind(None) is None


def test_longest_prefix_wins_and_the_query_is_ignored():
    assert key_requirement_for("/clients/autessadb-drive/files").feature == "RAG (Drive)"
    assert key_requirement_for("/clients/autessadb/query?resourceId=t").feature == "RAG (tables)"
    assert "Run agents locally" in key_requirement_for("/clients/agents/model-turn").need
    assert "reaches only the agents you can open" in key_requirement_for("/clients/agents/ag_1").need


def test_the_free_key_now_covers_rag_agents_and_phone():
    # The free developer key acts as its owner, so RAG, agents and phone all take the developer key.
    for path in ("/clients/autessadb/query", "/clients/autessadb-drive/files", "/clients/agents/ag_1/messages",
                 "/clients/agents/model-turn", "/clients/phone/numbers/search"):
        r = key_requirement_for(path)
        assert r.key == "developer", path
        assert "https://builder.autessa.com/get-api-key" in r.need
        assert "Settings > API keys with" not in key_hint_for(path)
    assert "made by a company admin" in key_requirement_for("/clients/phone/numbers").need
    assert 'A deploy key with "Run agents locally" also works' in key_requirement_for("/clients/agents/model-turn").need
    assert key_requirement_for("/clients/deploy/preview").key == "deploy"


def test_says_which_feature_which_key_and_where_to_set_it():
    assert key_hint_for("/clients/aaf/inspect") == (
        "This key can't use the firewall (Firewall). Developer keys (from Get a free API key) cover the firewall, "
        "SecurePass, evals, synthetic data, agent tools (messaging, approvals, MCP tools), RAG (tables and Drive) and "
        "agents. Made by a company admin, they also cover phone and running agents on Autessa's models. Get one at "
        "https://builder.autessa.com/get-api-key, or create a key in Settings > API keys that is allowed to use "
        "this feature. Set it as AUTESSA_API_KEY, or pass api_key= to the client."
    )
    assert key_hint_for("/clients/autessadb/query") == (
        "This key can't search or read this table (RAG (tables)). Use a developer key from "
        "https://builder.autessa.com/get-api-key. It acts as you, so it reaches only the tables you can open: ask "
        "whoever owns this table to share it with you, or ask a company admin. Older free keys don't reach tables, "
        "so create a new one. Set it as AUTESSA_API_KEY, or pass api_key= to the client."
    )
    assert "Phone numbers permission" in key_hint_for("/clients/phone/numbers")
    webinars = key_hint_for("/clients/webinars/list")
    assert webinars.startswith("This key can't manage webinars (Webinars).")
    assert "Webinars turned on" in webinars and "Webinars permission" in webinars
    assert key_hint_for("/clients/cards/intents") == (
        """This key can't pay with Agent Cards (Agent Cards). Agent Cards needs an API key a company admin creates in Settings > API keys with "Pay with Agent Cards" turned on, and a card bound to that key in Agent Cards. Set it as AUTESSA_API_KEY, or pass api_key= to the client."""
    )
    assert re.search(
        r'company admin creates in Settings > Deploy keys.*"Preview changes".*"Deploy".*deployKeyEnv',
        key_hint_for("/clients/deploy/apply"),
    )
    assert key_hint_for("/clients/aaf/inspect", "missing").startswith("Firewall needs a key.")
    assert key_hint_for("/clients/other") is None


def test_every_row_is_under_clients_with_a_plain_hint():
    for r in KEY_REQUIREMENTS:
        assert r.prefix.startswith("/clients/")
        assert key_hint_for(r.prefix).startswith("This key can't ")


def test_a_missing_key_names_what_the_feature_needs(monkeypatch):
    monkeypatch.delenv("AUTESSA_API_KEY", raising=False)
    with pytest.raises(ConfigError) as exc:
        AutessaClient(feature="rag")
    assert exc.value.code == "NO_API_KEY"
    assert exc.value.hint.startswith("RAG (tables) needs a key.")
    with pytest.raises(ConfigError) as exc:
        AutessaClient()
    assert exc.value.hint is None

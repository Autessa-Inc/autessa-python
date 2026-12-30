# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Agents' firewall configs: add, change, read, list and delete."""
import json

import httpx
import pytest
import respx

from autessa.core import ConflictError, ServerError
from autessa.firewall import AsyncFirewall, Firewall

BASE = "https://api.test/clients/aaf/configs"


def _on(path, answer, status=200):
    return respx.post(f"{BASE}/{path}").mock(return_value=httpx.Response(status, json=answer))


def _body(route):
    return json.loads(route.calls.last.request.content)


@respx.mock
def test_create_adds_an_external_agent_and_gives_its_firewall_id(opts):
    route = _on("create", {"config": {"firewallId": "fw_1", "version": 1, "warnings": [{"code": "NEW_ONE"}]}})
    config = Firewall(**opts).configs.create("Shop", {"userInputs": {"promptInjection": "BLOCK"}}).config
    assert (config.firewall_id, config.version, config.warnings[0].code) == ("fw_1", 1, "NEW_ONE")
    assert _body(route) == {"config": {"name": "Shop", "userInputs": {"promptInjection": "BLOCK"}}}


@respx.mock
def test_save_sends_only_what_is_given_and_none_as_null(opts):
    route = _on("save", {"config": {"version": 2}})
    configs = Firewall(**opts).configs
    settings = {"userInputs": {"promptInjection": None}, "destinations": None}
    assert configs.save(settings, firewall_id="fw_1", name="New name").config.version == 2
    assert _body(route) == {"config": {**settings, "firewallId": "fw_1", "name": "New name"}}
    configs.save({"destinations": {"websites": {"list": []}}}, autessa_agent_id="a1", version=0)
    assert _body(route) == {
        "config": {"destinations": {"websites": {"list": []}}, "autessaAgentId": "a1"}, "version": 0,
    }


@respx.mock
def test_a_save_that_someone_else_was_ahead_of_raises_what_the_server_says(opts):
    message = "Someone else changed userInputs.promptInjection since you opened this config. Read it again, then save."
    _on("save", {"errors": [message]}, 409)
    with pytest.raises(ConflictError) as error:
        Firewall(**opts).configs.save({"userInputs": {"promptInjection": "BLOCK"}}, firewall_id="fw_1", version=3)
    assert error.value.status == 409 and message in str(error.value)


@respx.mock
def test_what_would_fail_the_second_time_is_sent_once(opts):
    configs = Firewall(**opts).configs
    create, save, delete = (_on(path, {"errors": ["busy"]}, 503) for path in ("create", "save", "delete"))
    for send in (
        lambda: configs.create("Shop"),
        lambda: configs.save({}, firewall_id="fw_1", version=0),
        lambda: configs.delete(firewall_id="fw_1"),
    ):
        with pytest.raises(ServerError):
            send()
    assert [r.call_count for r in (create, save, delete)] == [1, 1, 1]
    with pytest.raises(ServerError):
        configs.save({}, firewall_id="fw_1")
    assert save.call_count > 2


@respx.mock
def test_get_reads_an_agent_that_never_had_a_config(opts):
    answer = {
        "autessaAgentId": "a1", "settings": {}, "effective": {"status": "OFF"}, "version": 0,
        "companyVerificationMethods": ["BY_LETTER"], "later": 1,
    }
    route = _on("get", {"config": answer})
    config = Firewall(**opts).configs.get(autessa_agent_id="a1").config
    assert (config.version, config.settings, config.effective, config.updated_at) == (0, {}, {"status": "OFF"}, None)
    assert config.company_verification_methods == ["BY_LETTER"]
    assert _body(route) == {"autessaAgentId": "a1"}


@respx.mock
def test_list_and_delete(opts):
    listed = _on("list", {"configs": [{"firewallId": "fw_1"}, {"autessaAgentId": "a1"}]})
    deleted = _on("delete", {"deleted": True, "phoneNumbers": ["+12065550100"], "warning": "Calls still come through."})
    configs = Firewall(**opts).configs
    assert [c.firewall_id for c in configs.list().configs] == ["fw_1", None]
    answer = configs.delete(name="Shop")
    assert answer.deleted and answer.phone_numbers == ["+12065550100"] and answer.warning
    assert (_body(listed), _body(deleted)) == ({}, {"name": "Shop"})


@respx.mock
async def test_the_async_client_does_the_same(opts):
    routes = {path: _on(path, {"config": {"version": 1}}) for path in ("create", "save", "get")}
    routes["list"], routes["delete"] = _on("list", {"configs": []}), _on("delete", {"deleted": True})
    configs = AsyncFirewall(**opts).configs
    assert (await configs.create("Shop")).config.version == 1
    assert (await configs.save({"status": None}, firewall_id="fw_1", version=0)).config.version == 1
    assert (await configs.get(firewall_id="fw_1")).config.version == 1
    assert (await configs.list()).configs == []
    assert (await configs.delete(firewall_id="fw_1")).deleted
    assert _body(routes["save"]) == {"config": {"status": None, "firewallId": "fw_1"}, "version": 0}

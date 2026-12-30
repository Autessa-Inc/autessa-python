# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import httpx
import pytest
import respx

from autessa.core import (
    AuthError,
    AutessaClient,
    AutessaError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
    ValidationError,
)
from autessa.core.errors import KEY_401_HINT

BASE = "https://api.test"


def _raise(opts, status, path="/x", **kwargs):
    respx.get(f"{BASE}{path}").mock(return_value=httpx.Response(status, **kwargs))
    with pytest.raises(AutessaError) as exc:
        AutessaClient(**opts, max_attempts=1).request("GET", path)
    return exc.value


@respx.mock
def test_shape_errors_list(opts):
    err = _raise(opts, 400, json={"errors": ["Table not found", "Bad column"]}, headers={"X-Request-Id": "req-1"})
    assert isinstance(err, ValidationError)
    assert err.status == 400 and err.code == "BAD_REQUEST"
    assert err.message == "Table not found; Bad column"
    assert err.request_id == "req-1"
    assert err.details["errors"] == ["Table not found", "Bad column"]


@respx.mock
def test_shape_error_code_message(opts):
    err = _raise(opts, 404, json={"errorCode": "ITEM_NOT_FOUND", "errorMessage": "No such item."})
    assert isinstance(err, NotFoundError)
    assert err.code == "ITEM_NOT_FOUND" and err.message == "No such item."


@respx.mock
def test_shape_error_object(opts):
    err = _raise(
        opts,
        422,
        json={"error": {"code": "MISSING_CHUNKS", "message": "Chunks are missing.", "hint": "Resend them.", "details": {"missingSeqs": [3, 4]}}},
    )
    assert isinstance(err, ValidationError)
    assert err.code == "MISSING_CHUNKS" and err.hint == "Resend them."
    assert err.details["missingSeqs"] == [3, 4]
    assert err.to_dict()["details"] == {"missingSeqs": [3, 4]}


@respx.mock
def test_401_on_resource_paths_gets_key_hint(opts):
    err = _raise(opts, 401, path="/clients/autessadb/query", json={"errors": ["Invalid API Key"]})
    assert isinstance(err, AuthError)
    assert err.message == "Invalid API Key"
    assert err.hint.startswith("This key can't search or read this table (RAG (tables)).")
    assert "reaches only the tables you can open" in str(err)


@respx.mock
@pytest.mark.parametrize("message", ["Invalid API Key.", "Invalid or expired credential."])
def test_a_wrong_key_is_to_be_checked_not_replaced(opts, message):
    err = _raise(opts, 401, path="/clients/aaf/events", json={"errors": [message]})
    assert err.hint.startswith("The key is wrong, or it was deleted. Use the whole key, <keyId>:<secret>. Set it")
    err = _raise(opts, 401, path="/clients/deploy/apply", json={"errors": [message]})
    assert err.hint.startswith("The key is wrong, or it was deleted. Use the whole key. Set it in")


@respx.mock
@pytest.mark.parametrize("status, body", [
    (403, {"errors": ["This API key doesn't have AAF_CONFIG_MANAGE, which this API needs."]}),
    (401, {"errors": ["API Key is disabled."]}),
    (403, {"errorCode": "SESSION_SUBJECT_MISMATCH", "errorMessage": "This session belongs to another subjectId."}),
])
def test_no_key_hint_when_the_message_already_says_what_is_wrong(opts, status, body):
    assert _raise(opts, status, path="/clients/aaf/inspect", json=body).hint is None


@respx.mock
def test_401_on_an_uncovered_path_gets_the_generic_hint(opts):
    assert _raise(opts, 401, path="/somewhere", json={"errors": ["Invalid API Key"]}).hint == KEY_401_HINT
    assert _raise(opts, 403, path="/elsewhere", json={"errors": ["No"]}).hint is None


@respx.mock
def test_server_hint_wins_on_403(opts):
    err = _raise(opts, 403, path="/clients/phone/numbers", json={"error": {"code": "FORBIDDEN", "message": "No.", "hint": "Ask an admin."}})
    assert err.hint == "Ask an admin."
    err = _raise(opts, 403, path="/clients/phone/numbers/search", json={"errors": ["Not allowed"]})
    assert "Phone numbers permission" in err.hint and "made by a company admin" in err.hint and err.message == "Not allowed"


@respx.mock
def test_403_naming_one_item_says_the_key_may_use_the_feature_but_not_that_item(opts):
    err = _raise(opts, 403, path="/clients/agent-tools/autessadb_search/invoke",
                 json={"errors": ["This API key doesn't have permission to use this tool"]})
    assert err.hint == ("This key can reach Agent tools (messaging, approvals, MCP tools), but isn't allowed to use this tool. "
                        "Ask whoever owns it to share it with you, or ask a company admin to give the key access in Settings > API keys.")
    err = _raise(opts, 403, path="/clients/agent-tools/drive_search/invoke", json={"errors": ["This key can't read this Drive"]})
    assert "isn't allowed to use this Drive" in err.hint
    # A 401 is about the key itself, whatever the message names.
    err = _raise(opts, 401, path="/clients/agent-tools/y/invoke", json={"errors": ["Not allowed for this tool"]})
    assert err.hint.startswith("This key can't run agent tools")
    # Refused for the whole feature: still the which-key advice.
    err = _raise(opts, 403, path="/clients/agent-tools/x/invoke", json={"errors": ["This key can't call this API."]})
    assert err.hint.startswith("This key can't")


@respx.mock
def test_403_409_5xx_and_plain_text(opts):
    assert isinstance(_raise(opts, 403, json={"error": {"code": "FORBIDDEN", "message": "Needs PHONE_MANAGE"}}), PermissionDeniedError)
    assert isinstance(_raise(opts, 409, json={"errors": ["busy"]}), ConflictError)
    err = _raise(opts, 500, text="Internal Server Error")
    assert isinstance(err, ServerError) and err.message == "Internal Server Error" and err.code == "SERVER_ERROR"


@respx.mock
def test_429_carries_retry_after(opts):
    err = _raise(opts, 429, json={"errors": ["Too many"]}, headers={"Retry-After": "7"})
    assert isinstance(err, RateLimitError) and err.retry_after == 7.0 and err.code == "RATE_LIMITED"


@respx.mock
def test_empty_body_uses_reason(opts):
    err = _raise(opts, 404)
    assert err.message == "Not Found" and err.code == "NOT_FOUND"


@respx.mock
def test_error_string_and_extra_fields(opts):
    err = _raise(opts, 400, json={"error": "Bad input", "field": "sessionId"})
    assert err.message == "Bad input" and err.details["field"] == "sessionId"


def test_str_and_repr():
    err = AutessaError("Oops", status=400, code="BAD", request_id="r1", hint="try again")
    assert str(err) == "BAD: Oops (HTTP 400) Hint: try again. Request id: r1."
    assert "status=400" in repr(err)


def test_contract_error_names_and_hint_in_dict():
    import autessa.core
    from autessa.core import AutessaConnectionError, AutessaError, AutessaTimeoutError

    assert not hasattr(autessa.core, "ToolError") and not hasattr(autessa.core, "BudgetExceededError")
    assert issubclass(AutessaConnectionError, ConnectionError) and issubclass(AutessaTimeoutError, TimeoutError)
    err = AutessaError("No.", status=401, code="UNAUTHORIZED", hint="check the key")
    assert err.to_dict()["hint"] == "check the key"


@respx.mock
@pytest.mark.parametrize(
    "body, code",
    [
        ({"errorCode": "BUDGET_EXCEEDED", "errorMessage": "Out of credit."}, "BUDGET_EXCEEDED"),
        ({"error": {"code": "OVER_BUDGET", "message": "Out of credit."}}, "OVER_BUDGET"),
        ({"errors": ["Out of credit."]}, "BUDGET_EXCEEDED"),
    ],
)
def test_402_is_budget_error(opts, body, code):
    from autessa.core import BudgetError
    from autessa.core.errors import BUDGET_HINT

    err = _raise(opts, 402, path="/clients/call-redaction/items/it_1/finalize", json=body)
    assert isinstance(err, BudgetError)
    assert err.status == 402 and err.code == code
    assert err.hint == "This account is out of credit. Add credit to the account, then try again." == BUDGET_HINT
    assert "try again. " in str(err) or str(err).endswith("try again.")


@respx.mock
def test_402_is_never_retried(opts, sleeps):
    from autessa.core import BudgetError

    get = respx.get(f"{BASE}/x").mock(return_value=httpx.Response(402, json={"errorCode": "BUDGET_EXCEEDED"}))
    post = respx.post(f"{BASE}/y").mock(return_value=httpx.Response(402, json={"errorCode": "BUDGET_EXCEEDED"}))
    client = AutessaClient(**opts, max_attempts=5)
    with pytest.raises(BudgetError):
        client.request("GET", "/x")
    with pytest.raises(BudgetError):
        client.request("POST", "/y", json={})
    assert get.call_count == 1 and post.call_count == 1
    assert sleeps == []


@respx.mock
@pytest.mark.parametrize("kwargs", [
    {"text": "<html><body><h1>403 Forbidden</h1></body></html>", "headers": {"content-type": "text/html"}},
    {"text": ""},
    {"json": {}},
    {"json": {"message": "Forbidden"}},
])
@pytest.mark.parametrize("status", [401, 403])
def test_no_key_hint_for_a_non_autessa_body(opts, status, kwargs):
    # An edge, WAF or proxy response says nothing about the key.
    assert _raise(opts, status, path="/clients/aaf/inspect", **kwargs).hint is None


@respx.mock
@pytest.mark.parametrize("body", [
    {"errors": ["Nope"]},
    {"errorCode": "FORBIDDEN", "errorMessage": "Nope"},
    {"error": {"message": "Nope"}},
    {"status": 403, "error": "Forbidden", "path": "/clients/aaf/inspect"},
])
def test_key_hint_for_autessa_bodies(opts, body):
    assert _raise(opts, 403, path="/clients/aaf/inspect", json=body).hint

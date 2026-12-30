# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Signed session ids: the shared signing vectors, and how both clients start, keep and renew a session."""

import inspect as inspect_module
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

from autessa.core import AutessaConnectionError, AutessaError, ConfigError, PermissionDeniedError, ValidationError
from autessa.firewall import AsyncFirewall, Firewall, _sessions, fail_mode_applies
from autessa.firewall._conversation import CONVERSATION_ID_PLACEHOLDERS
from autessa.firewall.signing import derive_session, parse_session_secret, session_signed_input, sign_session

V = json.loads((Path(__file__).parent / "fixtures" / "session-tokens.json").read_text(encoding="utf-8"))
DAY = 24 * 60 * 60


def vectors(name, keep=lambda v: True):
    chosen = [v for v in V[name] if keep(v)]
    assert chosen
    return pytest.mark.parametrize("v", chosen, ids=[v["name"] for v in chosen])


@vectors("parseSecret")
def test_parse(v):
    s = parse_session_secret(v["secret"])
    assert (s.company, s.kid) == (v["company"], v["kid"])
    assert (s.signing_key.hex(), s.conversation_key.hex()) == (v["signingKeyHex"], v["conversationKeyHex"])
    assert "key" not in repr(s)


@vectors("parseSecretRefused")
def test_not_a_secret(v):
    with pytest.raises(ConfigError) as err:
        parse_session_secret(v["secret"])
    assert err.value.code == "SESSION_SECRET_INVALID"
    assert not v["secret"].strip() or v["secret"].strip() not in str(err.value)


@vectors("sign")
def test_sign(v):
    s = parse_session_secret(v["secret"])
    assert session_signed_input(s, v["rid"], v["iat"], v.get("subjectId")).hex() == v["signedInputHex"]
    assert sign_session(s, v["rid"], v["iat"], v.get("subjectId")) == v["token"]


@vectors("derive")
def test_derive(v):
    assert derive_session(parse_session_secret(v["secret"]), v["conversationId"]) == v["rid"]


@vectors("deriveRefused")
def test_derive_refused(v):
    with pytest.raises(ValidationError) as err:
        derive_session(parse_session_secret(v["secret"]), v["conversationId"])
    assert err.value.code == v["code"]


# The server checks tokens, not the client: signing the same session again must give the token it accepts.
@vectors("verify", lambda v: v.get("rid"))
def test_a_token_the_server_accepts(v):
    _, kid, rid, iat, _ = v["token"].split(".")
    secret = next(parse_session_secret(s) for s in v["secrets"] if f".{kid}." in s)
    assert rid == v["rid"] and sign_session(secret, rid, int(iat), v.get("subjectId")) == v["token"]


def test_the_placeholders_are_the_shared_ones():
    assert CONVERSATION_ID_PLACEHOLDERS == set(V["constants"]["placeholders"])


# ---- the clients ----------------------------------------------------------------------------------------


class Server:
    def __init__(self, inspect=None):
        self.down, self.start_answer = False, None
        self.inspect = inspect or (lambda body: (200, {"action": "ALLOW", "enforced": True}))
        self.calls = []

    def of(self, path):
        return [b for p, b in self.calls if p.endswith(path)]

    @property
    def starts(self):
        return self.of("/session/start")

    @property
    def ids(self):
        return [b["sessionId"] for b in self.of("/inspect")]

    def handle(self, request):
        path, body = request.url.path, json.loads(request.content)
        if path.endswith("/session/start"):
            if self.down:
                raise httpx.ConnectError("down")
            self.calls.append((path, body))
            if self.start_answer:
                return httpx.Response(self.start_answer[0], json=self.start_answer[1])
            ends = datetime.fromtimestamp(_sessions.time.time() + 8 * DAY, timezone.utc)
            ends = ends.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
            return httpx.Response(200, json={"sessionId": f"aafs1.k.{len(self.starts)}.1.s", "expiresAt": ends})
        self.calls.append((path, body))
        status, answer = self.inspect(body)
        return httpx.Response(status, json=answer)


@pytest.fixture(params=["sync", "async"])
def make(request, opts):
    """A client of either kind. ``await done(x)`` gives x's result for both."""

    def build(server, **options):
        transport = httpx.MockTransport(server.handle)
        if request.param == "sync":
            return Firewall(**opts, firewall_id="fw_test", max_attempts=1, http_client=httpx.Client(transport=transport), **options)
        return AsyncFirewall(**opts, firewall_id="fw_test", max_attempts=1, http_client=httpx.AsyncClient(transport=transport), **options)

    return build


async def done(call):
    """Run ``call`` and wait for it when it is a coroutine."""
    out = call()
    return await out if inspect_module.isawaitable(out) else out


@pytest.fixture
def clock(monkeypatch):
    class Clock:
        now = datetime(2026, 12, 16, 12, tzinfo=timezone.utc).timestamp()

        def time(self):
            return self.now

        def skip(self, **delta):
            self.now += timedelta(**delta).total_seconds()

    c = Clock()
    monkeypatch.setattr(_sessions, "time", c)
    return c


async def test_one_session_per_conversation_and_person_and_only_signed_ids_are_sent(make):
    s = Server()
    fw = make(s)
    await done(lambda: fw.check_input("support-chat-1", "a", subject_id="ana"))
    await done(lambda: fw.check_output("support-chat-1", "b", subject_id="ana"))
    await done(lambda: fw.check_input("support-chat-2", "c", subject_id="ana"))
    await done(lambda: fw.check_input("support-chat-1", "d"))
    s.inspect = lambda body: (200, {"challengeId": "c"})
    await done(lambda: fw.challenge.start("support-chat-1", subject_id="ana"))
    assert s.starts == [
        {"conversationId": "support-chat-1", "subjectId": "ana"},
        {"conversationId": "support-chat-2", "subjectId": "ana"},
        {"conversationId": "support-chat-1"},
    ]
    assert s.ids == ["aafs1.k.1.1.s", "aafs1.k.1.1.s", "aafs1.k.2.1.s", "aafs1.k.3.1.s"]
    assert s.of("/challenge/start")[0]["sessionId"] == "aafs1.k.1.1.s"


async def test_an_id_that_is_already_signed_is_sent_as_it_is(make):
    s = Server()
    await done(lambda: make(s).check_input("aafs1.mine", "x"))
    assert s.starts == [] and s.ids == ["aafs1.mine"]


@pytest.mark.parametrize("how", ["option", "env"])
async def test_signs_here_when_there_is_a_secret(make, clock, monkeypatch, how):
    import autessa.firewall.signing as signing

    monkeypatch.setattr(signing, "time", clock)
    v, s = V["derive"][0], Server()
    if how == "env":
        monkeypatch.setenv("AUTESSA_SESSION_SECRET", v["secret"])
    fw = make(s, **({"session_secret": v["secret"]} if how == "option" else {}))
    await done(lambda: fw.check_input(v["conversationId"], "x", subject_id="ana"))
    assert s.starts == []
    assert s.ids == [sign_session(parse_session_secret(v["secret"]), v["rid"], int(clock.now), "ana")]


async def test_renews_shortly_before_the_end_and_keeps_the_old_id_while_autessa_is_down(make, clock):
    s = Server()
    fw = make(s, session_environment="SANDBOX")

    async def current():
        return await done(lambda: fw.sessions.get("support-chat-1"))

    assert await current() == "aafs1.k.1.1.s"
    clock.skip(days=7)
    assert await current() == "aafs1.k.1.1.s"
    clock.skip(days=1, minutes=-30)
    s.down = True
    assert await current() == "aafs1.k.1.1.s"
    s.down = False
    s.start_answer = refused(429, "SESSION_RATE_LIMITED")
    assert await current() == "aafs1.k.1.1.s"
    s.start_answer = None
    assert await current() == "aafs1.k.3.1.s"
    s.down = True
    clock.skip(days=9)
    with pytest.raises(AutessaConnectionError):
        await current()
    assert s.starts[0] == {"conversationId": "support-chat-1", "environment": "SANDBOX"}


def refused(status, code):
    return status, {"errorCode": code, "errors": ["refused"]}


async def test_an_expired_id_is_replaced_once(make):
    s = Server()
    s.inspect = lambda b: refused(403, "SESSION_EXPIRED") if b["sessionId"] == "aafs1.k.1.1.s" else (200, {"action": "ALLOW"})
    assert (await done(lambda: make(s).check_input("support-chat-1", "x"))).allowed
    assert len(s.starts) == 2
    for own, sent in (("support-chat-1", 2), ("aafs1.mine", 1)):
        s = Server(lambda b: refused(403, "SESSION_EXPIRED"))
        with pytest.raises(PermissionDeniedError) as err:
            await done(lambda: make(s).check_input(own, "x"))
        assert err.value.code == "SESSION_EXPIRED" and len(s.ids) == sent


@pytest.mark.parametrize(
    "status,code",
    [
        (400, "SESSION_NOT_SIGNED"),
        (403, "SESSION_INVALID"),
        (403, "SESSION_SUBJECT_MISMATCH"),
        (403, "SESSION_NEEDS_SUBJECT"),
        (503, "SESSION_CHECK_UNAVAILABLE"),
    ],
)
async def test_a_refusal_is_raised_and_fail_open_does_not_apply(make, status, code):
    s = Server(lambda b: refused(status, code))
    with pytest.raises(AutessaError) as err:
        await done(lambda: make(s).check_input("support-chat-1", "x"))
    assert (err.value.status, err.value.code) == (status, code) and not fail_mode_applies(err.value)
    assert len(s.starts) == len(s.ids) == 1


async def test_a_key_without_the_permission_is_told_which_one(make):
    s = Server()
    s.start_answer = (403, {"errors": ["Forbidden"]})
    with pytest.raises(PermissionDeniedError, match="AAF_SESSION_START") as err:
        await done(lambda: make(s).check_input("support-chat-1", "x"))
    assert not fail_mode_applies(err.value) and s.ids == []


async def test_no_session_means_nothing_is_sent_and_the_next_check_tries_again(make):
    s = Server()
    s.down = True
    fw = make(s)
    with pytest.raises(AutessaConnectionError) as err:
        await done(lambda: fw.check_input("support-chat-1", "x"))
    assert fail_mode_applies(err.value) and s.ids == []
    s.down = False
    assert (await done(lambda: fw.check_input("support-chat-1", "x"))).allowed


@pytest.mark.parametrize("answer", [{}, {"sessionId": "plain"}, ["aafs1.x"]])
async def test_an_answer_with_no_session_id_is_not_trusted(make, answer):
    s = Server()
    s.start_answer = (200, answer)
    with pytest.raises(AutessaError) as err:
        await done(lambda: make(s).check_input("support-chat-1", "x"))
    assert err.value.code == "BAD_RESPONSE" and not fail_mode_applies(err.value)


@pytest.mark.parametrize("own", ["demo", "Web-Chat", "undefined", "", "42", "x" * 1025, None, 12345678])
async def test_refuses_an_id_that_is_no_conversation_before_any_request(make, own):
    s = Server()
    with pytest.raises(ValidationError):
        await done(lambda: make(s).check_input(own, "x"))
    assert s.calls == []


async def test_only_so_many_ids_are_kept(make, monkeypatch):
    monkeypatch.setattr(_sessions, "_MAX_KEPT", 2)
    s = Server()
    fw = make(s)
    for own in ("support-chat-1", "support-chat-2", "support-chat-1", "support-chat-3", "support-chat-1", "support-chat-2"):
        await done(lambda own=own: fw.sessions.get(own))
    assert [b["conversationId"][-1] for b in s.starts] == ["1", "2", "3", "2"]

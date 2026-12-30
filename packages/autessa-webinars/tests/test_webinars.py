# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
import respx
from autessa.core import ConflictError, PermissionDeniedError, sign_webhook

from autessa.webinars import (
    AsyncWebinars,
    ScriptChangedError,
    Webinars,
    WebinarWebhookPayload,
    embed_snippet,
    verify_webhook_signature,
)

API = "https://api.test/clients/webinars"
EMBED = "https://builder.autessa.com/embed/webinar/0123456789abcdef0123456789abcdef"


def _ok(body):
    return httpx.Response(200, json=body)


def _body(route):
    return json.loads(route.calls.last.request.content)


def _route(path, body):
    return respx.post(f"{API}/{path}").mock(return_value=_ok(body))


@respx.mock
def test_create_posts_the_input_to_save_and_list_unwraps_webinars(opts):
    save = _route("save", {"id": "w1", "title": "Launch day", "status": "SCHEDULED"})
    listed = _route("list", {"webinars": [{"id": "w1", "title": "A"}, {"id": "w2", "title": "B"}]})
    w = Webinars(**opts)
    made = w.create(title="Launch day", starts_at="2027-02-03T17:00:00Z", time_zone="America/New_York",
                    vocabulary=["SecurePass"], white_label=True, questions=[{"label": "Company", "required": True}])
    assert made.id == "w1" and made.status == "SCHEDULED"
    assert _body(save) == {"title": "Launch day", "startsAt": "2027-02-03T17:00:00Z", "timeZone": "America/New_York",
                           "vocabulary": ["SecurePass"], "whiteLabel": True,
                           "questions": [{"label": "Company", "required": True}]}
    assert [x.id for x in w.list()] == ["w1", "w2"]
    assert _body(listed) == {}


@respx.mock
def test_update_reads_the_webinar_and_sends_it_back_with_the_changes(opts):
    get = _route("get", {"id": "w1", "title": "Old", "startsAt": "2027-02-03T17:00:00Z", "timeZone": "UTC",
                         "durationMinutes": 45, "description": "Kept", "hostName": None,
                         "questions": [{"id": "q1", "label": "Company"}], "quality": "HD"})
    save = _route("save", {"id": "w1", "title": "New"})
    assert Webinars(**opts).update("w1", title="New", white_label=True).title == "New"
    assert _body(get) == {"id": "w1"}
    assert _body(save) == {"id": "w1", "title": "New", "startsAt": "2027-02-03T17:00:00Z", "timeZone": "UTC",
                           "durationMinutes": 45, "description": "Kept",
                           "questions": [{"id": "q1", "label": "Company"}], "whiteLabel": True}


@respx.mock
def test_update_can_clear_a_replaced_field(opts):
    _route("get", {"id": "w1", "title": "T", "startsAt": "2027-02-03T17:00:00Z", "timeZone": "UTC", "description": "Gone"})
    save = _route("save", {"id": "w1", "title": "T"})
    Webinars(**opts).update("w1", description=None)
    assert "description" not in _body(save)


@respx.mock
def test_people_registrants_links_and_engagement(opts):
    speaker = _route("speakers/add", {"joinUrl": "https://x.example/join/abc", "emailSent": True})
    host = _route("hosts/add", {"joinUrl": "https://x.example/join/h", "emailSent": True})
    copy = _route("people/copy-links", {"links": [{"joinUrl": "https://x.example/join/def", "emailSent": False}]})
    regs = _route("registrants", {"registrants": [{"joinUrl": "https://x.example/webinar/s?join=1", "emailSent": True,
                                                   "person": {"id": "p1", "role": "ATTENDEE", "name": "Ana"}}]})
    remove = _route("people/remove", {"removed": True})
    links = _route("links/save", {"id": "w1", "title": "T", "publicLinkOn": False})
    eng = _route("engagement", {"version": 3, "polls": [{"id": "pl1", "question": "Q?", "options": ["a", "b"],
                                                         "status": "CLOSED", "counts": [2, 1]}],
                                "questions": [{"id": "aq1", "text": "When?", "name": "Bo", "status": "OPEN", "votes": 4}],
                                "pin": None})
    w = Webinars(**opts)
    assert w.add_speaker("w1", name="Ana Diaz", email="ana@example.com").email_sent is True
    assert _body(speaker) == {"id": "w1", "name": "Ana Diaz", "email": "ana@example.com"}
    w.add_host("w1", name="Bo Lee", email="bo@example.com", headline="CEO")
    assert _body(host) == {"id": "w1", "name": "Bo Lee", "email": "bo@example.com", "headline": "CEO"}
    assert len(w.join_links("w1")) == 1
    assert _body(copy) == {"id": "w1"}
    w.join_links("w1", "p9")
    assert _body(copy) == {"id": "w1", "personId": "p9"}
    assert w.registrants("w1")[0].person.name == "Ana"
    assert _body(regs) == {"id": "w1"}
    assert w.remove_person("w1", "p1") is None
    assert _body(remove) == {"id": "w1", "personId": "p1"}
    w.set_links("w1", public_link_on=False, primary_link="FORM", embed="SITES", embed_sites=["https://example.com"])
    assert _body(links) == {"id": "w1", "publicLinkOn": False, "primaryLink": "FORM", "embed": "SITES",
                            "embedSites": ["https://example.com"]}
    e = w.engagement("w1")
    assert e.version == 3 and e.polls[0].counts == [2, 1] and e.questions[0].votes == 4 and e.pin is None
    assert _body(eng) == {"id": "w1"}


@respx.mock
def test_recordings_url_share_unshare_viewers(opts):
    url = _route("recordings/url", {"url": "https://files.example.com/x.vtt"})
    share = _route("recordings/share", {"publicId": "pub_1", "status": "COPYING", "access": "PASSCODE"})
    unshare = _route("recordings/unshare", {"unshared": True})
    viewers = _route("recordings/viewers", {"viewers": [{"name": "Ana", "company": "Example Co"}]})
    w = Webinars(**opts)
    assert w.recording_url("w1", "r1", "CAPTIONS") == "https://files.example.com/x.vtt"
    assert _body(url) == {"id": "w1", "recordingId": "r1", "file": "CAPTIONS"}
    w.recording_url("w1", "r1")
    assert _body(url)["file"] == "VIDEO"
    assert w.share_recording("w1", "r1", access="PASSCODE", passcode="s3cret", embed="NONE").public_id == "pub_1"
    assert _body(share) == {"id": "w1", "recordingId": "r1", "share": {"access": "PASSCODE", "passcode": "s3cret", "embed": "NONE"}}
    w.unshare_recording("w1", "r1")
    assert _body(unshare) == {"id": "w1", "recordingId": "r1"}
    seen = w.recording_viewers("w1", "r1")
    assert seen[0].name == "Ana" and seen[0].model_extra == {"company": "Example Co"}
    assert _body(viewers) == {"id": "w1", "recordingId": "r1"}


@respx.mock
def test_editing_words_prepare_save_get_revert_public_version(opts):
    words = _route("recordings/words", {"words": [{"t": "Um", "s": 1, "e": 1.3}], "videoUrl": "https://files.example.com/v.mp4",
                                        "suggestions": {"fillers": [{"word": 0, "start": 1, "end": 1.3}], "pauses": []}})
    prepare = _route("recordings/prepare", {"id": "r1", "status": "READY", "editStatus": "PENDING"})
    save = _route("recordings/edit/save", {"id": "e1", "version": 1, "status": "PENDING", "cuts": [[1, 1.3]], "createdAt": "x"})
    get = respx.post(f"{API}/recordings/edit/get").mock(side_effect=[_ok({}), _ok({"edit": {"id": "e1", "version": 1, "status": "READY", "cuts": []}})])
    revert = _route("recordings/edit/revert", {"reverted": True})
    version = _route("recordings/public-version", {"id": "r1", "status": "READY", "publicVersion": "ORIGINAL"})
    w = Webinars(**opts)
    got = w.recording_words("w1", "r1")
    assert got.suggestions.fillers[0].start == 1 and got.words[0].t == "Um"
    assert _body(words) == {"id": "w1", "recordingId": "r1"}
    assert w.prepare_for_editing("w1", "r1").edit_status == "PENDING"
    assert _body(prepare) == {"id": "w1", "recordingId": "r1"}
    edit = w.save_edit("w1", "r1", [(1, 1.3)], trim_start=0.5)
    assert edit.cuts == [(1, 1.3)]
    assert _body(save) == {"id": "w1", "recordingId": "r1", "cuts": [[1, 1.3]], "trimStart": 0.5}
    assert w.get_edit("w1", "r1") is None
    assert w.get_edit("w1", "r1").id == "e1"
    assert _body(get) == {"id": "w1", "recordingId": "r1"}
    w.revert_edit("w1", "r1")
    assert _body(revert) == {"id": "w1", "recordingId": "r1"}
    assert w.set_public_version("w1", "r1", "ORIGINAL").public_version == "ORIGINAL"
    assert _body(version) == {"id": "w1", "recordingId": "r1", "version": "ORIGINAL"}


@respx.mock
def test_clips_and_content(opts):
    content = _route("content/get", {"status": "READY", "summary": "S", "clips": [
        {"id": "c1", "start": 10, "end": 45, "status": "READY", "source": "GENERATED"}],
        "speakers": [{"name": "Ana", "summary": "x", "quotes": [{"text": "Hi", "start": 3}], "xThread": ["1/2", "2/2"]}]})
    regen = _route("content/generate", {"status": "PENDING", "clips": []})
    create = _route("clips/create", {"id": "c2", "start": 60, "end": 95, "status": "PENDING", "source": "MANUAL"})
    update = _route("clips/update", {"id": "c2", "start": 60, "end": 95, "status": "READY", "title": "Better"})
    url = _route("clips/url", {"url": "https://files.example.com/c2-wide.mp4"})
    delete = _route("clips/delete", {"deleted": True})
    w = Webinars(**opts)
    got = w.content("w1", "r1")
    assert got.clips[0].id == "c1" and got.speakers[0].x_thread == ["1/2", "2/2"]
    assert _body(content) == {"id": "w1", "recordingId": "r1"}
    assert w.regenerate_content("w1", "r1").status == "PENDING"
    assert _body(regen) == {"id": "w1", "recordingId": "r1"}
    w.create_clip("w1", "r1", start=60, end=95, title="Pricing", hashtags=["webinars"])
    assert _body(create) == {"id": "w1", "recordingId": "r1", "start": 60, "end": 95, "title": "Pricing", "hashtags": ["webinars"]}
    assert w.update_clip("w1", "c2", title="Better").title == "Better"
    assert _body(update) == {"id": "w1", "clipId": "c2", "title": "Better"}
    assert w.clip_url("w1", "c2", "WIDE") == "https://files.example.com/c2-wide.mp4"
    assert _body(url) == {"id": "w1", "clipId": "c2", "variant": "WIDE"}
    w.clip_url("w1", "c2")
    assert _body(url)["variant"] == "VERTICAL"
    w.delete_clip("w1", "c2")
    assert _body(delete) == {"id": "w1", "clipId": "c2"}


@respx.mock
def test_reminders_stage_limit_and_stage_in_engagement(opts):
    save = _route("save", {"id": "w1", "title": "T", "reminderDayOn": False, "reminderHourOn": True, "maxStageGuests": 3})
    eng = _route("engagement", {"version": 4, "polls": [], "questions": [], "pin": None, "stage": {
        "maxGuests": 3, "seatsLeft": 2, "queue": [{"id": "s1", "personId": "p1", "name": "Ana", "status": "REQUESTED"}],
        "guests": []}})
    w = Webinars(**opts)
    made = w.create(title="T", starts_at="2027-02-03T17:00:00Z", time_zone="UTC", reminder_day_on=False,
                    reminder_hour_on=True, max_stage_guests=3)
    assert made.reminder_day_on is False and made.reminder_hour_on is True and made.max_stage_guests == 3
    assert _body(save) == {"title": "T", "startsAt": "2027-02-03T17:00:00Z", "timeZone": "UTC", "reminderDayOn": False,
                           "reminderHourOn": True, "maxStageGuests": 3}
    stage = w.engagement("w1").stage
    assert stage.max_guests == 3 and stage.seats_left == 2 and stage.queue[0].person_id == "p1"
    assert _body(eng) == {"id": "w1"}


@respx.mock
def test_enhance_audio_and_save_edit_with_silences_filler_mode_and_enhanced_sound(opts):
    enhance = _route("recordings/enhance", {"id": "r1", "status": "READY", "enhanceAudio": True, "enhanced": False,
                                            "soundOnly": False})
    save = _route("recordings/edit/save", {"id": "e2", "version": 2, "status": "PENDING", "cuts": [],
                                           "silences": [[4, 4.4]], "fillerMode": "SILENCE", "enhanceAudio": True})
    w = Webinars(**opts)
    rec = w.enhance_audio("w1", "r1", True)
    assert rec.enhance_audio is True and rec.enhanced is False and rec.sound_only is False
    assert _body(enhance) == {"id": "w1", "recordingId": "r1", "enhanceAudio": True}
    w.enhance_audio("w1", "r1", False)
    assert _body(enhance) == {"id": "w1", "recordingId": "r1", "enhanceAudio": False}
    edit = w.save_edit("w1", "r1", [], silences=[(4, 4.4)], filler_mode="SILENCE", enhance_audio=True)
    assert edit.silences == [(4, 4.4)] and edit.filler_mode == "SILENCE" and edit.enhance_audio is True
    assert _body(save) == {"id": "w1", "recordingId": "r1", "cuts": [], "silences": [[4, 4.4]], "fillerMode": "SILENCE",
                           "enhanceAudio": True}


@respx.mock
def test_clips_carry_their_score(opts):
    _route("content/get", {"status": "READY", "clips": [
        {"id": "c1", "start": 1, "end": 40, "status": "READY", "score": 82, "scoreReason": "strong hook"},
        {"id": "c2", "start": 50, "end": 80, "status": "READY", "source": "MANUAL"}]})
    clips = Webinars(**opts).content("w1", "r1").clips
    assert clips[0].score == 82 and clips[0].score_reason == "strong hook"
    assert clips[1].score is None


@respx.mock
def test_translations_get_request_remove_url(opts):
    answer = {"languages": [{"code": "es", "name": "Spanish"}], "translations": [
        {"language": "es", "name": "Spanish", "version": "ORIGINAL", "status": "PENDING"}],
        "hasCaptions": True, "hasTranscript": True, "shownVersion": "ORIGINAL"}
    get = _route("recordings/translations/get", answer)
    request = _route("recordings/translations/request", answer)
    remove = _route("recordings/translations/remove", {**answer, "translations": []})
    url = _route("recordings/translations/url", {"url": "https://files.example.com/es.vtt"})
    w = Webinars(**opts)
    got = w.translations("w1", "r1")
    assert got.languages[0].code == "es" and got.translations[0].status == "PENDING" and got.shown_version == "ORIGINAL"
    assert _body(get) == {"id": "w1", "recordingId": "r1"}
    w.request_translations("w1", "r1", ["es", "fr"])
    assert _body(request) == {"id": "w1", "recordingId": "r1", "languages": ["es", "fr"]}
    assert w.remove_translation("w1", "r1", "es").translations == []
    assert _body(remove) == {"id": "w1", "recordingId": "r1", "language": "es"}
    assert w.translation_url("w1", "r1", "es") == "https://files.example.com/es.vtt"
    assert _body(url) == {"id": "w1", "recordingId": "r1", "language": "es", "file": "CAPTIONS"}
    w.translation_url("w1", "r1", "es", "TRANSCRIPT", "EDITED")
    assert _body(url) == {"id": "w1", "recordingId": "r1", "language": "es", "file": "TRANSCRIPT", "version": "EDITED"}


@respx.mock
def test_registration_sync_routes(opts):
    listed = _route("sync/list", {"destinations": [{"id": "d1", "kind": "WEBHOOK", "enabled": True,
                                                    "urlHost": "hooks.example.com"}]})
    hook = _route("sync/webhook/add", {"id": "d1", "kind": "WEBHOOK", "enabled": True, "urlHost": "hooks.example.com",
                                       "secret": "whsec_once"})
    hubspot = _route("sync/hubspot/connect", {"id": "d2", "kind": "HUBSPOT", "enabled": True, "tokenHint": "abcd",
                                              "listId": "12", "marketingEvent": False})
    update = _route("sync/update", {"id": "d1", "kind": "WEBHOOK", "enabled": False})
    remove = _route("sync/remove", {"removed": True})
    test = _route("sync/test", {"id": "x1", "destinationId": "d1", "event": "TEST", "status": "DELIVERED",
                                "attempts": 1, "httpStatus": 200})
    deliveries = _route("sync/deliveries", {"deliveries": [{"id": "x1", "destinationId": "d1", "event": "REGISTERED",
                                                            "status": "SKIPPED", "attempts": 0}]})
    w = Webinars(**opts)
    assert w.sync_destinations("w1")[0].url_host == "hooks.example.com"
    assert _body(listed) == {"id": "w1"}
    assert w.add_webhook("w1", "https://hooks.example.com/autessa").secret == "whsec_once"
    assert _body(hook) == {"id": "w1", "url": "https://hooks.example.com/autessa"}
    assert w.connect_hubspot("w1", "pat-na1-token", list_id="12", marketing_event=False).token_hint == "abcd"
    assert _body(hubspot) == {"id": "w1", "token": "pat-na1-token", "listId": "12", "marketingEvent": False}
    w.connect_hubspot("w1", "pat-na1-token")
    assert _body(hubspot) == {"id": "w1", "token": "pat-na1-token"}
    assert w.update_destination("w1", "d1", enabled=False).enabled is False
    assert _body(update) == {"id": "w1", "destinationId": "d1", "enabled": False}
    w.update_destination("w1", "d2", list_id="", marketing_event=True)
    assert _body(update) == {"id": "w1", "destinationId": "d2", "listId": "", "marketingEvent": True}
    assert w.remove_destination("w1", "d1") is None
    assert _body(remove) == {"id": "w1", "destinationId": "d1"}
    assert w.test_destination("w1", "d1").http_status == 200
    assert _body(test) == {"id": "w1", "destinationId": "d1"}
    assert w.deliveries("w1", "d1", 50)[0].status == "SKIPPED"
    assert _body(deliveries) == {"id": "w1", "destinationId": "d1", "limit": 50}
    w.deliveries("w1", "d1")
    assert _body(deliveries) == {"id": "w1", "destinationId": "d1"}


@respx.mock
def test_teleprompter_read_save_and_script_changed(opts):
    get = _route("teleprompter", {"script": {"kind": "SCRIPT", "text": "Hello", "version": 3}, "notes": None})
    save = respx.post(f"{API}/teleprompter/save").mock(side_effect=[
        _ok({"script": {"kind": "SCRIPT", "text": "Hello all", "version": 4}}),
        httpx.Response(409, json={"errors": ["Someone else changed the script."], "errorCode": "SCRIPT_CHANGED", "error": {"code": "SCRIPT_CHANGED", "message": "Someone else changed the script."}}),
        httpx.Response(409, json={"errors": ["Something else."], "errorCode": "OTHER", "error": {"code": "OTHER"}}),
    ])
    w = Webinars(**opts)
    t = w.teleprompter("w1")
    assert t.script.version == 3 and t.notes is None
    assert _body(get) == {"id": "w1"}
    assert w.save_teleprompter("w1", kind="SCRIPT", text="Hello all", base_version=3).script.version == 4
    assert _body(save) == {"id": "w1", "kind": "SCRIPT", "text": "Hello all", "baseVersion": 3}
    with pytest.raises(ScriptChangedError) as err:
        w.save_teleprompter("w1", kind="SCRIPT", text="x", base_version=3)
    assert err.value.status == 409 and err.value.code == "SCRIPT_CHANGED" and isinstance(err.value, ConflictError)
    with pytest.raises(ConflictError) as other:
        w.save_teleprompter("w1", kind="NOTES", text="")
    assert not isinstance(other.value, ScriptChangedError)


def test_checks_v3_arguments_before_calling(opts):
    w = Webinars(**opts)  # no mock routes: any request would fail
    with pytest.raises(ValueError, match="end after start"):
        w.save_edit("w1", "r1", [], silences=[(3, 1)])
    with pytest.raises(ValueError, match="CUT or SILENCE"):
        w.save_edit("w1", "r1", [], filler_mode="MUTE")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="True or False"):
        w.enhance_audio("w1", "r1", "yes")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="recording_id is required"):
        w.enhance_audio("w1", "", True)
    with pytest.raises(ValueError, match="at least one language"):
        w.request_translations("w1", "r1", [])
    with pytest.raises(ValueError, match="at least one language"):
        w.request_translations("w1", "r1", "es")
    with pytest.raises(ValueError, match="language is required"):
        w.remove_translation("w1", "r1", "")
    with pytest.raises(ValueError, match="url is required"):
        w.add_webhook("w1", "")
    with pytest.raises(ValueError, match="token is required"):
        w.connect_hubspot("w1", " ")
    with pytest.raises(ValueError, match="destination_id is required"):
        w.update_destination("w1", "", enabled=True)
    with pytest.raises(ValueError, match="1 to 200"):
        w.deliveries("w1", "d1", 500)
    with pytest.raises(ValueError, match="SCRIPT or NOTES"):
        w.save_teleprompter("w1", kind="DRAFT", text="x")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="id is required"):
        w.teleprompter("")
    with pytest.raises(TypeError, match="Unknown webinar field"):
        w.create(title="T", starts_at="x", time_zone="UTC", max_guests=2)  # type: ignore[call-arg]


def test_checks_arguments_before_calling(opts):
    w = Webinars(**opts)  # no mock routes: any request would fail
    with pytest.raises(ValueError, match="id is required"):
        w.get("")
    with pytest.raises(ValueError, match="recording_id is required"):
        w.content("w1", " ")
    with pytest.raises(ValueError, match="clip_id is required"):
        w.delete_clip("w1", "")
    with pytest.raises(ValueError, match="at least one site"):
        w.set_links("w1", embed="SITES")
    with pytest.raises(ValueError, match="at least one site"):
        w.share_recording("w1", "r1", access="OPEN", embed="SITES", embed_sites=[])
    with pytest.raises(ValueError, match="end after start"):
        w.save_edit("w1", "r1", [(5, 2)])
    with pytest.raises(ValueError, match="end after start"):
        w.save_edit("w1", "r1", [(-1, 2)])
    with pytest.raises(ValueError, match="end after start"):
        w.save_edit("w1", "r1", [(1,)])
    with pytest.raises(ValueError, match="end after start"):
        w.create_clip("w1", "r1", start=10, end=10)
    with pytest.raises(ValueError, match="time_zone is required"):
        w.create(title="T", starts_at="2027-02-03T17:00:00Z")  # type: ignore[call-arg]
    with pytest.raises(TypeError, match="Unknown webinar field: startsAt"):
        w.create(title="T", starts_at="x", time_zone="UTC", startsAt="y")  # type: ignore[call-arg]
    with pytest.raises(TypeError, match="Unknown clip field"):
        w.update_clip("w1", "c1", colour="red")  # type: ignore[call-arg]


@respx.mock
@pytest.mark.parametrize("code", ["WEBINARS_PERMISSION_REQUIRED", "WEBINARS_KEY_REQUIRED"])
def test_a_key_without_webinars_is_a_permission_error(opts, code):
    respx.post(f"{API}/list").mock(return_value=httpx.Response(403, json={"code": code, "message": "No Webinars permission"}))
    with pytest.raises(PermissionDeniedError) as err:
        Webinars(**opts).list()
    assert err.value.status == 403 and err.value.code == code


@respx.mock
async def test_async_webinars(opts):
    _route("get", {"id": "w1", "title": "Old", "startsAt": "2027-02-03T17:00:00Z", "timeZone": "UTC"})
    save = _route("save", {"id": "w1", "title": "New"})
    _route("list", {"webinars": [{"id": "w1", "title": "New"}]})
    _route("recordings/edit/get", {})
    _route("clips/url", {"url": "https://files.example.com/c.mp4"})
    speaker = _route("speakers/add", {"joinUrl": "https://x.example/join/abc", "emailSent": False})
    async with AsyncWebinars(**opts) as w:
        assert (await w.update("w1", title="New")).title == "New"
        assert _body(save) == {"id": "w1", "title": "New", "startsAt": "2027-02-03T17:00:00Z", "timeZone": "UTC"}
        assert [x.id for x in await w.list()] == ["w1"]
        assert await w.get_edit("w1", "r1") is None
        assert await w.clip_url("w1", "c1") == "https://files.example.com/c.mp4"
        assert (await w.add_speaker("w1", name="Ana", email="ana@example.com")).email_sent is False
        assert _body(speaker) == {"id": "w1", "name": "Ana", "email": "ana@example.com"}
        with pytest.raises(ValueError, match="end after start"):
            await w.save_edit("w1", "r1", [(3, 1)])


@respx.mock
async def test_async_v3_methods(opts):
    enhance = _route("recordings/enhance", {"id": "r1", "status": "READY", "enhanceAudio": True})
    _route("recordings/translations/get", {"languages": [{"code": "es", "name": "Spanish"}], "translations": []})
    hook = _route("sync/webhook/add", {"id": "d1", "kind": "WEBHOOK", "secret": "whsec_once"})
    _route("sync/deliveries", {"deliveries": [{"id": "x1", "event": "TEST", "status": "DELIVERED"}]})
    respx.post(f"{API}/teleprompter/save").mock(return_value=httpx.Response(
        409, json={"errors": ["Someone else changed the script."], "errorCode": "SCRIPT_CHANGED", "error": {"code": "SCRIPT_CHANGED", "message": "Someone else changed the script."}}))
    async with AsyncWebinars(**opts) as w:
        assert (await w.enhance_audio("w1", "r1", True)).enhance_audio is True
        assert _body(enhance) == {"id": "w1", "recordingId": "r1", "enhanceAudio": True}
        assert (await w.translations("w1", "r1")).languages[0].code == "es"
        assert (await w.add_webhook("w1", "https://hooks.example.com/a")).secret == "whsec_once"
        assert _body(hook) == {"id": "w1", "url": "https://hooks.example.com/a"}
        assert (await w.deliveries("w1", "d1", 5))[0].status == "DELIVERED"
        with pytest.raises(ScriptChangedError):
            await w.save_teleprompter("w1", kind="SCRIPT", text="x", base_version=1)


# ---- webhook signatures -----------------------------------------------------------------------------

_SECRET = "whsec_test"
_NOW = 1_800_000_000
_PAYLOAD = json.dumps({
    "event": "webinar.attendance", "deliveryId": "x1",
    "webinar": {"id": "w1", "title": "Launch day", "startsAt": "2027-02-03T17:00:00Z", "timeZone": "UTC"},
    "registrant": {"id": "p1", "name": "Ana Diaz", "email": "ana@example.com",
                   "answers": [{"question": "Company", "answer": "Example Inc"}], "marketingOptIn": True,
                   "registeredAt": "2027-01-20T15:04:05Z"},
    "attendance": {"joined": True, "joinedAt": "2027-02-03T17:01:10Z", "minutesWatched": 42},
})


def test_verify_webhook_signature_accepts_what_autessa_sends():
    header = sign_webhook(_PAYLOAD, _NOW, _SECRET)
    assert header.startswith("sha256=") and len(header) == 7 + 64
    assert verify_webhook_signature(_SECRET, str(_NOW), _PAYLOAD, header, now=_NOW) is True
    assert verify_webhook_signature(_SECRET, str(_NOW), _PAYLOAD.encode(), header, now=_NOW) is True
    event = WebinarWebhookPayload.model_validate_json(_PAYLOAD)
    assert event.event == "webinar.attendance" and event.registrant.answers[0].question == "Company"
    assert event.attendance.minutes_watched == 42 and event.webinar.time_zone == "UTC"


def test_verify_webhook_signature_refuses_a_bad_signature():
    header = sign_webhook(_PAYLOAD, _NOW, _SECRET)
    assert verify_webhook_signature(_SECRET, str(_NOW), _PAYLOAD, "sha256=" + "0" * 64, now=_NOW) is False
    assert verify_webhook_signature(_SECRET, str(_NOW), _PAYLOAD + " ", header, now=_NOW) is False
    assert verify_webhook_signature("whsec_other", str(_NOW), _PAYLOAD, header, now=_NOW) is False
    assert verify_webhook_signature(_SECRET, str(_NOW + 1), _PAYLOAD, header, now=_NOW) is False
    assert verify_webhook_signature(_SECRET, str(_NOW), _PAYLOAD, None, now=_NOW) is False
    assert verify_webhook_signature(_SECRET, None, _PAYLOAD, header, now=_NOW) is False


def test_verify_webhook_signature_refuses_a_stale_timestamp():
    header = sign_webhook(_PAYLOAD, _NOW, _SECRET)
    assert verify_webhook_signature(_SECRET, str(_NOW), _PAYLOAD, header, now=_NOW + 600) is False
    assert verify_webhook_signature(_SECRET, str(_NOW), _PAYLOAD, header, 900, now=_NOW + 600) is True


# ---- embed ------------------------------------------------------------------------------------------


def test_embed_snippet_iframe_view_and_escaping():
    html = embed_snippet(EMBED, view="register", title='Launch "day" <live> & more')
    assert f'src="{EMBED}?view=register"' in html
    assert 'title="Launch &quot;day&quot; &lt;live&gt; &amp; more"' in html
    assert 'id="autessa-webinar-0123456789abcdef0123456789abcdef"' in html
    assert 'allow="autoplay; fullscreen; picture-in-picture; screen-wake-lock" allowfullscreen' in html
    assert "height:720px" in html
    assert "<live>" not in html


def test_embed_snippet_script_only_listens_to_its_frame_and_origin():
    html = embed_snippet(EMBED)
    assert f'src="{EMBED}"' in html and 'title="Webinar"' in html
    assert "document.getElementById('autessa-webinar-0123456789abcdef0123456789abcdef')" in html
    assert "e.origin!=='https://builder.autessa.com'" in html
    assert "e.source!==f.contentWindow" in html
    assert "d.type==='autessa-webinar:resize'" in html
    assert "Math.max(320,Math.min(4000,Math.round(d.height)))+'px'" in html


def test_embed_snippet_matches_the_javascript_output_exactly():
    expected = (
        '<iframe id="autessa-webinar-0123456789abcdef0123456789abcdef" '
        f'src="{EMBED}?view=watch" title="Webinar" style="width:100%;height:900px;border:0" '
        'allow="autoplay; fullscreen; picture-in-picture; screen-wake-lock" allowfullscreen></iframe>\n'
        "<script>(function(){var f=document.getElementById('autessa-webinar-0123456789abcdef0123456789abcdef');"
        "window.addEventListener('message',function(e){if(e.origin!=='https://builder.autessa.com'||!f||"
        "e.source!==f.contentWindow)return;var d=e.data;if(d&&d.type==='autessa-webinar:resize'&&"
        "typeof d.height==='number')f.style.height=Math.max(320,Math.min(4000,Math.round(d.height)))+'px';});})();"
        "</script>"
    )
    assert embed_snippet(EMBED, "watch", 900) == expected


def test_embed_snippet_height_is_clamped_and_rounded():
    assert "height:320px" in embed_snippet(EMBED, height=10)
    assert "height:4000px" in embed_snippet(EMBED, height=99999)
    assert "height:1235px" in embed_snippet(EMBED, height=1234.5)
    with pytest.raises(ValueError):
        embed_snippet(EMBED, height=float("nan"))


def test_embed_snippet_keeps_the_port_and_replaces_an_old_view():
    html = embed_snippet("https://webinars.example.com:8443/embed/webinar/abcdefghijklmnop?view=replay&x=1", view="watch")
    assert 'src="https://webinars.example.com:8443/embed/webinar/abcdefghijklmnop?x=1&amp;view=watch"' in html
    assert "e.origin!=='https://webinars.example.com:8443'" in html
    assert "e.origin!=='https://builder.autessa.com'" in embed_snippet(
        "https://builder.autessa.com:443/embed/webinar/abcdefghijklmnop")


@pytest.mark.parametrize("bad, message", [
    ("http://builder.autessa.com/embed/webinar/0123456789abcdef", "https"),
    ("https://evil.example/somewhere", "embed link"),
    ("https://builder.autessa.com/embed/webinar/short", "embed link"),
    ("https://builder.autessa.com/embed/webinar/" + "a" * 65, "embed link"),
    ("https://builder.autessa.com/embed/webinar/0123456789abcdef/extra", "embed link"),
    ("https://builder.autessa.com/embed/webinar/0123456789abcde'", "embed link"),
    ("https://bad'host.example/embed/webinar/0123456789abcdef", "embed link"),
    ("javascript:alert(1)", "embed link"),
    ("not a url", "embed link"),
    ("", "embed link"),
])
def test_embed_snippet_refuses_anything_but_an_https_webinar_embed_link(bad, message):
    with pytest.raises(ValueError, match=message):
        embed_snippet(bad)

# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Autessa Webinars from your own code."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any, List  # noqa: UP035  (each class has a method named list)

from autessa.core import AsyncFeature, ConflictError, SyncFeature
from pydantic import BaseModel
from pydantic.alias_generators import to_camel
from typing_extensions import Unpack

from ._models import (
    Clip,
    ClipChanges,
    ClipFile,
    Cut,
    EmbedSites,
    Engagement,
    FillerMode,
    LinksInput,
    PersonLink,
    PublicVersion,
    RecordingContent,
    RecordingEdit,
    RecordingFile,
    RecordingShare,
    RecordingViewer,
    RecordingWords,
    ShareAccess,
    SyncDelivery,
    SyncDestination,
    Teleprompter,
    TeleprompterKind,
    TranslationFile,
    TranslationsResponse,
    Webinar,
    WebinarChanges,
    WebinarInput,
    WebinarRecording,
)

__all__ = ["Webinars", "AsyncWebinars", "ScriptChangedError"]


class ScriptChangedError(ConflictError):
    """409 ``SCRIPT_CHANGED``: someone saved the teleprompter since the version you started from. Read it again and
    merge your change."""

_ROOT = "/clients/webinars"
_WEBINAR_FIELDS = frozenset(WebinarInput.__annotations__) | frozenset(WebinarChanges.__annotations__)
_LINK_FIELDS = frozenset(LinksInput.__annotations__)
_CLIP_FIELDS = frozenset(ClipChanges.__annotations__)
#: What update reads back and sends again, because the server replaces these with what it is sent.
_KEPT = ("title", "starts_at", "time_zone", "duration_minutes", "description", "host_name", "brand_color", "questions")


def _required(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required.")
    return value


def _ids(webinar_id: str, recording_id: str) -> dict[str, Any]:
    return {"id": _required(webinar_id, "id"), "recordingId": _required(recording_id, "recording_id")}


def _clip_ids(webinar_id: str, clip_id: str) -> dict[str, Any]:
    return {"id": _required(webinar_id, "id"), "clipId": _required(clip_id, "clip_id")}


def _plain(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(by_alias=True, exclude_none=True, mode="json")
    if isinstance(value, Mapping):
        return {k: _plain(v) for k, v in value.items() if v is not None}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def _wire(fields: Mapping[str, Any], allowed: frozenset[str], what: str) -> dict[str, Any]:
    """Snake-case keyword arguments as the camelCase JSON body. Fields set to None are left out."""
    unknown = sorted(k for k in fields if k not in allowed)
    if unknown:
        raise TypeError(f"Unknown {what} field: {', '.join(unknown)}")
    return {to_camel(k): _plain(v) for k, v in fields.items() if v is not None}


def _create_body(fields: Mapping[str, Any]) -> dict[str, Any]:
    for name in ("title", "starts_at", "time_zone"):
        _required(fields.get(name), name)
    return _wire(fields, _WEBINAR_FIELDS, "webinar")


def _update_body(webinar_id: str, now: Webinar, changes: Mapping[str, Any]) -> dict[str, Any]:
    """The webinar as it is, with the changes on top. A change set to None clears that field."""
    _wire(changes, _WEBINAR_FIELDS, "webinar")  # checks the names
    merged: dict[str, Any] = {name: getattr(now, name) for name in _KEPT}
    merged.update(changes)
    return {"id": webinar_id, **_wire(merged, _WEBINAR_FIELDS, "webinar")}


def _links_body(webinar_id: str, links: Mapping[str, Any]) -> dict[str, Any]:
    if links.get("embed") == "SITES" and not links.get("embed_sites"):
        raise ValueError("embed SITES needs at least one site in embed_sites.")
    return {"id": _required(webinar_id, "id"), **_wire(links, _LINK_FIELDS, "links")}


def _person_body(webinar_id: str, name: str, email: str, headline: str | None) -> dict[str, Any]:
    body = {"id": _required(webinar_id, "id"), "name": _required(name, "name"), "email": _required(email, "email")}
    if headline is not None:
        body["headline"] = headline
    return body


def _join_links_body(webinar_id: str, person_id: str | None) -> dict[str, Any]:
    body = {"id": _required(webinar_id, "id")}
    if person_id:
        body["personId"] = person_id
    return body


def _share_body(webinar_id: str, recording_id: str, access: ShareAccess, passcode: str | None,
                allow_download: bool | None, embed: EmbedSites | None,
                embed_sites: Sequence[str] | None) -> dict[str, Any]:
    if embed == "SITES" and not embed_sites:
        raise ValueError("embed SITES needs at least one site in embed_sites.")
    share = {"access": _required(access, "access"), "passcode": passcode, "allowDownload": allow_download,
             "embed": embed, "embedSites": None if embed_sites is None else list(embed_sites)}
    return {**_ids(webinar_id, recording_id), "share": {k: v for k, v in share.items() if v is not None}}


def _ranges(ranges: Sequence[Cut], what: str) -> list[list[float]]:
    wire: list[list[float]] = []
    for cut in ranges:
        try:
            start, end = cut
        except (TypeError, ValueError):
            start, end = math.nan, math.nan
        if not (_finite(start) and _finite(end) and start >= 0 and end > start):
            raise ValueError(f"Each {what} is (start, end) in seconds, with end after start.")
        wire.append([start, end])
    return wire


def _edit_body(webinar_id: str, recording_id: str, cuts: Sequence[Cut], trim_start: float | None,
               trim_end: float | None, silences: Sequence[Cut] | None = None, filler_mode: FillerMode | None = None,
               enhance_audio: bool | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {**_ids(webinar_id, recording_id), "cuts": _ranges(cuts, "cut")}
    if silences is not None:
        body["silences"] = _ranges(silences, "silence")
    if filler_mode is not None:
        if filler_mode not in ("CUT", "SILENCE"):
            raise ValueError("filler_mode is CUT or SILENCE.")
        body["fillerMode"] = filler_mode
    if enhance_audio is not None:
        body["enhanceAudio"] = _bool(enhance_audio, "enhance_audio")
    if trim_start is not None:
        body["trimStart"] = trim_start
    if trim_end is not None:
        body["trimEnd"] = trim_end
    return body


def _bool(value: Any, name: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{name} is True or False.")
    return value


def _enhance_body(webinar_id: str, recording_id: str, on: bool) -> dict[str, Any]:
    return {**_ids(webinar_id, recording_id), "enhanceAudio": _bool(on, "on")}


def _languages_body(webinar_id: str, recording_id: str, languages: Sequence[str]) -> dict[str, Any]:
    if isinstance(languages, str) or not languages or any(not isinstance(x, str) or not x.strip() for x in languages):
        raise ValueError("languages needs at least one language code.")
    return {**_ids(webinar_id, recording_id), "languages": list(languages)}


def _language_body(webinar_id: str, recording_id: str, language: str) -> dict[str, Any]:
    return {**_ids(webinar_id, recording_id), "language": _required(language, "language")}


def _translation_url_body(webinar_id: str, recording_id: str, language: str, file: TranslationFile,
                          version: PublicVersion | None) -> dict[str, Any]:
    body = {**_language_body(webinar_id, recording_id, language), "file": _required(file, "file")}
    if version is not None:
        body["version"] = version
    return body


def _sync_ids(webinar_id: str, destination_id: str) -> dict[str, Any]:
    return {"id": _required(webinar_id, "id"), "destinationId": _required(destination_id, "destination_id")}


def _webhook_body(webinar_id: str, url: str) -> dict[str, Any]:
    return {"id": _required(webinar_id, "id"), "url": _required(url, "url")}


def _hubspot_body(webinar_id: str, token: str, list_id: str | None, marketing_event: bool | None) -> dict[str, Any]:
    body = {"id": _required(webinar_id, "id"), "token": _required(token, "token")}
    if list_id is not None:
        body["listId"] = list_id
    if marketing_event is not None:
        body["marketingEvent"] = marketing_event
    return body


def _destination_body(webinar_id: str, destination_id: str, enabled: bool | None, url: str | None,
                      list_id: str | None, marketing_event: bool | None) -> dict[str, Any]:
    changes = {"enabled": enabled, "url": url, "listId": list_id, "marketingEvent": marketing_event}
    return {**_sync_ids(webinar_id, destination_id), **{k: v for k, v in changes.items() if v is not None}}


def _deliveries_body(webinar_id: str, destination_id: str, limit: int | None) -> dict[str, Any]:
    body = _sync_ids(webinar_id, destination_id)
    if limit is not None:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("limit is 1 to 200.")
        body["limit"] = limit
    return body


def _teleprompter_body(webinar_id: str, kind: TeleprompterKind, text: str, base_version: int | None) -> dict[str, Any]:
    if kind not in ("SCRIPT", "NOTES"):
        raise ValueError("kind is SCRIPT or NOTES.")
    if not isinstance(text, str):
        raise ValueError("text is required (an empty string clears it).")
    body: dict[str, Any] = {"id": _required(webinar_id, "id"), "kind": kind, "text": text}
    if base_version is not None:
        body["baseVersion"] = base_version
    return body


def _script_changed(e: ConflictError) -> ConflictError:
    if e.code != "SCRIPT_CHANGED":
        return e
    return ScriptChangedError(e.message, status=e.status, code=e.code, request_id=e.request_id, details=e.details,
                              hint=e.hint)


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _clip_body(webinar_id: str, recording_id: str, start: float, end: float, title: str | None,
               caption: str | None, hashtags: Sequence[str] | None) -> dict[str, Any]:
    if not (_finite(start) and _finite(end) and start >= 0 and end > start):
        raise ValueError("A clip needs start and end in seconds, with end after start.")
    extra = {"title": title, "caption": caption, "hashtags": None if hashtags is None else list(hashtags)}
    return {**_ids(webinar_id, recording_id), "start": start, "end": end,
            **{k: v for k, v in extra.items() if v is not None}}


def _items(out: Any, key: str) -> list[Any]:
    return list((out or {}).get(key) or [])


class Webinars(SyncFeature):
    """Autessa Webinars from your own code: make webinars, add speakers, read who registered, read polls and
    questions, share and edit recordings, and get the short clips and content made from them.

    The key acts as you, so it reaches the webinars you could open in Autessa and needs your Webinars permission.

    Example::

        from autessa.webinars import Webinars

        webinars = Webinars()
        w = webinars.create(title="Launch day", starts_at="2027-02-03T17:00:00Z", time_zone="America/New_York")
        webinars.add_speaker(w.id, name="Ana Diaz", email="ana@example.com")
        print(w.primary_url, w.embed_snippet)
    """

    feature = "webinars"

    def _post(self, route: str, body: dict[str, Any]) -> Any:
        return self._request("POST", f"{_ROOT}/{route}", json=body) or {}

    def list(self) -> List[Webinar]:
        """The company's webinars for an admin, otherwise the ones you run. Newest start first, up to 200."""
        return [Webinar.model_validate(w) for w in _items(self._post("list", {}), "webinars")]

    def get(self, webinar_id: str) -> Webinar:
        """One webinar, with its people, recordings and links."""
        return Webinar.model_validate(self._post("get", {"id": _required(webinar_id, "id")}))

    def create(self, **fields: Unpack[WebinarInput]) -> Webinar:
        """Makes a webinar. ``title``, ``starts_at`` and ``time_zone`` are required. Needs the company's Webinars
        plan to be on."""
        return Webinar.model_validate(self._post("save", _create_body(fields)))

    def update(self, webinar_id: str, **changes: Unpack[WebinarChanges]) -> Webinar:
        """Changes a webinar that hasn't ended.

        The server replaces the title, times, description and questions with what it is sent, so this reads the
        webinar first and sends it back with your changes. A field you leave out keeps its value.
        """
        now = self.get(webinar_id)
        return Webinar.model_validate(self._post("save", _update_body(webinar_id, now, changes)))

    def set_links(self, webinar_id: str, **links: Unpack[LinksInput]) -> Webinar:
        """Turns the Form and Public links on or off, picks the one handed out, and sets which sites may embed it
        (``embed="SITES"`` with ``embed_sites=["https://www.example.com"]``)."""
        return Webinar.model_validate(self._post("links/save", _links_body(webinar_id, links)))

    def add_speaker(self, webinar_id: str, *, name: str, email: str, headline: str | None = None) -> PersonLink:
        """Adds a speaker. Autessa emails them their own join link (it leads on stage) and returns it."""
        return PersonLink.model_validate(self._post("speakers/add", _person_body(webinar_id, name, email, headline)))

    def add_host(self, webinar_id: str, *, name: str, email: str, headline: str | None = None) -> PersonLink:
        """Adds a host. Hosts must be people in your company."""
        return PersonLink.model_validate(self._post("hosts/add", _person_body(webinar_id, name, email, headline)))

    def join_links(self, webinar_id: str, person_id: str | None = None) -> List[PersonLink]:
        """New join links for every host and speaker (or one person), emailing nobody. Older links keep working."""
        out = self._post("people/copy-links", _join_links_body(webinar_id, person_id))
        return [PersonLink.model_validate(x) for x in _items(out, "links")]

    def registrants(self, webinar_id: str) -> List[PersonLink]:
        """Everyone registered, with their answers and the link they join by."""
        out = self._post("registrants", {"id": _required(webinar_id, "id")})
        return [PersonLink.model_validate(x) for x in _items(out, "registrants")]

    def remove_person(self, webinar_id: str, person_id: str) -> None:
        """Removes a host, speaker or registrant; whoever is watching is disconnected."""
        self._post("people/remove", {"id": _required(webinar_id, "id"), "personId": _required(person_id, "person_id")})

    def engagement(self, webinar_id: str) -> Engagement:
        """Polls with their results and the audience's questions with who asked them."""
        return Engagement.model_validate(self._post("engagement", {"id": _required(webinar_id, "id")}))

    def recording_url(self, webinar_id: str, recording_id: str, file: RecordingFile = "VIDEO") -> str:
        """A link (good for an hour) to download a recording's video, transcript or captions."""
        return self._post("recordings/url", {**_ids(webinar_id, recording_id), "file": file})["url"]

    def share_recording(
        self,
        webinar_id: str,
        recording_id: str,
        *,
        access: ShareAccess,
        passcode: str | None = None,
        allow_download: bool | None = None,
        embed: EmbedSites | None = None,
        embed_sites: Sequence[str] | None = None,
    ) -> RecordingShare:
        """Shares a recording publicly: ``OPEN``, behind a ``PASSCODE``, or behind the webinar's ``FORM``.

        With PASSCODE, give a new ``passcode`` or leave it out to keep the current one.
        """
        body = _share_body(webinar_id, recording_id, access, passcode, allow_download, embed, embed_sites)
        return RecordingShare.model_validate(self._post("recordings/share", body))

    def unshare_recording(self, webinar_id: str, recording_id: str) -> None:
        """Stops sharing a recording. Its public links stop working."""
        self._post("recordings/unshare", _ids(webinar_id, recording_id))

    def recording_viewers(self, webinar_id: str, recording_id: str) -> List[RecordingViewer]:
        """Who filled in a shared recording's form."""
        out = self._post("recordings/viewers", _ids(webinar_id, recording_id))
        return [RecordingViewer.model_validate(x) for x in _items(out, "viewers")]

    # ---- editing a recording ------------------------------------------------------------------------

    def recording_words(self, webinar_id: str, recording_id: str) -> RecordingWords:
        """The recording's timed words with speaker names, a link to the video, suggested cuts and the current edit."""
        return RecordingWords.model_validate(self._post("recordings/words", _ids(webinar_id, recording_id)))

    def prepare_for_editing(self, webinar_id: str, recording_id: str) -> WebinarRecording:
        """A recording from before editing has no timed words: this transcribes it again to keep them."""
        return WebinarRecording.model_validate(self._post("recordings/prepare", _ids(webinar_id, recording_id)))

    def save_edit(
        self,
        webinar_id: str,
        recording_id: str,
        cuts: Sequence[Cut],
        *,
        trim_start: float | None = None,
        trim_end: float | None = None,
        silences: Sequence[Cut] | None = None,
        filler_mode: FillerMode | None = None,
        enhance_audio: bool | None = None,
    ) -> RecordingEdit:
        """Saves an edit: the ranges to cut, ``(start, end)`` in seconds of the original, and trims (seconds to
        drop from the start, and the second to end at).

        ``silences`` are ranges to mute instead of cut: the picture and timing stay, and their words leave the
        captions and transcript. ``filler_mode`` (``CUT`` or ``SILENCE``) records how filler words were handled, so
        the editor in Autessa opens the same way. ``enhance_audio`` renders with the enhanced sound; left out, the
        recording's current choice.

        The edited video renders in the background; the public listing plays it once ready (unless
        :meth:`set_public_version` says ORIGINAL). The original is never changed.
        """
        body = _edit_body(webinar_id, recording_id, cuts, trim_start, trim_end, silences, filler_mode, enhance_audio)
        return RecordingEdit.model_validate(self._post("recordings/edit/save", body))

    def get_edit(self, webinar_id: str, recording_id: str) -> RecordingEdit | None:
        """The current edit, or None when there is none."""
        edit = self._post("recordings/edit/get", _ids(webinar_id, recording_id)).get("edit")
        return RecordingEdit.model_validate(edit) if edit else None

    def revert_edit(self, webinar_id: str, recording_id: str) -> None:
        """Back to the original recording."""
        self._post("recordings/edit/revert", _ids(webinar_id, recording_id))

    def enhance_audio(self, webinar_id: str, recording_id: str, on: bool) -> WebinarRecording:
        """Turns the enhanced sound on or off: noise reduced and loudness levelled to -16 LUFS.

        The edit (or, with no edit, an "enhanced original") renders again and the public listing plays it; clips
        follow. The original is never changed.
        """
        return WebinarRecording.model_validate(self._post("recordings/enhance", _enhance_body(webinar_id, recording_id, on)))

    def set_public_version(self, webinar_id: str, recording_id: str, version: PublicVersion) -> WebinarRecording:
        """What the public listing plays: the ``EDITED`` recording (once rendered) or the ``ORIGINAL``."""
        body = {**_ids(webinar_id, recording_id), "version": _required(version, "version")}
        return WebinarRecording.model_validate(self._post("recordings/public-version", body))

    # ---- clips and content --------------------------------------------------------------------------

    def content(self, webinar_id: str, recording_id: str) -> RecordingContent:
        """The summary, chapters, takeaways, content per speaker and clips made from a recording."""
        return RecordingContent.model_validate(self._post("content/get", _ids(webinar_id, recording_id)))

    def regenerate_content(self, webinar_id: str, recording_id: str) -> RecordingContent:
        """Makes the content and the suggested clips again (one AI task, billed to your company). Clips you made
        stay."""
        return RecordingContent.model_validate(self._post("content/generate", _ids(webinar_id, recording_id)))

    def create_clip(
        self,
        webinar_id: str,
        recording_id: str,
        *,
        start: float,
        end: float,
        title: str | None = None,
        caption: str | None = None,
        hashtags: Sequence[str] | None = None,
    ) -> Clip:
        """A clip of ``start``-``end`` (seconds of the original, 3 to 180 s), snapped to whole words. It renders in
        the background."""
        body = _clip_body(webinar_id, recording_id, start, end, title, caption, hashtags)
        return Clip.model_validate(self._post("clips/create", body))

    def update_clip(self, webinar_id: str, clip_id: str, **changes: Unpack[ClipChanges]) -> Clip:
        """Changes a clip's text; a new start or end renders it again."""
        body = {**_clip_ids(webinar_id, clip_id), **_wire(changes, _CLIP_FIELDS, "clip")}
        return Clip.model_validate(self._post("clips/update", body))

    def delete_clip(self, webinar_id: str, clip_id: str) -> None:
        """Deletes a clip."""
        self._post("clips/delete", _clip_ids(webinar_id, clip_id))

    def clip_url(self, webinar_id: str, clip_id: str, variant: ClipFile = "VERTICAL") -> str:
        """A one-hour link to a clip's vertical (9:16, captions burned in) or wide video, thumbnail or captions."""
        return self._post("clips/url", {**_clip_ids(webinar_id, clip_id), "variant": variant})["url"]

    # ---- translations -------------------------------------------------------------------------------

    def translations(self, webinar_id: str, recording_id: str) -> TranslationsResponse:
        """A recording's translations, and the languages you can pick."""
        return TranslationsResponse.model_validate(self._post("recordings/translations/get", _ids(webinar_id, recording_id)))

    def request_translations(self, webinar_id: str, recording_id: str, languages: Sequence[str]) -> TranslationsResponse:
        """Translates the recording's captions and transcript into ``languages`` (codes from
        :meth:`translations`, such as ``"es"``). Each language is one AI task, billed to your company; a published
        edit is translated too."""
        body = _languages_body(webinar_id, recording_id, languages)
        return TranslationsResponse.model_validate(self._post("recordings/translations/request", body))

    def remove_translation(self, webinar_id: str, recording_id: str, language: str) -> TranslationsResponse:
        """Removes one language's translation."""
        body = _language_body(webinar_id, recording_id, language)
        return TranslationsResponse.model_validate(self._post("recordings/translations/remove", body))

    def translation_url(self, webinar_id: str, recording_id: str, language: str, file: TranslationFile = "CAPTIONS",
                        version: PublicVersion | None = None) -> str:
        """A one-hour link to one language's captions or transcript; ``version`` defaults to what the public listing
        shows."""
        body = _translation_url_body(webinar_id, recording_id, language, file, version)
        return self._post("recordings/translations/url", body)["url"]

    # ---- registration sync --------------------------------------------------------------------------

    def sync_destinations(self, webinar_id: str) -> List[SyncDestination]:
        """Where the webinar's registrations and attendance are sent."""
        out = self._post("sync/list", {"id": _required(webinar_id, "id")})
        return [SyncDestination.model_validate(x) for x in _items(out, "destinations")]

    def add_webhook(self, webinar_id: str, url: str) -> SyncDestination:
        """Sends registrations and attendance to an https webhook.

        The answer's ``secret`` signs every call and is shown only this once: store it, then check each call with
        :func:`verify_webhook_signature`.
        """
        return SyncDestination.model_validate(self._post("sync/webhook/add", _webhook_body(webinar_id, url)))

    def connect_hubspot(self, webinar_id: str, token: str, *, list_id: str | None = None,
                        marketing_event: bool | None = None) -> SyncDestination:
        """Sends registrations and attendance to HubSpot with a private app's access token (checked first, never
        shown again). ``list_id`` adds each contact to a list; ``marketing_event`` (default on) records registration
        and attendance on a HubSpot marketing event."""
        body = _hubspot_body(webinar_id, token, list_id, marketing_event)
        return SyncDestination.model_validate(self._post("sync/hubspot/connect", body))

    def update_destination(self, webinar_id: str, destination_id: str, *, enabled: bool | None = None,
                           url: str | None = None, list_id: str | None = None,
                           marketing_event: bool | None = None) -> SyncDestination:
        """Turns a destination on or off, or changes its URL, HubSpot list or marketing event. Anything left out
        stays."""
        body = _destination_body(webinar_id, destination_id, enabled, url, list_id, marketing_event)
        return SyncDestination.model_validate(self._post("sync/update", body))

    def remove_destination(self, webinar_id: str, destination_id: str) -> None:
        """Removes a destination and its delivery log."""
        self._post("sync/remove", _sync_ids(webinar_id, destination_id))

    def test_destination(self, webinar_id: str, destination_id: str) -> SyncDelivery:
        """Sends a test registration (``webinar.test``) to a webhook, or checks a HubSpot token."""
        return SyncDelivery.model_validate(self._post("sync/test", _sync_ids(webinar_id, destination_id)))

    def deliveries(self, webinar_id: str, destination_id: str, limit: int | None = None) -> List[SyncDelivery]:
        """A destination's delivery log, newest first (up to ``limit``, at most 200)."""
        out = self._post("sync/deliveries", _deliveries_body(webinar_id, destination_id, limit))
        return [SyncDelivery.model_validate(x) for x in _items(out, "deliveries")]

    # ---- teleprompter -------------------------------------------------------------------------------

    def teleprompter(self, webinar_id: str) -> Teleprompter:
        """The speakers' teleprompter script. It shows only in each speaker's own browser, never to attendees or in
        the recording."""
        return Teleprompter.model_validate(self._post("teleprompter", {"id": _required(webinar_id, "id")}))

    def save_teleprompter(self, webinar_id: str, *, kind: TeleprompterKind, text: str,
                          base_version: int | None = None) -> Teleprompter:
        """Saves the teleprompter ``text`` from the ``base_version`` you read (the script's ``version``).

        Raises:
            ScriptChangedError: someone saved since (409 ``SCRIPT_CHANGED``); read it again and merge your change.
        """
        body = _teleprompter_body(webinar_id, kind, text, base_version)
        try:
            return Teleprompter.model_validate(self._post("teleprompter/save", body))
        except ConflictError as e:
            raise _script_changed(e) from e


class AsyncWebinars(AsyncFeature):
    """Async version of :class:`Webinars`: the same methods, as coroutines."""

    feature = "webinars"

    async def _post(self, route: str, body: dict[str, Any]) -> Any:
        return await self._request("POST", f"{_ROOT}/{route}", json=body) or {}

    async def list(self) -> List[Webinar]:
        """The company's webinars for an admin, otherwise the ones you run (async)."""
        return [Webinar.model_validate(w) for w in _items(await self._post("list", {}), "webinars")]

    async def get(self, webinar_id: str) -> Webinar:
        """One webinar, with its people, recordings and links (async)."""
        return Webinar.model_validate(await self._post("get", {"id": _required(webinar_id, "id")}))

    async def create(self, **fields: Unpack[WebinarInput]) -> Webinar:
        """Makes a webinar (async)."""
        return Webinar.model_validate(await self._post("save", _create_body(fields)))

    async def update(self, webinar_id: str, **changes: Unpack[WebinarChanges]) -> Webinar:
        """Changes a webinar, reading it first so a field you leave out keeps its value (async)."""
        now = await self.get(webinar_id)
        return Webinar.model_validate(await self._post("save", _update_body(webinar_id, now, changes)))

    async def set_links(self, webinar_id: str, **links: Unpack[LinksInput]) -> Webinar:
        """The Form and Public links, the one handed out, and which sites may embed it (async)."""
        return Webinar.model_validate(await self._post("links/save", _links_body(webinar_id, links)))

    async def add_speaker(self, webinar_id: str, *, name: str, email: str, headline: str | None = None) -> PersonLink:
        """Adds a speaker and emails them their join link (async)."""
        body = _person_body(webinar_id, name, email, headline)
        return PersonLink.model_validate(await self._post("speakers/add", body))

    async def add_host(self, webinar_id: str, *, name: str, email: str, headline: str | None = None) -> PersonLink:
        """Adds a host from your company (async)."""
        body = _person_body(webinar_id, name, email, headline)
        return PersonLink.model_validate(await self._post("hosts/add", body))

    async def join_links(self, webinar_id: str, person_id: str | None = None) -> List[PersonLink]:
        """New join links for the hosts and speakers, emailing nobody (async)."""
        out = await self._post("people/copy-links", _join_links_body(webinar_id, person_id))
        return [PersonLink.model_validate(x) for x in _items(out, "links")]

    async def registrants(self, webinar_id: str) -> List[PersonLink]:
        """Everyone registered (async)."""
        out = await self._post("registrants", {"id": _required(webinar_id, "id")})
        return [PersonLink.model_validate(x) for x in _items(out, "registrants")]

    async def remove_person(self, webinar_id: str, person_id: str) -> None:
        """Removes a host, speaker or registrant (async)."""
        await self._post("people/remove", {"id": _required(webinar_id, "id"), "personId": _required(person_id, "person_id")})

    async def engagement(self, webinar_id: str) -> Engagement:
        """Polls and audience questions (async)."""
        return Engagement.model_validate(await self._post("engagement", {"id": _required(webinar_id, "id")}))

    async def recording_url(self, webinar_id: str, recording_id: str, file: RecordingFile = "VIDEO") -> str:
        """A one-hour download link for a recording's video, transcript or captions (async)."""
        return (await self._post("recordings/url", {**_ids(webinar_id, recording_id), "file": file}))["url"]

    async def share_recording(
        self,
        webinar_id: str,
        recording_id: str,
        *,
        access: ShareAccess,
        passcode: str | None = None,
        allow_download: bool | None = None,
        embed: EmbedSites | None = None,
        embed_sites: Sequence[str] | None = None,
    ) -> RecordingShare:
        """Shares a recording publicly (async)."""
        body = _share_body(webinar_id, recording_id, access, passcode, allow_download, embed, embed_sites)
        return RecordingShare.model_validate(await self._post("recordings/share", body))

    async def unshare_recording(self, webinar_id: str, recording_id: str) -> None:
        """Stops sharing a recording (async)."""
        await self._post("recordings/unshare", _ids(webinar_id, recording_id))

    async def recording_viewers(self, webinar_id: str, recording_id: str) -> List[RecordingViewer]:
        """Who filled in a shared recording's form (async)."""
        out = await self._post("recordings/viewers", _ids(webinar_id, recording_id))
        return [RecordingViewer.model_validate(x) for x in _items(out, "viewers")]

    async def recording_words(self, webinar_id: str, recording_id: str) -> RecordingWords:
        """Timed words, video link, suggested cuts and the current edit (async)."""
        return RecordingWords.model_validate(await self._post("recordings/words", _ids(webinar_id, recording_id)))

    async def prepare_for_editing(self, webinar_id: str, recording_id: str) -> WebinarRecording:
        """Transcribes an older recording again to keep its timed words (async)."""
        return WebinarRecording.model_validate(await self._post("recordings/prepare", _ids(webinar_id, recording_id)))

    async def save_edit(
        self,
        webinar_id: str,
        recording_id: str,
        cuts: Sequence[Cut],
        *,
        trim_start: float | None = None,
        trim_end: float | None = None,
        silences: Sequence[Cut] | None = None,
        filler_mode: FillerMode | None = None,
        enhance_audio: bool | None = None,
    ) -> RecordingEdit:
        """Saves an edit: cut ranges, silences and trims, in seconds of the original (async)."""
        body = _edit_body(webinar_id, recording_id, cuts, trim_start, trim_end, silences, filler_mode, enhance_audio)
        return RecordingEdit.model_validate(await self._post("recordings/edit/save", body))

    async def get_edit(self, webinar_id: str, recording_id: str) -> RecordingEdit | None:
        """The current edit, or None (async)."""
        edit = (await self._post("recordings/edit/get", _ids(webinar_id, recording_id))).get("edit")
        return RecordingEdit.model_validate(edit) if edit else None

    async def revert_edit(self, webinar_id: str, recording_id: str) -> None:
        """Back to the original recording (async)."""
        await self._post("recordings/edit/revert", _ids(webinar_id, recording_id))

    async def enhance_audio(self, webinar_id: str, recording_id: str, on: bool) -> WebinarRecording:
        """Turns the enhanced sound on or off (async)."""
        body = _enhance_body(webinar_id, recording_id, on)
        return WebinarRecording.model_validate(await self._post("recordings/enhance", body))

    async def set_public_version(self, webinar_id: str, recording_id: str, version: PublicVersion) -> WebinarRecording:
        """What the public listing plays: EDITED or ORIGINAL (async)."""
        body = {**_ids(webinar_id, recording_id), "version": _required(version, "version")}
        return WebinarRecording.model_validate(await self._post("recordings/public-version", body))

    async def content(self, webinar_id: str, recording_id: str) -> RecordingContent:
        """The content and clips made from a recording (async)."""
        return RecordingContent.model_validate(await self._post("content/get", _ids(webinar_id, recording_id)))

    async def regenerate_content(self, webinar_id: str, recording_id: str) -> RecordingContent:
        """Makes the content and suggested clips again (async)."""
        return RecordingContent.model_validate(await self._post("content/generate", _ids(webinar_id, recording_id)))

    async def create_clip(
        self,
        webinar_id: str,
        recording_id: str,
        *,
        start: float,
        end: float,
        title: str | None = None,
        caption: str | None = None,
        hashtags: Sequence[str] | None = None,
    ) -> Clip:
        """A clip of start-end, snapped to whole words (async)."""
        body = _clip_body(webinar_id, recording_id, start, end, title, caption, hashtags)
        return Clip.model_validate(await self._post("clips/create", body))

    async def update_clip(self, webinar_id: str, clip_id: str, **changes: Unpack[ClipChanges]) -> Clip:
        """Changes a clip (async)."""
        body = {**_clip_ids(webinar_id, clip_id), **_wire(changes, _CLIP_FIELDS, "clip")}
        return Clip.model_validate(await self._post("clips/update", body))

    async def delete_clip(self, webinar_id: str, clip_id: str) -> None:
        """Deletes a clip (async)."""
        await self._post("clips/delete", _clip_ids(webinar_id, clip_id))

    async def clip_url(self, webinar_id: str, clip_id: str, variant: ClipFile = "VERTICAL") -> str:
        """A one-hour link to a clip's file (async)."""
        return (await self._post("clips/url", {**_clip_ids(webinar_id, clip_id), "variant": variant}))["url"]

    async def translations(self, webinar_id: str, recording_id: str) -> TranslationsResponse:
        """A recording's translations and the languages you can pick (async)."""
        out = await self._post("recordings/translations/get", _ids(webinar_id, recording_id))
        return TranslationsResponse.model_validate(out)

    async def request_translations(self, webinar_id: str, recording_id: str,
                                   languages: Sequence[str]) -> TranslationsResponse:
        """Translates captions and transcript into languages, one AI task each (async)."""
        body = _languages_body(webinar_id, recording_id, languages)
        return TranslationsResponse.model_validate(await self._post("recordings/translations/request", body))

    async def remove_translation(self, webinar_id: str, recording_id: str, language: str) -> TranslationsResponse:
        """Removes one language's translation (async)."""
        body = _language_body(webinar_id, recording_id, language)
        return TranslationsResponse.model_validate(await self._post("recordings/translations/remove", body))

    async def translation_url(self, webinar_id: str, recording_id: str, language: str,
                              file: TranslationFile = "CAPTIONS", version: PublicVersion | None = None) -> str:
        """A one-hour link to one language's captions or transcript (async)."""
        body = _translation_url_body(webinar_id, recording_id, language, file, version)
        return (await self._post("recordings/translations/url", body))["url"]

    async def sync_destinations(self, webinar_id: str) -> List[SyncDestination]:
        """Where the webinar's registrations and attendance are sent (async)."""
        out = await self._post("sync/list", {"id": _required(webinar_id, "id")})
        return [SyncDestination.model_validate(x) for x in _items(out, "destinations")]

    async def add_webhook(self, webinar_id: str, url: str) -> SyncDestination:
        """Sends registrations and attendance to an https webhook; the answer's ``secret`` is shown only once (async)."""
        return SyncDestination.model_validate(await self._post("sync/webhook/add", _webhook_body(webinar_id, url)))

    async def connect_hubspot(self, webinar_id: str, token: str, *, list_id: str | None = None,
                              marketing_event: bool | None = None) -> SyncDestination:
        """Sends registrations and attendance to HubSpot with a private app's token (async)."""
        body = _hubspot_body(webinar_id, token, list_id, marketing_event)
        return SyncDestination.model_validate(await self._post("sync/hubspot/connect", body))

    async def update_destination(self, webinar_id: str, destination_id: str, *, enabled: bool | None = None,
                                 url: str | None = None, list_id: str | None = None,
                                 marketing_event: bool | None = None) -> SyncDestination:
        """Turns a destination on or off, or changes it (async)."""
        body = _destination_body(webinar_id, destination_id, enabled, url, list_id, marketing_event)
        return SyncDestination.model_validate(await self._post("sync/update", body))

    async def remove_destination(self, webinar_id: str, destination_id: str) -> None:
        """Removes a destination and its delivery log (async)."""
        await self._post("sync/remove", _sync_ids(webinar_id, destination_id))

    async def test_destination(self, webinar_id: str, destination_id: str) -> SyncDelivery:
        """Sends a test registration, or checks a HubSpot token (async)."""
        return SyncDelivery.model_validate(await self._post("sync/test", _sync_ids(webinar_id, destination_id)))

    async def deliveries(self, webinar_id: str, destination_id: str, limit: int | None = None) -> List[SyncDelivery]:
        """A destination's delivery log, newest first (async)."""
        out = await self._post("sync/deliveries", _deliveries_body(webinar_id, destination_id, limit))
        return [SyncDelivery.model_validate(x) for x in _items(out, "deliveries")]

    async def teleprompter(self, webinar_id: str) -> Teleprompter:
        """The speakers' teleprompter script (async)."""
        return Teleprompter.model_validate(await self._post("teleprompter", {"id": _required(webinar_id, "id")}))

    async def save_teleprompter(self, webinar_id: str, *, kind: TeleprompterKind, text: str,
                                base_version: int | None = None) -> Teleprompter:
        """Saves the teleprompter from ``base_version``; raises :class:`ScriptChangedError` when someone saved since
        (async)."""
        body = _teleprompter_body(webinar_id, kind, text, base_version)
        try:
            return Teleprompter.model_validate(await self._post("teleprompter/save", body))
        except ConflictError as e:
            raise _script_changed(e) from e

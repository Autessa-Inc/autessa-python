# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""What the webinar calls take and give back."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from typing_extensions import Required, TypedDict

WebinarStatus = Literal["SCHEDULED", "LIVE", "ENDED"]
PersonRole = Literal["HOST", "SPEAKER", "ATTENDEE"]
Quality = Literal["AUTO", "HD", "FULL_HD"]
Theme = Literal["LIGHT", "DARK"]
#: The link handed out: the registration form, or the Public link (watch with a name).
WebinarLink = Literal["FORM", "PUBLIC"]
#: Which sites may embed: any, none, or the ones in ``embed_sites``.
EmbedSites = Literal["ANY", "NONE", "SITES"]
ShareAccess = Literal["OPEN", "PASSCODE", "FORM"]
RecordingFile = Literal["VIDEO", "TRANSCRIPT", "CAPTIONS"]
ClipFile = Literal["VERTICAL", "WIDE", "THUMBNAIL", "CAPTIONS"]
PublicVersion = Literal["EDITED", "ORIGINAL"]
#: A cut range ``(start, end)`` in seconds of the original recording.
Cut = tuple[float, float]
#: How filler words were taken out: cut, or muted with the picture and timing kept.
FillerMode = Literal["CUT", "SILENCE"]
TranslationFile = Literal["CAPTIONS", "TRANSCRIPT"]
#: SCRIPT (shared with the speakers) or NOTES (your own).
TeleprompterKind = Literal["SCRIPT", "NOTES"]


class _Model(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, alias_generator=to_camel)


# ---- what you send --------------------------------------------------------------------------------


class QuestionInput(TypedDict, total=False):
    """A question on the registration form. Keep ``id`` to keep an existing question's answers."""

    id: str
    label: Required[str]
    required: bool


class _WebinarFields(TypedDict, total=False):
    duration_minutes: int
    description: str | None
    host_name: str | None
    #: ``#rrggbb``.
    brand_color: str | None
    questions: list[QuestionInput]
    quality: Quality
    #: Show whoever is talking large (or the speaker the host picks).
    speaker_view: bool
    #: Words the transcript should spell right (names of the company, speakers and registrants are added for you).
    vocabulary: list[str]
    #: An https address. An empty string removes it.
    logo_url: str
    theme: Theme
    #: The Register button's text (40 characters at most). An empty string goes back to "Register".
    register_label: str
    #: Hide "Autessa" on the public pages and in emails.
    white_label: bool
    #: Email registrants 24 hours before the start. Left out: on for a new webinar, unchanged on a change.
    reminder_day_on: bool
    #: Email registrants 1 hour before the start. Left out: on for a new webinar, unchanged on a change.
    reminder_hour_on: bool
    #: How many attendees may be on stage at once, 0 to 10 (0: nobody can raise a hand).
    max_stage_guests: int


class WebinarInput(_WebinarFields, total=False):
    """What a webinar is made with: ``title``, ``starts_at`` and ``time_zone`` are required."""

    title: Required[str]
    #: ISO-8601 instant, for example ``2027-02-03T17:00:00Z``.
    starts_at: Required[str]
    #: IANA time zone the page shows times in, for example ``America/Los_Angeles``.
    time_zone: Required[str]


class WebinarChanges(_WebinarFields, total=False):
    """What a webinar is changed with. On :meth:`Webinars.update`, a field left out keeps its value."""

    title: str
    starts_at: str
    time_zone: str


class LinksInput(TypedDict, total=False):
    """The Form and Public links, the one handed out, and which sites may embed the webinar."""

    form_link_on: bool
    public_link_on: bool
    primary_link: WebinarLink
    embed: EmbedSites
    #: https origins such as ``https://example.com``. Needed when ``embed`` is ``SITES``.
    embed_sites: list[str]


class ClipChanges(TypedDict, total=False):
    """What a clip is changed with. A new ``start`` or ``end`` renders the clip again."""

    title: str
    hook: str
    caption: str
    hashtags: list[str]
    start: float
    end: float


# ---- what you get back ----------------------------------------------------------------------------


class WebinarQuestion(_Model):
    """A question on the registration form."""

    id: str | None = None
    label: str
    required: bool | None = None


class WebinarPerson(_Model):
    """A host, speaker or registrant. ``email`` is None for a viewer who joined the Public link with just a name."""

    id: str
    role: str
    name: str
    email: str | None = None
    headline: str | None = None
    answers: dict[str, str] | None = None
    registered_at: str | None = None
    marketing_opt_in: bool | None = None
    email_sent: bool | None = None
    first_joined_at: str | None = None
    watched_seconds: int | None = None
    removed: bool | None = None


class RecordingShare(_Model):
    """How a recording is shared publicly."""

    public_id: str
    #: COPYING, READY or FAILED.
    status: str
    #: OPEN, PASSCODE or FORM.
    access: str
    has_passcode: bool | None = None
    allow_download: bool | None = None
    embed: str | None = None
    embed_sites: list[str] | None = None
    view_count: int | None = None
    viewer_count: int | None = None
    page_url: str | None = None
    embed_url: str | None = None
    shared_at: str | None = None


class WebinarRecording(_Model):
    """A recording of a webinar."""

    id: str
    #: PENDING, READY or FAILED.
    status: str
    duration_seconds: float | None = None
    size_bytes: int | None = None
    #: PENDING, READY, NO_SPEECH or FAILED.
    transcript_status: str | None = None
    share: RecordingShare | None = None
    #: It has timed words, so it can be edited and clipped. Older recordings need ``prepare_for_editing`` first.
    editable: bool | None = None
    #: NONE, PENDING, READY or FAILED.
    edit_status: str | None = None
    edited: bool | None = None
    edited_duration_seconds: float | None = None
    #: What the public listing plays: EDITED or ORIGINAL.
    public_version: str | None = None
    #: Your choice to enhance the sound (noise reduced, loudness levelled to -16 LUFS).
    enhance_audio: bool | None = None
    #: The newest finished edit (or enhanced original) has the enhanced sound.
    enhanced: bool | None = None
    #: That edit only enhances the sound: it cuts and silences nothing (an "enhanced original").
    sound_only: bool | None = None


class Webinar(_Model):
    """A webinar as its host sees it."""

    id: str
    slug: str | None = None
    title: str
    description: str | None = None
    host_name: str | None = None
    brand_color: str | None = None
    #: SCHEDULED, LIVE or ENDED.
    status: str | None = None
    starts_at: str | None = None
    time_zone: str | None = None
    duration_minutes: int | None = None
    #: The registration form's questions.
    questions: list[WebinarQuestion] | None = None
    quality: str | None = None
    layout: str | None = None
    #: Words the transcript should spell right.
    vocabulary: list[str] | None = None
    form_link_on: bool | None = None
    public_link_on: bool | None = None
    #: The link handed out: FORM or PUBLIC.
    primary_link: str | None = None
    form_url: str | None = None
    public_url: str | None = None
    primary_url: str | None = None
    embed_id: str | None = None
    embed_url: str | None = None
    #: Paste this into a page: the webinar in an iframe that sizes itself.
    embed_snippet: str | None = None
    embed: str | None = None
    embed_sites: list[str] | None = None
    logo_url: str | None = None
    theme: str | None = None
    register_label: str | None = None
    white_label: bool | None = None
    registrant_count: int | None = None
    people: list[WebinarPerson] | None = None
    recordings: list[WebinarRecording] | None = None
    #: Public ids of the shared recordings: the replay on the webinar's page once it ended.
    replays: list[str] | None = None
    #: Reminder emails to registrants 24 hours, and 1 hour, before the start.
    reminder_day_on: bool | None = None
    reminder_hour_on: bool | None = None
    #: How many attendees may be on stage at once; 0 when attendees can't raise their hand.
    max_stage_guests: int | None = None


class PersonLink(_Model):
    """A person with the link they join by. ``email_sent`` says whether Autessa emailed it."""

    join_url: str
    email_sent: bool = False
    person: WebinarPerson | None = None


class Poll(_Model):
    """A poll, with its results."""

    id: str
    question: str
    options: list[str] = Field(default_factory=list)
    #: DRAFT, OPEN or CLOSED.
    status: str
    #: LIVE or CLOSED.
    results_visibility: str | None = None
    #: Votes for each option.
    counts: list[int] | None = None
    total_votes: int | None = None
    created_at: str | None = None
    opened_at: str | None = None
    closed_at: str | None = None


class AudienceQuestion(_Model):
    """A question from the audience."""

    id: str
    text: str
    #: Who asked it.
    name: str | None = None
    #: OPEN, ANSWERING, ANSWERED or DISMISSED.
    status: str
    votes: int = 0
    created_at: str | None = None
    answered_at: str | None = None


class Pin(_Model):
    """What the host pinned for everyone."""

    text: str
    name: str | None = None
    url: str | None = None
    pinned_at: str | None = None


class StageRequest(_Model):
    """A raised hand, or a guest on stage."""

    id: str
    #: The attendee (their webinar person id).
    person_id: str | None = None
    name: str | None = None
    #: What they want to say; shown to the host, speakers and themselves only.
    note: str | None = None
    #: REQUESTED, INVITED, ON_STAGE, REMOVED, LEFT, LOWERED, DECLINED, DISMISSED or EXPIRED.
    status: str
    created_at: str | None = None
    invited_at: str | None = None
    #: INVITED: when the invite lapses.
    invite_expires_at: str | None = None
    joined_at: str | None = None
    ended_at: str | None = None


class Stage(_Model):
    """Attendees brought on stage. Raising a hand and inviting happen in the live room, not through the API."""

    #: 0: attendees can't raise their hand in this webinar.
    max_guests: int = 0
    #: How many more can be invited now (hosts and speakers).
    seats_left: int | None = None
    #: Raised hands, REQUESTED and INVITED, oldest first.
    queue: list[StageRequest] = Field(default_factory=list)
    #: Who is on stage now.
    guests: list[StageRequest] = Field(default_factory=list)
    mine: StageRequest | None = None


class Engagement(_Model):
    """Polls with their results and the audience's questions, during and after the webinar."""

    version: int = 0
    polls: list[Poll] = Field(default_factory=list)
    questions: list[AudienceQuestion] = Field(default_factory=list)
    pin: Pin | None = None
    #: Raised hands and guests on stage.
    stage: Stage | None = None


class RecordingViewer(_Model):
    """Someone who filled in a shared recording's form. Other fields the form had are kept as extras."""

    name: str | None = None
    email: str | None = None
    answers: dict[str, str] | None = None


class TimedWord(_Model):
    """A spoken word: text ``t``, start ``s`` and end ``e`` in seconds of the original, and who said it (``p``)."""

    t: str
    s: float
    e: float
    p: str | None = None


class SuggestedCut(_Model):
    """A suggested cut, in seconds of the original recording."""

    #: Index of the word in ``words``.
    word: int | None = None
    count: int | None = None
    start: float
    end: float


class Suggestions(_Model):
    """Suggested cuts: filler words, long pauses, and silence to trim at the start and end."""

    fillers: list[SuggestedCut] = Field(default_factory=list)
    pauses: list[SuggestedCut] = Field(default_factory=list)
    trim_start: float | None = None
    trim_end: float | None = None


class RecordingEdit(_Model):
    """An edit of a recording: the ranges cut and the trims."""

    id: str
    version: int
    #: PENDING, READY, FAILED or CANCELLED.
    status: str
    cuts: list[Cut] = Field(default_factory=list)
    #: Ranges muted instead of cut, seconds of the original.
    silences: list[Cut] = Field(default_factory=list)
    #: CUT or SILENCE: how filler words were taken out.
    filler_mode: str | None = None
    #: It is (or is being) rendered with the enhanced sound.
    enhance_audio: bool | None = None
    trim_start: float | None = None
    trim_end: float | None = None
    duration_seconds: float | None = None
    created_at: str | None = None
    ready_at: str | None = None


class RecordingWords(_Model):
    """Everything an editor needs: the words, a link to the video, suggested cuts and the current edit."""

    words: list[TimedWord] = Field(default_factory=list)
    #: A one-hour link to the original video.
    video_url: str | None = None
    duration_seconds: float | None = None
    suggestions: Suggestions = Field(default_factory=Suggestions)
    edit: RecordingEdit | None = None
    #: The edit shown is the one the public listing plays.
    edit_current: bool | None = None
    #: Your choice to enhance the recording's sound.
    enhance_audio: bool | None = None


class Clip(_Model):
    """A short clip of a recording. ``start`` and ``end`` are seconds of the original."""

    id: str
    recording_id: str | None = None
    start: float
    end: float
    duration_seconds: float | None = None
    title: str | None = None
    hook: str | None = None
    description: str | None = None
    caption: str | None = None
    hashtags: list[str] | None = None
    speaker_name: str | None = None
    #: PENDING, READY or FAILED.
    status: str
    #: GENERATED or MANUAL.
    source: str | None = None
    #: False when the vertical clip was made without burned-in captions.
    captions_burned: bool | None = None
    thumbnail_url: str | None = None
    vertical_url: str | None = None
    #: 0-100, how likely the clip is to perform; None for clips you made.
    score: int | None = None
    #: One line on why, such as "strong hook"; None with no score.
    score_reason: str | None = None


class Chapter(_Model):
    title: str
    start: float


class Quote(_Model):
    text: str
    start: float


class SpeakerContent(_Model):
    """What Autessa made for one speaker."""

    name: str
    summary: str | None = None
    takeaways: list[str] = Field(default_factory=list)
    quotes: list[Quote] = Field(default_factory=list)
    #: A ready-to-post LinkedIn post.
    linkedin: str | None = None
    #: An X (Twitter) thread, one post per entry.
    x_thread: list[str] = Field(default_factory=list)


class RecordingContent(_Model):
    """What Autessa made from a recording: summary, chapters, takeaways, content per speaker, and short clips."""

    #: NONE, PENDING, READY or FAILED.
    status: str
    error: str | None = None
    summary: str | None = None
    takeaways: list[str] | None = None
    chapters: list[Chapter] | None = None
    speakers: list[SpeakerContent] | None = None
    #: The transcript was too long to read whole; the end was left out.
    truncated: bool | None = None
    clips: list[Clip] = Field(default_factory=list)
    video_url: str | None = None
    editable: bool | None = None


class TranslationLanguage(_Model):
    """A language a recording can be translated into: a code such as ``es`` and its name."""

    code: str
    name: str


class Translation(_Model):
    """One language's translation of a recording."""

    language: str
    name: str | None = None
    #: ORIGINAL (the recording) or EDITED (the published edit).
    version: str
    #: PENDING, READY or FAILED.
    status: str
    error: str | None = None
    captions: bool | None = None
    transcript: bool | None = None
    #: EDITED: it is of the edit published now (otherwise the newer one is being translated).
    current: bool | None = None
    updated_at: str | None = None


class TranslationsResponse(_Model):
    """A recording's translations and the languages you can pick."""

    languages: list[TranslationLanguage] = Field(default_factory=list)
    translations: list[Translation] = Field(default_factory=list)
    #: The recording has captions / a transcript to translate.
    has_captions: bool | None = None
    has_transcript: bool | None = None
    #: The version the public listing shows: ORIGINAL or EDITED.
    shown_version: str | None = None


class SyncDestination(_Model):
    """Where a webinar's registrations and attendance are sent."""

    id: str
    #: WEBHOOK or HUBSPOT.
    kind: str
    enabled: bool = True
    #: Webhook: the URL's host only.
    url_host: str | None = None
    #: HubSpot: the last 4 characters of the token.
    token_hint: str | None = None
    list_id: str | None = None
    marketing_event: bool | None = None
    #: Only in :meth:`Webinars.add_webhook`'s answer: the signing secret. It is never shown again, so store it then.
    secret: str | None = None
    created_at: str | None = None
    #: Deliveries by status.
    delivered: int | None = None
    pending: int | None = None
    failed: int | None = None


class SyncDelivery(_Model):
    """One call to a destination, from its delivery log."""

    id: str
    destination_id: str | None = None
    #: REGISTERED, ATTENDED or TEST.
    event: str
    #: PENDING, DELIVERED, FAILED or SKIPPED (the registrant was removed before it was sent).
    status: str
    attempts: int = 0
    http_status: int | None = None
    error: str | None = None
    #: The registrant's name (None for a test).
    person_name: str | None = None
    created_at: str | None = None
    delivered_at: str | None = None
    next_attempt_at: str | None = None
    #: Webhook: the last body sent (JSON).
    body: str | None = None


class WebhookWebinar(_Model):
    id: str
    title: str
    starts_at: str | None = None
    time_zone: str | None = None


class WebhookAnswer(_Model):
    question: str
    answer: str | None = None


class WebhookRegistrant(_Model):
    id: str
    name: str | None = None
    email: str | None = None
    #: The registration form's answers, in the form's order.
    answers: list[WebhookAnswer] = Field(default_factory=list)
    marketing_opt_in: bool = False
    registered_at: str | None = None


class WebhookAttendance(_Model):
    joined: bool = False
    joined_at: str | None = None
    minutes_watched: int = 0


class WebinarWebhookPayload(_Model):
    """The JSON body of a registration-sync webhook.

    Headers: ``X-Autessa-Event`` (the same as ``event``), ``X-Autessa-Delivery`` (the same on every retry, so use it
    to ignore repeats), ``X-Autessa-Timestamp`` (epoch seconds) and ``X-Autessa-Signature`` (``sha256=<hex>``; check
    it with :func:`verify_webhook_signature` before you parse the body).
    """

    #: webinar.registration, webinar.attendance or webinar.test.
    event: str
    delivery_id: str
    webinar: WebhookWebinar
    registrant: WebhookRegistrant
    #: webinar.attendance only.
    attendance: WebhookAttendance | None = None


class TeleprompterScript(_Model):
    """The teleprompter's shared script, or your own notes."""

    #: SCRIPT or NOTES.
    kind: str
    text: str = ""
    #: 0 while nothing was saved yet. Send it back as ``base_version`` when you save.
    version: int = 0
    updated_at: str | None = None
    #: Who saved it last (the shared script).
    updated_by: str | None = None


class Teleprompter(_Model):
    """The speakers' teleprompter: the shared script, and your own notes (None for an API key's caller)."""

    script: TeleprompterScript
    notes: TeleprompterScript | None = None


__all__ = [
    "AudienceQuestion",
    "Chapter",
    "Clip",
    "ClipChanges",
    "ClipFile",
    "Cut",
    "EmbedSites",
    "Engagement",
    "FillerMode",
    "LinksInput",
    "PersonLink",
    "PersonRole",
    "Pin",
    "Poll",
    "PublicVersion",
    "Quality",
    "QuestionInput",
    "Quote",
    "RecordingContent",
    "RecordingEdit",
    "RecordingFile",
    "RecordingShare",
    "RecordingViewer",
    "RecordingWords",
    "ShareAccess",
    "SpeakerContent",
    "Stage",
    "StageRequest",
    "SuggestedCut",
    "Suggestions",
    "SyncDelivery",
    "SyncDestination",
    "Teleprompter",
    "TeleprompterKind",
    "TeleprompterScript",
    "Theme",
    "TimedWord",
    "Translation",
    "TranslationFile",
    "TranslationLanguage",
    "TranslationsResponse",
    "WebhookAnswer",
    "WebhookAttendance",
    "WebhookRegistrant",
    "WebhookWebinar",
    "Webinar",
    "WebinarChanges",
    "WebinarInput",
    "WebinarLink",
    "WebinarPerson",
    "WebinarQuestion",
    "WebinarRecording",
    "WebinarStatus",
    "WebinarWebhookPayload",
]

# autessa-webinars

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Run Autessa Webinars from your own code:
- create webinars and add speakers;
- read who registered and what they answered;
- read poll results and the audience's questions;
- share and edit recordings, enhance their sound, translate their captions, and get the clips and content made from them;
- send registrations and attendance to your webhook or HubSpot;
- write the speakers' teleprompter script;
- put the live webinar on your own site.

Autessa runs the live video, chat, recording and transcript.

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-webinars
   ```

2. **Set your key.** A developer key from [Get a free API key](https://builder.autessa.com/get-api-key), or an API key from Settings → API keys with Webinars turned on ("all resources" doesn't include it). The key acts as you, so you need the Webinars permission in your company, and your company needs the Webinars plan turned on. Free keys made before Webinars was added don't reach it, so create a new one.

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Make a webinar and add a speaker:**

   ```python
   from autessa.webinars import Webinars

   webinars = Webinars()
   w = webinars.create(
       title="Launch day",
       starts_at="2027-02-03T17:00:00Z",
       time_zone="America/New_York",
       vocabulary=["SecurePass"],  # words the transcript should spell right
   )
   speaker = webinars.add_speaker(w.id, name="Ana Diaz", email="ana@example.com")
   print(w.title, w.status)
   print("Speaker emailed:", speaker.email_sent)
   ```

   Output:

   ```
   Launch day SCHEDULED
   Speaker emailed: True
   ```

   `w.primary_url` is the link to hand out.

## What you can do

| Task | Method |
|---|---|
| List webinars (all of the company's for an admin, else the ones you run) | `list()` |
| Read one, with its people, recordings and links | `get(webinar_id)` |
| Create or change one (`update` keeps what you don't send) | `create(title=, starts_at=, time_zone=, ...)`, `update(webinar_id, **changes)` |
| Branding: logo, light or dark page, Register button text, hide Autessa | `update(webinar_id, logo_url=, theme=, register_label=, white_label=)` |
| Form link and Public link on or off, the one handed out, which sites may embed it | `set_links(webinar_id, form_link_on=, public_link_on=, primary_link=, embed=, embed_sites=)` |
| Add a speaker or a host (emails them their own join link) | `add_speaker(webinar_id, name=, email=)`, `add_host(webinar_id, name=, email=)` |
| Join links for hosts and speakers without emailing them | `join_links(webinar_id, person_id=None)` |
| Everyone registered, with their answers | `registrants(webinar_id)` |
| Remove someone | `remove_person(webinar_id, person_id)` |
| Poll results and audience questions | `engagement(webinar_id)` |
| Download a recording's video, transcript or captions | `recording_url(webinar_id, recording_id, "VIDEO" \| "TRANSCRIPT" \| "CAPTIONS")` |
| Share a recording publicly (open, passcode or form), stop sharing, see who filled in the form | `share_recording`, `unshare_recording`, `recording_viewers` |
| Edit a recording: timed words with speaker names, suggested cuts (filler words, long pauses, silence), save cuts, revert, which version the public listing plays | `recording_words`, `save_edit`, `get_edit`, `revert_edit`, `set_public_version`, `prepare_for_editing` |
| Short clips (30–60 s, vertical with burned-in captions, and wide), each generated clip scored 0–100, summary, chapters, takeaways, and per speaker: takeaways, quotes, a LinkedIn post and an X thread | `content`, `regenerate_content`, `create_clip`, `update_clip`, `delete_clip`, `clip_url` |
| Enhance a recording's sound (noise reduced, loudness levelled to -16 LUFS) | `enhance_audio(webinar_id, recording_id, on)` |
| Mute filler words instead of cutting them | `save_edit(webinar_id, recording_id, cuts, silences=, filler_mode="SILENCE")` |
| Translate captions and transcript (15 languages), remove one, download one | `translations`, `request_translations`, `remove_translation`, `translation_url` |
| Reminder emails 24 hours and 1 hour before the start | `update(webinar_id, reminder_day_on=, reminder_hour_on=)` |
| Send registrations and attendance to a signed webhook or HubSpot | `sync_destinations`, `add_webhook`, `connect_hubspot`, `update_destination`, `remove_destination`, `test_destination`, `deliveries`, `verify_webhook_signature` |
| The speakers' teleprompter script | `teleprompter(webinar_id)`, `save_teleprompter(webinar_id, kind=, text=, base_version=)` |
| How many attendees may come on stage, and who raised a hand | `update(webinar_id, max_stage_guests=)`, `engagement(webinar_id).stage` |

`AsyncWebinars` has the same methods, as coroutines. Every answer is a typed model (`Webinar`, `PersonLink`, `Engagement`, `RecordingWords`, `RecordingContent`, `Clip` and so on) with snake_case fields; fields the API adds later are kept as extras.

### Two links

Every webinar has two links, and you can turn each one on or off:
- the **Form link**: registration with your questions;
- the **Public link**: watch with just a name.

`primary_link` picks the one shown first and handed out. With the Public link off, only people who registered get in.

```python
webinars.set_links(w.id, form_link_on=True, public_link_on=False, primary_link="FORM")
```

### Cut the filler words, then post the clips

```python
rec = webinars.get(w.id).recordings[0]
suggestions = webinars.recording_words(w.id, rec.id).suggestions
webinars.save_edit(w.id, rec.id, [(c.start, c.end) for c in suggestions.fillers + suggestions.pauses])

content = webinars.content(w.id, rec.id)
for clip in content.clips:
    if clip.status == "READY":
        print(clip.title, clip.caption, webinars.clip_url(w.id, clip.id, "VERTICAL"))
```

Clips and content are made when you ask: call `regenerate_content` (or press **Make clips and content** in Autessa) once a recording has its transcript. It is one AI task, billed to your company. Times are always seconds of the original recording.

Each generated clip has a `score` (0–100, how likely it is to perform) and a one-line `score_reason`; clips you make yourself have none.

```python
best = max((c for c in content.clips if c.score is not None), key=lambda c: c.score, default=None)
```

### Mute fillers and enhance the sound

A silence mutes a range but keeps the picture and the timing; its words leave the captions and transcript. `filler_mode` records how fillers were handled, so the editor in Autessa opens the same way.

```python
webinars.save_edit(
    w.id, rec.id,
    [(c.start, c.end) for c in suggestions.pauses],
    silences=[(c.start, c.end) for c in suggestions.fillers],
    filler_mode="SILENCE",
)
webinars.enhance_audio(w.id, rec.id, True)  # noise reduced, loudness levelled to -16 LUFS
```

The enhanced sound applies to the edited video, or to an "enhanced original" when there is no edit, and the public listing plays it. Clips follow. The original recording is never changed. The recording shows your choice in `enhance_audio` and the finished render in `enhanced`.

### Translate captions and transcripts

```python
langs = webinars.translations(w.id, rec.id).languages   # [TranslationLanguage(code="es", name="Spanish"), ...]
webinars.request_translations(w.id, rec.id, ["es", "fr"])
# later, once its status is READY:
vtt_url = webinars.translation_url(w.id, rec.id, "es", "CAPTIONS")
```

Each language is one AI task, billed to your company. A published edit is translated too, and the public listing offers the translated captions and transcript.

### Reminder emails

Registrants get an email 24 hours and 1 hour before the start. Both are on for a new webinar; turn either off:

```python
webinars.update(w.id, reminder_day_on=True, reminder_hour_on=False)
```

## Send registrations to your systems

Each registration (`webinar.registration`) and, after the webinar, each attendance (`webinar.attendance`) is sent to every destination that is on. Failed calls are retried with backoff, up to 8 attempts; `deliveries` shows the log.

### A signed webhook

```python
hook = webinars.add_webhook(w.id, "https://hooks.example.com/autessa")
save_secret(hook.secret)                   # shown only in this answer: store it now
webinars.test_destination(w.id, hook.id)   # sends a webinar.test call
```

Every call is a JSON POST with these headers:
- `X-Autessa-Event`: `webinar.registration`, `webinar.attendance` or `webinar.test`;
- `X-Autessa-Delivery`: the same on every retry, so use it to ignore repeats;
- `X-Autessa-Timestamp`: epoch seconds;
- `X-Autessa-Signature`: `sha256=<hex>`, the HMAC-SHA256 of `<timestamp>.<body>` under the secret.

Check it on your server with the raw body, before parsing it (Flask here):

```python
from autessa.webinars import WebinarWebhookPayload, verify_webhook_signature

@app.post("/autessa")
def autessa_webhook():
    body = request.get_data()
    if not verify_webhook_signature(
        os.environ["WEBINAR_HOOK_SECRET"],
        request.headers.get("X-Autessa-Timestamp"),
        body,
        request.headers.get("X-Autessa-Signature"),
    ):  # also refuses a timestamp older than 5 minutes (tolerance_sec to change it)
        return "", 401
    event = WebinarWebhookPayload.model_validate_json(body)
    print(event.event, event.registrant.email)
    return "", 200
```

The body:

```json
{
  "event": "webinar.attendance",
  "deliveryId": "6f1c…",
  "webinar": { "id": "…", "title": "Launch day", "startsAt": "2027-02-03T17:00:00Z", "timeZone": "America/New_York" },
  "registrant": {
    "id": "…", "name": "Ana Diaz", "email": "ana@example.com",
    "answers": [{ "question": "Company", "answer": "Example Inc" }],
    "marketingOptIn": true, "registeredAt": "2027-01-20T15:04:05Z"
  },
  "attendance": { "joined": true, "joinedAt": "2027-02-03T17:01:10Z", "minutesWatched": 42 }
}
```

`attendance` is only on `webinar.attendance`. A `webinar.test` call carries a sample registrant. A registrant removed before their call goes out is not sent (the delivery is `SKIPPED`).

### HubSpot

Use a HubSpot private app's access token. Autessa upserts the contact, can add it to a list, and records registration and attendance on a marketing event for the webinar (on unless you turn it off).

```python
webinars.connect_hubspot(w.id, os.environ["HUBSPOT_TOKEN"], list_id="123", marketing_event=True)
```

Turn a destination off or change it with `update_destination(webinar_id, destination_id, enabled=False)`, and remove it with `remove_destination`.

## Teleprompter

A shared script for the speakers. It shows only in each speaker's own browser, never to attendees or in the recording. Saves start from the version you read, so nobody overwrites someone else's change:

```python
from autessa.webinars import ScriptChangedError

script = webinars.teleprompter(w.id).script
try:
    webinars.save_teleprompter(w.id, kind="SCRIPT", text=script.text + "\nThanks for joining!",
                               base_version=script.version)
except ScriptChangedError:
    ...  # someone saved since: read it again and merge
```

## Guests on stage

Attendees can raise a hand and a host can bring them on stage, in the live room. Set how many may be on stage at once (0 to 10; 0 turns raising hands off) and read the queue from `engagement`:

```python
webinars.update(w.id, max_stage_guests=2)
stage = webinars.engagement(w.id).stage
print(stage.queue, stage.guests)
```

Raising, inviting and removing happen in the live room, not through the API.

## Put the webinar on your site

The embed covers registration, the waiting room, the live room with chat, and the replay. Your own domain is simply the page you put it on: your site, or an Autessa custom app with its custom domain. First allow your site:

```python
webinars.set_links(w.id, embed="SITES", embed_sites=["https://www.example.com"])
```

Then render the HTML into your page (a template, a CMS or a site builder):

```python
from autessa.webinars import embed_snippet

html = embed_snippet(webinars.get(w.id).embed_url, view="register")
```

The webinar's own `embed_snippet` field holds the same HTML with the host's choice of first screen.
- `view` picks the first screen: `register`, `watch` or `replay`. Leave it out for the host's choice.
- `height` is the height in pixels before the page reports its own (default 720), and `title` the iframe's title for screen readers (default "Webinar").
- Only a webinar's https embed link (`https://.../embed/webinar/<id>`) is accepted; anything else raises `ValueError`. The title is escaped.
- The frame follows the height the webinar reports. The script accepts that message only from Autessa's origin and from its own frame.

## Errors

Calls raise `AutessaError` subclasses from `autessa.core`.
- `PermissionDeniedError` (403): the key doesn't act as a person with the Webinars permission (code `WEBINARS_KEY_REQUIRED` or `WEBINARS_PERMISSION_REQUIRED`).
- `NotFoundError`: the webinar isn't one you can open.
- `ValidationError`: a field is invalid; the message says which.
- `ScriptChangedError` (a `ConflictError`, 409 `SCRIPT_CHANGED`): someone saved the teleprompter since the version you started from.

A missing id, an empty `embed_sites` with `embed="SITES"`, a cut or silence whose end isn't after its start, an empty `languages`, or a `deliveries` limit outside 1 to 200 raises `ValueError` before anything is sent.

## License

Apache License 2.0.

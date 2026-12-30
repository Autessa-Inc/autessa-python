# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.5.0 (unreleased)

Initial release.

- `Webinars` and `AsyncWebinars`: make and change webinars, add speakers and hosts, read registrants, polls and questions, share and edit recordings, and get the clips and content made from them.
- `embed_snippet`: HTML that puts the webinar on your own page in an iframe that sizes itself.
- Enhanced sound (`enhance_audio`), silences and `filler_mode` on `save_edit`, and clip scores.
- Caption and transcript translations: `translations`, `request_translations`, `remove_translation`, `translation_url`.
- Reminder emails (`reminder_day_on`, `reminder_hour_on`) and the on-stage guest limit (`max_stage_guests`, `Engagement.stage`).
- Registration sync to a signed webhook or HubSpot (`sync_destinations`, `add_webhook`, `connect_hubspot`, `update_destination`, `remove_destination`, `test_destination`, `deliveries`) and `verify_webhook_signature`.
- The speakers' teleprompter: `teleprompter`, `save_teleprompter` (raises `ScriptChangedError` on a conflicting save).

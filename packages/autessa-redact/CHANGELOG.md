# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.1.1 (unreleased)

- `create_item` and `chunked` take the redaction options `redact_file` does: `audio_redaction`, `payment_segment`, `redact_all_channels`, `keep`, `tuning`, `vocabulary` and `retain_original_days`.

## 0.1.0

Initial release.

- `Redact` and `AsyncRedact`: redact one recording, a link or a batch with Autessa SecurePass.
- Chunked uploads for calls in progress, with missing chunks sent again at finalize.
- Signed evidence reports, the review queue and uploads.

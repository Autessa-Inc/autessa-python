# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.5.0 (unreleased)

- No code changes. Released together with the other packages in this repo.

## 0.4.2

- No code changes. Released together with the other packages in this repo.

## 0.4.1

- No code changes. Released together with the other packages in this repo.

## 0.4.0

- No code changes. Released together with the other packages in this repo.

## 0.3.0

No code changes. Released together with the other packages in this repo.

## 0.2.1

- `ChunkedUpload.close()` and `AsyncChunkedUpload.close()`: give up on an upload and delete its temporary audio file.
- `ChunkedUpload` and `AsyncChunkedUpload` delete their temporary audio file when the last chunk fails to send in `finish()`, and when a `with` block ends in an error. Before, the file stayed open.

## 0.2.0

- `wait_for_evidence`: wait for the second pass and get the evidence document.
- `missing_chunks`: the chunks a refused finalize says are missing.

## 0.1.1 (2026-12-17)

- `create_item` and `chunked` take the redaction options `redact_file` does: `audio_redaction`, `payment_segment`, `redact_all_channels`, `keep`, `tuning`, `vocabulary` and `retain_original_days`.

## 0.1.0

Initial release.

- `Redact` and `AsyncRedact`: redact one recording, a link or a batch with Autessa SecurePass.
- Chunked uploads for calls in progress, with missing chunks sent again at finalize.
- Signed evidence reports, the review queue and uploads.

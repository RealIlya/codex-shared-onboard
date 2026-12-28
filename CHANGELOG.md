# Changelog

## 0.9.2

- The extractor now asks for each independently confirmed decision in a
  message, including decisions approved together in a list. It accepts up to
  eight proposals per batch in one model call. Topics that remain ambiguous
  can be reviewed as `unknown`.
- The same evidence requirements, approval rules and opt-outs apply. A valid
  partial response does not trigger extra calls.

Upgrade from 0.9.1 with the usual installer. No database migration is needed.

## 0.9.1

- A project hint offers one search for up to eight matching topic IDs.
  The new `--ids` option returns complete records within 32 KiB and lists
  unavailable or oversized entries. Single-topic `--id` searches still work.
- If the managed launcher is missing or changed, the hint uses explicit
  interpreter, script and profile paths to avoid selecting a different installation.
- The worker skips extraction for clear requests to recall earlier decisions.
  Mixed requests, corrections and unfamiliar phrasing still go through extraction.
- Quest reports `ended` after Shared validates the result and commits it
  locally. Rejected results and failed commits report `failed`.

Upgrade from 0.9.0 with the usual installer. The memory database and Quest v1
feed require no migration.

## 0.9.0

- Managed installations publish an optional private local feed for Quest v1.
  The feed exposes aggregate memory counts and observed extraction and
  consolidation turns from the installed worker. Both products remain standalone.
- The worker observes its existing ephemeral CLI call, discards event payloads
  and keeps the schema-validated last message. Manual commands and archive
  imports stay outside the feed. Setup leaves capture and startup settings alone
  unless explicitly requested.
- Profile registration survives worker restarts, upgrades and rollback.
  Interrupted removal retains the information needed to retry. A different
  prefix cannot replace the owner's registration.
- Windows updates skip identical runtime files already loaded by the worker.
- Added an isolated managed-cycle fixture and Windows and Linux coverage for
  activity, privacy, interruption, upgrades and removal.

Upgrade with the usual installer or applied setup. Existing 0.8.0 installations
need no memory migration. See [English](README.md#optional-quest-dashboard) or
[Русский](README.ru.md#интеграция-с-quest) for discovery and test instructions.

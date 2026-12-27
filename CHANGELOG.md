# Changelog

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

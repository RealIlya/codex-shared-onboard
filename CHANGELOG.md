# Changelog

## 0.9.8

- Reuse existing portable role templates for creation and comparison.
  Distinguish matching instructions, differences and identity collisions
  without changing the default list response.
- Update one role's instructions after explicit comparison. Recheck both
  files, preserve local TOML settings and keep a private recovery copy.
  Legacy rules history and global instructions remain separate.

## 0.9.7

- Publish selected portable role templates and create up to 16 missing
  roles after a guarded preview. Preserve existing roles and keep model
  and tool choices on the receiving device.
- Allow receiving instructions into a blank local `AGENTS.md`. Account for
  UTF-8 BOMs and line endings in validation while preserving exact bytes,
  backups and valid later versions in existing histories.

## 0.9.6

- Select Russian for Russian UI locales in setup, the Linux wizard and CLI.
  English is the default and fallback. Keep machine protocols stable.
- Add revision-guarded local JSON management for Shared hooks, capture
  policies, project removal and private review. Codex controls hook trust.
- Preview and exchange selected global instructions or role instruction
  text per file. Keep role permissions and settings local, require explicit
  decisions, and save private originals before replacement.

## 0.9.5

- List local project policies and matching hook registrations through
  `memories project list --json`. Register a new local folder with
  `memories project create`. It defaults to receive-only. Explicit capture
  requires manual review and leaves consolidation off.
- Reject duplicate names and overlapping roots inside the registration
  transaction, including case aliases on WSL Windows mounts. Check directory
  identity on local Windows matches. Accept a short working path for a long
  registration. Skip automatic capture and recall for ambiguous matches and
  legacy stored short names that may have been reassigned. See the guides
  before reconnecting. Existing data and policies stay intact.

## 0.9.4

- Eligible prompts in opted-in projects can show a catalog of up to 24
  approved topic IDs, including on questions with no matching words in a
  small project. The current agent can choose by meaning or skip the lookup.
- Project search with `--select` returns only the chosen originals, with a
  warning for known conflicting decisions. Existing `--ids` overviews and
  `--related` searches retain their grouping and limits.
- Explicit requests to avoid reading project memory suppress recall hints.
  Use `#no-share` to skip capture as well.

## 0.9.3

- The existing extraction call can suggest short alternative search phrases.
  Only local term hashes affect ranking, tied to the approved revision. They
  are never published or displayed as evidence.
- A project recall hint can suggest one reformulated search with `--related`,
  including when no direct matches were found. Explicit overview requests
  can include all eligible source IDs for projects with up to eight notes.
- Bounded lookups keep the eight-ID and 32 KiB limits. Earlier records,
  positional search and exact IDs remain available.
- A verified ownership dispute stays visible as a warning on exact lookup
  and blocks automatic recall even if another project's missing history
  interrupts the index refresh.

The optional local search tables work with the existing v2 database.
Upgrading does not reprocess past conversations or change consent.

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

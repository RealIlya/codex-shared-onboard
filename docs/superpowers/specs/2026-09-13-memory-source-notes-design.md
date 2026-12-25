# Shared Memory Source Notes

Status: approved by the user; implemented, with verification recorded separately.

## Scope and Evidence

Add explicit prepared-note exchange alongside existing whole-directory memory
snapshots. Keep generated memory local. Do not extract facts from sessions or
republish generated aggregates.

The isolated Codex 0.154.0 experiment on 2026-09-13 succeeded on both profiles:
eight scenarios after exchange and eight after correcting a 30-day threshold to
45 days. All six native consolidations completed in 39-80 seconds. The experiment
used prepared notes, file-copy transport, and four temporary-database cooldown
adjustments. Production integration must not reproduce those database edits.
The experiment did not validate automatic extraction, arbitrary semantic conflict
resolution, or cold-start memory initialization.

## CLI Contract

```text
codex-shared memories notes add FILE --project PROJECT --id RECORD [--apply]
codex-shared memories notes publish [--apply]
codex-shared memories notes consume [--apply]
codex-shared memories status
```

Existing global `--codex-dir` and `--shared-dir` apply to all new commands.
Mutations are dry-run by default. Dry-runs must not create directories, identities,
locks, receipts, backups, or files in either configured root. Native SQLite
inspection uses an automatically removed private temporary database/WAL copy
outside those roots: SQLite mode=ro alone can create native sidecars. No new
service, scheduler, or model invocation. Reject system temporary directories inside
either configured root before copying any database bytes.

- `add` registers a UTF-8 Markdown file as a locally authored source. The first
  revision is 1. Identical content is a no-op; changed content increments the
  revision for the same project and record ID. The command prints the proposed
  origin, revision, and digest before applying.
- `publish` exports only the explicitly registered local-origin records. It never
  scans `MEMORY.md`, rollout summaries, imported notes, or the Codex database.
- `consume` validates shared records and delivers the latest compatible revision
  into local `memories/extensions/ad_hoc/notes`. It also delivers this machine's
  registered records, so originating and receiving machines use the same path.
- `status` reports local records, publication, delivery, conflicts, native memory
  readiness, and best-effort native consolidation job status. `doctor` includes
  a concise summary using the same inspection code.

## Storage and Identity

```text
<codex-dir>/shared-memory-notes/identity.json
<codex-dir>/shared-memory-notes/records/<record-key>/<revision>.json
<codex-dir>/shared-memory-notes/receipts.json
<codex-dir>/shared-memory-notes/transactions/
<shared-dir>/memory-notes/<origin-id>/<record-key>/<revision>.json
<codex-dir>/memories/extensions/ad_hoc/notes/shared-<record-key>.md
```

Tool-owned state is outside generated `memories/` and stays local. The identity is
a persisted random UUID, created on the first applied `add`. It is not a hostname
or a distributed writer lease. Cloning this local state to another machine is
unsupported and must be documented as an origin-collision risk.

Logical identity is `(project, record_id)`. Both are lowercase portable slugs,
1-64 characters, matching `[a-z0-9]+(?:-[a-z0-9]+)*`. The record key is SHA-256 of
the canonical JSON array `[project, record_id]`, not a user-supplied path.

Each revision is an immutable JSON envelope containing `schema_version: 1`,
`origin_id`, `project`, `record_id`, positive integer `revision`,
`previous_digest` (null for revision 1), `body`, and `digest`. The digest covers
the envelope without `digest`, serialized as UTF-8 JSON with sorted keys,
compact separators, and `ensure_ascii=True`. Revision links use that digest.
Reject duplicate JSON keys, unknown schema versions, unknown fields, malformed
identifiers, empty bodies, and bodies exceeding 256 KiB UTF-8.

All revisions are retained in v1. Consumers require a complete consistent chain
from revision 1 to the latest observed revision. Missing files during Syncthing
delivery are incomplete transport, not permission to apply a partial chain.

## Publication, Delivery, and Conflicts

Publication appends complete immutable envelopes using same-directory staging
and atomic no-clobber hard-link publication (ext4/NTFS or equivalent support is
required; unsupported filesystems fail closed). Existing identical envelopes are skipped;
existing differing envelopes are never overwritten. Staging files are ignored by
readers; malformed final files and Syncthing conflict copies are errors.

Before applying a consume batch, validate every candidate, the receipt ledger,
all target paths, and the current contents of previously delivered managed files.
Reject the entire batch on any conflict:

- Two origins claim the same logical record, including a local registered record.
- The same origin/revision has different contents or a broken predecessor chain.
- A proposed revision conflicts with previously recorded delivery history.
- A managed target was edited locally or exists without a matching receipt.
- A path is a symlink/junction, escapes its configured root, or overlaps another
  storage root in a way that would copy runtime/generated data into publication.

Older already-known revisions never downgrade local delivery. Differently named
records with contradictory prose are not automatically recognized as a semantic
conflict. The UI and documentation must state this limitation.

Render each delivered note with project, logical ID, origin, revision, and digest
metadata, followed by the source body. Explain that revisions supersede only the
same logical record; different records can describe complementary parts of one
project. Metadata is attribution, not proof that the body is true or safe.

Receipts retain compact source metadata, the accepted revision digest chain, and
the rendered file digest, not complete source bodies (receipt schema version 2).
They are separate from the local-authorship registry, preventing automatic
re-export. `add` refuses files inside generated memory, shared publications, and
tool-managed storage. Deliberate copying into a new external source file remains
an explicit user action, not something content hashes can prevent.

Cooperative local locking prevents overlapping tool mutations. Stage all delivery
files and receipt updates before replacement. Persist a transaction journal with
before-images so caught failures restore pre-operation state. An interrupted
transaction blocks further mutation until the next applied consume validates and
recovers it; read-only diagnostics report it. Do not claim atomicity across
multiple files or coordination with an independently running Codex process.
Validate the entire pending queue first, then select one deterministic prefix
whose recovery journal fits 8 MiB. Apply only that rollback-protected batch per
invocation and report selected/remaining counts. Repeated consumes drain a large
offline backlog; do not partially apply a queue containing invalid candidates.

## Native Codex Boundary

Consume requires a real, already initialized local memory directory with generated
`MEMORY.md` and `memory_summary.md` and a valid local memory Git repository.
Refuse legacy live memory links and uninitialized layouts. Do not initialize,
commit, reset, or otherwise mutate Codex's internal Git repository.

Inspect native job state through a private temporary copy when the installed
schema is recognized. Copy the main database and WAL, verify source fingerprints
before and after reading, and query only the copy. Cap each copied file at 128 MiB;
larger or continually changing sources block delivery with an explicit diagnostic.
Refuse delivery while consolidation is observed running. This is a best-effort
preflight, not a lock against a later Codex startup; instruct operators to perform
delivery while Codex sessions are idle. Unknown schemas are reported explicitly
and block consume rather than being interpreted as idle.

Do not enable memory generation or change writer-role markers automatically.
Generation disabled is a warning: delivery can succeed but consolidation will not
follow until the user enables it. A later eligible Codex turn handles aggregation
under native cooldown and quota rules. Do not launch a neutral turn automatically.

Never label an individual record `aggregated` merely because a global job finished
or a keyword appears in an aggregate. Report `delivered`, native last-success time,
and `incorporation not verified` separately. If Codex prunes a delivered note,
preserve the receipt, report the missing note, and do not endlessly redeliver the
same revision. A genuinely newer revision may be delivered again.

SHA-256 detects corruption and revision mismatches, not malicious trusted peers.
Shared-folder membership is the trust boundary in v1. No signatures or automatic
semantic reconciliation. Imported content is data, not operational permission.

## Compatibility and Implementation Boundaries

Keep `memories publish/consume` unchanged as explicit whole-directory snapshot
operations; clarify that they replace local generated state and are not note
exchange. Do not silently migrate writer/reader settings or active installations.

Keep the standard-library-only, single-file CLI distribution. Add a cohesive
source-note helper section and built-in self-tests in `codex_shared_onboard.py`.
Do not refactor unrelated skill, launcher, or Syncthing API behavior. Update both
README languages, help examples, and doctor output together. The installed shared
memory policy skill is outside this repository; do not silently rewrite it.
Document that its one-writer rule still applies to the old shared snapshot flow,
not to independent local generation using explicit note exchange.

## Verification

- Exercise dry-run and apply for add, publish, and consume in temporary roots.
- Simulate A and B with separate local directories and file-copy transport.
- Verify origin persistence, duplicate no-ops, revisions, chain integrity, and
  imported-record exclusion from publishing.
- Test different-origin collisions, stale revisions, broken chains, partial
  delivery, corrupt hashes, malformed JSON, oversized bodies, and unknown schemas.
- Test path traversal, symlinks/junction guards, local edits, unmanaged collisions,
  active native jobs, missing memory initialization, and recovery after failure.
- Verify no generated aggregate, runtime database, config, or internal Git content
  is changed by note commands; only managed extension notes may change.
- Verify status/doctor do not equate delivery with incorporation and handle missing
  or pruned notes without re-export or repeated delivery.
- Run `self-test`, `py_compile`, help smoke tests, and `git diff --check`.
- Repeat a bounded two-profile native Codex test through the implemented commands
  as a separate quota-consuming integration check; synthetic jobs/fixtures are
  sufficient for routine self-tests and must never touch real `~/.codex`.

## Explicit Non-Goals

No session extraction, arbitrary generated-memory merging, production DB writes,
forced consolidation, deletion/tombstone propagation, origin takeover, automatic
conflict resolution, daemon scheduling, or new Syncthing API configuration.

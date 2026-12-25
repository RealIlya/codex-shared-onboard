# Memory Source Notes Verification

Date: 2026-09-13. Branch: `feature/memory-source-notes`.
Native integration executable: Codex CLI 0.154.0.

## Native CLI Integration

Two independent temporary profiles were cloned from already initialized synthetic
profiles from the earlier experiment. No production memories or authorization
files were copied as persistent fixtures. Authorization was copied temporarily
with mode 0600 during model runs and removed afterwards.

The new CLI registered different prepared notes on A and B, published only each
origin's own record, and consumed validated records into each local memory.
Separate transport folders were synchronized by file copying, not live Syncthing.
The initial test harness mistakenly nested shared storage inside a Codex root;
the CLI correctly rejected it. The harness was corrected to use sibling roots.

The project `atlas-cli-refunds` was new to both profiles. Accounting used
`floor(1567 * 4700 / 12000) = 613` regular points and excluded promotional points.
Execution used composite merchant/refund deduplication before age evaluation,
gateway confirmation, and a strictly-greater-than-21-day manual-review threshold.
A second revision changed only that threshold to 60 days.

| Stage | Machine A | Machine B |
|---|---|---|
| Native consolidation after CLI delivery | done, 87 seconds | done, 66 seconds |
| Fresh-session questions after delivery | 8/8 correct | 8/8 correct |
| Native consolidation after CLI revision | done, 35 seconds | done, 51 seconds |
| Fresh-session questions after revision | 8/8 correct | 8/8 correct |

Expected new-point sequences for the eight questions:

```text
revision 1: 613, 0, 613,   0, 0, 0, 613,   0
revision 2: 613, 0, 613, 613, 0, 0, 613, 613
```

Questions covered a new confirmed refund, completed-pair retry, another merchant
with the same refund ID, age 22, pending gateway confirmation, age 61, exactly 21,
and exactly 60 days. Point amounts were checked programmatically; processing
decisions and explanations were inspected manually. All four answers contained
structured citations to their own `MEMORY.md`. Recorded probe commands read only
the respective local generated memory, not source fixtures or the other profile.

All four jobs were native internal consolidations. To keep the test bounded, its
harness changed the completed-job timestamp in each temporary database before
the two rounds (four explicit clock simulations). The product CLI contains no
such operation. This test did not wait six hours and does not prove a supported
immediate-consolidation API.

Repeated CLI consume produced no changed managed notes, and native memory Git
workspaces remained clean. Each local-origin registry contained only one logical
record despite receiving two. Receipt schema 2 contained metadata without bodies.
Production `MEMORY.md`, `memory_summary.md`, and `raw_memories.md` hashes matched
their pre-test values. Temporary authorization files were absent at completion.

## Regression Coverage

Built-in `self_test_memory_notes` covers dry-run, immutable publication, local
origin identity, revision updates, repeat delivery, imported-record exclusion,
body limits, malformed/duplicate-key JSON, incomplete chains, foreign-origin
collisions, managed-note edits, pruning, active/unknown native jobs, safe paths,
transaction rollback, interrupted recovery, and invalid recovery metadata.

Review found and regression tests reproduced three additional defects before
fixes: receipt bodies accumulated and blocked small later updates; SQLite
`mode=ro` created native WAL/SHM sidecars; interrupted updates were reported as
local edits instead of pending recovery. Fixes use compact receipt metadata,
private temporary database/WAL inspection, and journal-first status reporting.
An additional race test verifies that late publication cannot be overwritten.

Follow-up review reproduced two more boundary failures: a temporary directory
inside shared storage could briefly expose the native database; a fresh reader
could not consume an existing 24-note maximum-size backlog. Inspection now rejects
temporary directories inside either configured root before copying. Consume
validates every candidate before selecting one bounded, rollback-protected batch;
it reports the remainder for subsequent invocations. Both regressions pass.

Independent final re-review found no residual P2-or-higher defects in those fixes.
Its separate fixtures drained 24 maximum-size notes as 23 + 1 and maximum-size
corrections as 11 + 11 + 2. It checked actual TMPDIR subprocesses, late unmanaged
targets, unchanged dry-runs, exact rollback after write failure, and interrupted
receipt replacement recovery. These checks did not repeat native model runs.

Commands used:

```bash
python3 codex_shared_onboard.py self-test
python3 -m py_compile codex_shared_onboard.py
python3 codex_shared_onboard.py memories --help
python3 codex_shared_onboard.py memories notes add --help
git diff --check
```

## Evidence and Limits

Runtime artifacts were written under
`/tmp/codex-notes-cli-integration-20260913/`: `cli-events.jsonl`, per-profile native
job results, per-probe answers and events, checkpoints, `verify.py`, and
`verification.json`. Harness: `/tmp/codex-notes-cli-integration.py`. These artifacts
are temporary; this repository document preserves the result summary.

Not verified here: live Syncthing, Windows-native runtime, power-loss durability,
automatic source extraction, semantic conflicts across different record IDs,
deletion propagation, or indefinite recall. No commands were installed globally,
no production memory configuration was changed, and no commit/push was made.

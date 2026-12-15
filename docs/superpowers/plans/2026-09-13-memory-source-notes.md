# Memory Source Notes Implementation Plan

Approved design: `../specs/2026-09-13-memory-source-notes-design.md`.
Execution: inline, on `feature/memory-source-notes`, without committing or installing.
Keep the single-file standard-library CLI and existing snapshot commands.

## 1. Records and CLI

Status: complete; missing-command RED baseline and regression suite verified.

- Add built-in temporary-directory regression tests for `notes add/publish/consume`
  and `memories status`. Run to establish a missing-command RED baseline.
- Implement strict JSON envelopes, canonical hashes, portable identities, safe
  paths, immutable revision chains, local origin registry, and publication.
- Verify dry-run leaves no state and repeat add/publish does not create revisions.

## 2. Delivery and Safety

Status: complete; failure injection, recovery, and bounded-backlog tests pass.

- Add tests for two origins, partial transport, corruption, revisions, imported
  exclusion, locally edited notes, unmanaged paths, and origin collisions.
- Implement complete-batch preflight, native readiness checks, local process
  locking, durable before-image journal, rollback, and interruption recovery.
- Verify no generated aggregate, native database, configuration, or Git state is
  written. Receipts track delivery only. Same-revision pruned notes stay missing.
- Inject a failure between target replacements and verify exact rollback; simulate
  an interrupted journal and verify recovery blocks unsafe further operations.

## 3. Diagnostics and Documentation

Status: complete; operator help, status, doctor, and both READMEs updated.

- Reuse read-only inspection in `memories status` and doctor. Include unknown
  schema, active native job, missing/pruned notes, and unverified incorporation.
- Update argparse descriptions and both READMEs with identical examples, v1
  limitations, native initialization requirements, and old snapshot distinction.

## 4. Verification

Status: complete; native integration and full self-test pass. Independent final
review found no residual important defects in the reviewed fixes.
Evidence: `../specs/2026-09-13-memory-source-notes-verification.md`.

- Run `python3 codex_shared_onboard.py self-test`, `python3 -m py_compile
  codex_shared_onboard.py`, help smoke tests, and `git diff --check`.
- Review the complete scoped diff against the approved design and add regression
  tests for any findings before fixing them.
- Exercise the actual new commands against two disposable Codex profiles with
  native consolidation and fresh-session recall, retaining explicit evidence of
  any test-only clock simulation. Never run mutations against real `~/.codex`.
- Summarize implemented behavior, test evidence, residual risks, and changed files.

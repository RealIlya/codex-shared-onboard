"""Exercise the actual managed inference transport with disposable Python children."""

from __future__ import annotations

import _thread
import argparse
import asyncio
import contextlib
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[1]
sys.path.insert(0, str(ROOT))
import codex_shared_onboard as shared


PRIVATE_SENTINEL = "synthetic private text & credential"
RESPONSE = b'{"summary":"synthetic"}'
PAYLOAD = {"evidence": {"u1": "x" * 30_000}, "topics": []}
SCHEMA = {"type": "object", "properties": {"summary": {"type": "string"}}, "required": ["summary"]}


def fake_child(mode: str, argv: list[str]) -> None:
    assert "--ephemeral" in argv and "read-only" in argv
    assert ("--json" in argv) == (mode != "manual")
    profile = Path(os.environ["CODEX_HOME"])
    scratch = Path(os.environ["CODEX_SQLITE_HOME"])
    assert scratch == Path.cwd() and profile.parent == scratch.parent.parent
    schema = Path(argv[argv.index("--output-schema") + 1])
    response = Path(argv[argv.index("--output-last-message") + 1])
    assert schema.parent == response.parent == scratch

    def emit(kind: str, **fields: object) -> None:
        sys.stdout.buffer.write(json.dumps({"type": kind, **fields}).encode("utf-8") + b"\n")
        sys.stdout.buffer.flush()

    if mode.startswith("pipeline-"):
        request = json.load(sys.stdin.buffer)
        extract = "evidence" in request
        emit("turn.started", item=PRIVATE_SENTINEL)
        emit("turn.completed", usage=PRIVATE_SENTINEL)
        if mode == "pipeline-nonzero":
            sys.exit(73)
        if extract:
            result = {"candidates": [
                dict(kind="project_decision", change="propose", uncertainty="none", topic="timing",
                     fact="The fixture interval is 137 seconds.", evidence_ids=["u1"])]}
            if mode == "pipeline-invalid":
                del result["candidates"][0]["fact"]
        else:
            result = {"groups": [dict(relation="single", source_ids=[row["id"]], summary="")
                                 for row in request["sources"]]}
            if mode == "pipeline-invalid":
                result["groups"][1]["source_ids"] = result["groups"][0]["source_ids"]
        response.write_bytes(json.dumps(result).encode("utf-8"))
        return

    assert json.loads(schema.read_bytes()) == SCHEMA
    if mode in {"inherited", "timeout-inherited"}:
        gate = str(scratch.parent / "release")
        child = ("import pathlib,sys,time\n"
                 "deadline = time.monotonic() + 5\n"
                 "while not pathlib.Path(sys.argv[1]).exists() and time.monotonic() < deadline:\n"
                 "    time.sleep(0.05)\n")
        subprocess.Popen(
            [sys.executable, "-B", "-I", "-c", child, gate], cwd=Path(sys.executable).parent,
            stdin=sys.stdin, stdout=sys.stdout, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    if mode in {"timeout", "timeout-inherited"}:
        emit("turn.started")
        time.sleep(20)  # Keep stdin unread.
        return
    if mode == "oversize":
        emit("turn.started")
        sys.stdout.buffer.write(b'{"type":"item.updated","body":"' + b"x" * (1024 * 1024))
        sys.stdout.buffer.flush()
    if mode == "backpressure":
        for _ in range(160):
            emit("item.updated", item={"type": "turn.started", "body": PRIVATE_SENTINEL * 100})
        sys.stderr.buffer.write(PRIVATE_SENTINEL.encode() * 10000)
        sys.stderr.buffer.flush()

    assert json.loads(sys.stdin.buffer.read()) == PAYLOAD
    if mode in {"active", "backpressure"}:
        sys.stdout.buffer.write(b'{"type":"turn.')
        sys.stdout.buffer.flush()
        time.sleep(0.03)
        sys.stdout.buffer.write(b'started"}\r\n')
        sys.stdout.buffer.flush()
    if mode in {"fast", "callback", "crash", "cancel", "malformed", "partial", "clean", "early-eof", "failed",
                "inherited", "revoke"}:
        emit("turn.started")
    if mode == "cancel":
        time.sleep(20)
        return
    if mode == "crash":
        os._exit(73)
    if mode in {"active", "early-eof", "early-eof-silent"}:
        if mode in {"early-eof", "early-eof-silent"}:
            os.close(sys.stdout.fileno())
        deadline = time.monotonic() + 7
        while not (scratch.parent / "release").exists():
            if time.monotonic() >= deadline:
                raise ValueError("fixture did not receive release")
            time.sleep(0.01)
    if mode == "malformed":
        sys.stdout.buffer.write(b'{"type":"turn.completed","type":"turn.started"}\n')
        sys.stdout.buffer.flush()
    if mode == "invalid":
        sys.stdout.buffer.write(b'{"type":"turn.started","item":"\xff"}\n')
        sys.stdout.buffer.flush()
    if mode == "partial":
        sys.stdout.buffer.write(b'{"type":"turn.completed"}')
        sys.stdout.buffer.flush()
    if mode in {"active", "backpressure", "callback", "fast", "invalid", "malformed", "revoke"}:
        emit("error", message=PRIVATE_SENTINEL)
        emit("turn.completed", usage={"input_tokens": 1, "output_tokens": 1})
    if mode == "failed":
        emit("turn.failed", error={"message": PRIVATE_SENTINEL})
    response.write_bytes(RESPONSE)


class RunObservedTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = self.enter(tempfile.TemporaryDirectory(prefix="shared-stream-test-"))
        self.root = Path(temp).resolve()
        self.root.joinpath("profile").mkdir()
        self.scratch = self.root / "scratch"
        self.scratch.mkdir()
        self.ctx = shared.Context(self.root / "profile", self.root / "shared", True)
        self.events = []
        self.launches = 0
        self.output = io.StringIO()
        self.hook = lambda _event: None
        self.on_launch = lambda: None
        self.ctx.quest_turn = self.observe
        self.enter(contextlib.redirect_stdout(self.output))
        self.enter(contextlib.redirect_stderr(self.output))
        self.enter(patch.object(shared, "_auto_workspace_roots", return_value=()))
        self.enter(patch.object(shared, "_auto_absolute_paths", return_value=[Path(sys.executable).parent]))
        self.enter(patch.object(shared, "_auto_codex_executable", return_value=Path(sys.executable)))
        self.enter(patch.object(shared, "_auto_scratch_root", return_value=self.scratch))

    def enter(self, cm):
        result = cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        return result

    def tearDown(self) -> None:
        self.assertEqual(self.output.getvalue(), "")
        self.assertFalse(list(self.ctx.codex_dir.glob("sessions/**")))
        self.assertFalse(list(self.scratch.glob("codex-memory-extract-*")))

    def observe(self, stage: str, event: str) -> None:
        self.events.append((stage, event, time.monotonic()))
        self.hook(event)

    @contextlib.contextmanager
    def synthetic(self, mode: str):
        original = asyncio.BaseEventLoop.subprocess_exec
        popen = subprocess.Popen

        def child(command):
            self.launches += 1
            self.on_launch()
            return [sys.executable, "-B", "-I", "-u", str(SCRIPT), "--child", mode, *command[1:]]

        async def synthetic(loop, protocol_factory, *command, **options):
            if mode == "launch-failure":
                self.launches += 1
                raise OSError(PRIVATE_SENTINEL)
            return await original(loop, protocol_factory, *child(command), **options)

        def manual(command, **options):
            return popen(child(command), **options)

        seam = (patch.object(shared.subprocess, "Popen", side_effect=manual) if mode == "manual"
                else patch.object(asyncio.BaseEventLoop, "subprocess_exec", synthetic))
        with seam:
            yield

    def invoke(self, mode: str, *, stage: str = "extract", generation: str | None = None) -> bytes | None:
        with self.synthetic(mode):
            return shared.auto_infer(self.ctx, PAYLOAD, SCHEMA, "synthetic", stage=stage, generation=generation)

    def assert_events(self, *expected: str, stage: str = "extract") -> None:
        self.assertEqual([(name, event) for name, event, _ in self.events], [(stage, event) for event in expected])

    def check_pipeline_result(self, stage: str, failure: str | None) -> None:
        activity = shared.QuestActivity(None)
        table = {"extract": "candidates", "consolidate": "consolidation_batches"}[stage]
        with shared.auto_database(self.ctx, write=True, create=True) as db:
            db.execute("INSERT INTO projects VALUES('shop',?,'[]',?,'[]','active')",
                       (str(self.root), json.dumps(["timing"])))
            db.execute("INSERT INTO consolidation_projects VALUES('shop','active-group')")
            db.execute("INSERT INTO turns VALUES('shop','session','turn',?,?,?,0,0)",
                       (time.time() - 1000, "Decision timing: The fixture interval is 137 seconds.", "Recorded."))
            for topic in ("one", "two"):
                db.execute("INSERT INTO knowledge VALUES('shop',?,'fixture',1,?,?)",
                           (topic, shared.notes_hash(topic.encode()), topic))
            if failure == "commit":
                db.execute("CREATE TABLE fixture_parent (id INTEGER PRIMARY KEY)")
                db.execute("CREATE TABLE fixture_child (parent INTEGER REFERENCES fixture_parent(id) "
                           "DEFERRABLE INITIALLY DEFERRED)")
                db.execute(f"CREATE TRIGGER fixture_abort AFTER INSERT ON {table} "
                           "BEGIN INSERT INTO fixture_child VALUES (7); END")

        states = []
        committed = []

        def observe(event):
            activity.turn(stage, event)
            states.append(activity.source.copy())
            if event == "ended":
                with shared.auto_database(self.ctx) as db:
                    committed.append(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0])

        self.hook = observe
        mode = failure if failure in ("invalid", "nonzero") else "valid"
        args = argparse.Namespace(memories_command=stage, model_home=None, idle_seconds=0, project=None)
        with self.synthetic("pipeline-" + mode), contextlib.redirect_stdout(io.StringIO()):
            shared.auto_cycle(self.ctx, args)

        outcome = "failed" if failure else "ended"
        self.assert_events("started", "completed", outcome, stage=stage)
        self.assertEqual(self.launches, 1)
        self.assertEqual(states[0]["state"], stage)
        self.assertEqual(states[1]["state"], "idle")
        self.assertIsNone(states[1]["last"])
        self.assertEqual(states[2]["state"], "idle")
        self.assertEqual(states[2]["last"], dict(activity=stage, result=outcome, started_ms=states[0]["since_ms"],
                                                 ended_ms=states[1]["since_ms"]))
        self.assertEqual(committed, [1] if failure is None else [])
        if failure == "commit":
            self.assertRegex(self.ctx.errors[0], "FOREIGN KEY constraint failed")
        elif failure == "invalid":
            error = ("invalid candidate fields" if stage == "extract" else "repeated or invented a source")
            self.assertIn(error, self.ctx.errors[0])
        elif failure == "nonzero":
            self.assertIn("Memory inference failed", self.ctx.errors[0])
        else:
            self.assertEqual(self.ctx.errors, [])

        with shared.auto_database(self.ctx) as db:
            if stage == "extract":
                self.assertEqual(db.execute("SELECT count(*) FROM candidates").fetchone()[0], int(failure is None))
                self.assertEqual(db.execute("SELECT prompt IS NOT NULL FROM turns").fetchone()[0], int(bool(failure)))
            else:
                self.assertEqual(db.execute("SELECT count(result) FROM consolidation_batches").fetchone()[0],
                                 int(failure is None))
                self.assertEqual(db.execute("SELECT count(*) FROM knowledge").fetchone()[0], 2)

    def test_extract_outcome_after_commit(self):
        self.check_pipeline_result("extract", None)

    def test_extract_invalid_response(self):
        self.check_pipeline_result("extract", "invalid")

    def test_extract_commit_failure(self):
        self.check_pipeline_result("extract", "commit")

    def test_consolidation_outcome_after_commit(self):
        self.check_pipeline_result("consolidate", None)

    def test_consolidation_invalid_response(self):
        self.check_pipeline_result("consolidate", "invalid")

    def test_consolidation_commit_failure(self):
        self.check_pipeline_result("consolidate", "commit")

    def test_late_nonzero_exit(self):
        self.check_pipeline_result("extract", "nonzero")

    def test_fast_consolidation_tracks_both_transitions(self):
        self.assertEqual(self.invoke("fast", stage="consolidate"), RESPONSE)
        self.assert_events("started", "completed", stage="consolidate")
        self.assertEqual(self.launches, 1)

    def test_silent_child_and_manual_path_do_not_animate(self):
        self.assertEqual(self.invoke("silent"), RESPONSE)
        self.ctx.quest_turn = None
        self.assertEqual(self.invoke("manual"), RESPONSE)
        self.assert_events()

    def test_real_heartbeat_and_finish_while_child_waits(self):
        def release(event):
            if event == "heartbeat":
                self.scratch.joinpath("release").touch()

        self.hook = release
        self.assertEqual(self.invoke("active"), RESPONSE)
        self.assert_events("started", "heartbeat", "completed")
        self.assertLess(self.events[1][2] - self.events[0][2], 4)

    def test_backpressure_drains_stdout_stderr_and_large_request_concurrently(self):
        with patch.object(shared, "AUTO_MODEL_TIMEOUT", 6):
            self.assertEqual(self.invoke("backpressure"), RESPONSE)
        self.assert_events("started", "completed")

    def test_invalid_oversized_and_missing_terminal_evidence_clears(self):
        cases = ("malformed", "oversize", "partial", "clean", "invalid", "early-eof", "early-eof-silent")
        for mode in cases:
            with self.subTest(mode=mode):
                self.events.clear()
                if mode.startswith("early-eof"):
                    self.scratch.joinpath("release").unlink(missing_ok=True)
                    self.hook = lambda event: self.scratch.joinpath("release").touch() if event == "unknown" else None
                self.assertEqual(self.invoke(mode), RESPONSE)
                expected = ("unknown",) if mode in {"invalid", "early-eof-silent"} else ("started", "unknown")
                self.assert_events(*expected)
        self.assertEqual(self.launches, len(cases))

    def test_observer_exceptions_are_private_and_child_finishes(self):
        def broken(_event):
            raise RuntimeError(PRIVATE_SENTINEL)

        self.hook = broken
        self.assertEqual(self.invoke("callback"), RESPONSE)
        self.assert_events("started", "completed")
        self.events.clear()
        with patch.object(shared, "_auto_turn_event", side_effect=RuntimeError(PRIVATE_SENTINEL)):
            self.assertEqual(self.invoke("fast"), RESPONSE)
        self.assert_events("unknown")

    def test_nonzero_exit_and_failed_turn_report_failed(self):
        with self.assertRaisesRegex(ValueError, "compatibility"):
            self.invoke("crash")
        self.assert_events("started", "failed")
        self.events.clear()
        self.assertEqual(self.invoke("failed"), RESPONSE)
        self.assert_events("started", "failed")

    def test_failed_spawn_has_no_turn(self):
        with self.assertRaisesRegex(ValueError, "could not start"):
            self.invoke("launch-failure")
        self.assert_events()
        self.assertEqual(self.launches, 1)

    def test_timeout_kills_and_cleans_stalled_child_with_unread_input(self):
        for mode in ("timeout", "timeout-inherited"):
            with self.subTest(mode=mode):
                self.events.clear()
                started_at = time.monotonic()
                try:
                    with patch.object(shared, "AUTO_MODEL_TIMEOUT", 2), self.assertRaisesRegex(ValueError, "timed out"):
                        self.invoke(mode)
                    self.assert_events("started", "failed")
                    self.assertLess(time.monotonic() - started_at, 4)
                finally:
                    self.scratch.joinpath("release").touch()
                    if mode == "timeout":
                        self.scratch.joinpath("release").unlink()

    def test_keyboard_interrupt_clears_open_turn_and_cleans_child(self):
        self.hook = lambda event: _thread.interrupt_main() if event == "started" else None
        with self.assertRaises(KeyboardInterrupt):
            self.invoke("cancel")
        self.assert_events("started", "interrupted")

    def test_inherited_stdout_does_not_hold_inference_open_after_child_exit(self):
        started_at = time.monotonic()
        try:
            self.assertEqual(self.invoke("inherited"), RESPONSE)
            self.assert_events("started", "unknown")
            self.assertLess(time.monotonic() - started_at, 3)
        finally:
            self.scratch.joinpath("release").touch()

    def test_authorization_covers_launch_and_releases_before_observed_turn(self):
        with shared.auto_database(self.ctx, write=True, create=True) as db:
            db.execute("INSERT INTO projects VALUES(?,?,?,?,?,?)",
                       ("shop", str(self.root), '"receive"', "[]", "[]", "p"))
            db.execute("INSERT INTO consolidation_projects VALUES('shop','active')")
        db_path = shared.auto_root(self.ctx) / "state.sqlite3"

        def assert_admitted():
            with contextlib.closing(sqlite3.connect(db_path, timeout=0)) as db:
                with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                    db.execute("BEGIN IMMEDIATE")

        revoked = []

        def revoke(event):
            if event == "started":
                with shared.auto_database(self.ctx, write=True) as db:
                    db.execute("DELETE FROM consolidation_projects")
                revoked.append(True)

        self.on_launch = assert_admitted
        self.hook = revoke
        self.assertEqual(self.invoke("revoke", stage="consolidate", generation="active"), RESPONSE)
        self.assertEqual(revoked, [True])
        self.assertIsNone(self.invoke("revoke", stage="consolidate", generation="active"))
        self.assertEqual(self.launches, 1)
        self.assert_events("started", "completed", stage="consolidate")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        fake_child(sys.argv[2], sys.argv[3:])
    else:
        unittest.main()

"""Run one real managed cycle with a disposable profile and synthetic CLI events.

Use --output NEW_DIRECTORY to keep the final registration and samples. Direct
the reader at NEW_DIRECTORY/profile and set LOCALAPPDATA (Windows) or
XDG_STATE_HOME (Linux) to NEW_DIRECTORY/state before starting the reader.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

SCRIPT = Path(__file__).resolve()
sys.path.insert(0, str(SCRIPT.parents[1]))
import codex_shared_onboard as app


PRIVATE = "fixture-secret-DO-NOT-PUBLISH"
COUNTS = dict(projects=1, indexed=2, pending_review=2, review_conflicts=1)


def capture(folder, samples, name, condition):
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        try:
            pair = {key: (folder / (key + ".json")).read_bytes() for key in ("provider", "status")}
        except PermissionError:
            # An atomic Windows replacement can briefly deny a concurrent open.
            time.sleep(0.03)
            continue
        status = json.loads(pair["status"])
        if condition(status, status["sources"]["shared"]):
            if name:
                target = samples / name
                target.mkdir()
                for key, data in pair.items():
                    (target / (key + ".json")).write_bytes(data)
            return status
        time.sleep(0.03)
    raise RuntimeError("Missing writer transition: " + (name or "pre-validation idle"))


def child(folder, baseline, hold, args):
    scratch = Path.cwd()
    root = scratch.parent.parent
    samples = root / "samples"
    assert "--json" in args and "--ephemeral" in args and "read-only" in args
    assert scratch == Path(os.environ["CODEX_SQLITE_HOME"])
    assert root / "profile" == Path(os.environ["CODEX_HOME"])
    output = Path(args[args.index("--output-last-message") + 1])
    assert output.parent == scratch
    request = json.load(sys.stdin)
    extract = "evidence" in request
    stage = "extract" if extract else "consolidate"
    if extract:
        capture(folder, samples, "01-running", lambda s, a: s["memory"] and a["state"] == "idle")
        time.sleep(baseline)
    print(json.dumps({"type": "turn.started", "item": PRIVATE}), flush=True)
    active = capture(folder, samples, "02-extract" if extract else "05-consolidate",
                     lambda s, a: a["state"] == stage)
    if extract:
        observed = active["sources"]["shared"]["observed_at_ms"]
        capture(folder, samples, "03-heartbeat",
                lambda s, a: a["state"] == stage and a["observed_at_ms"] > observed)
    time.sleep(hold)
    print(json.dumps({"type": "turn.completed", "usage": PRIVATE}), flush=True)
    previous = active["sources"]["shared"]["last"]
    capture(folder, samples, None, lambda s, a: a["state"] == "idle" and a["last"] == previous)
    result = {"candidates": []} if extract else {"groups": [
        dict(relation="single", source_ids=[row["id"]], summary="") for row in request["sources"]]}
    output.write_bytes(json.dumps(result).encode("utf-8"))


def seed(ctx, root):
    with app.auto_database(ctx, write=True, create=True) as db:
        db.execute("INSERT INTO projects VALUES('demo',?, '[]','[]','[]','fixture')", (str(root / "project"),))
        db.execute("INSERT INTO consolidation_projects VALUES('demo','fixture-group')")
        db.execute("INSERT INTO turns VALUES('demo','synthetic','turn',?,?,?,0,0)",
                   (time.time() - 1000, "synthetic request", "synthetic response"))
        for topic, body in (("first", "One"), ("second", "Two"), ("empty", "")):
            db.execute("INSERT INTO knowledge VALUES('demo',?,'example',1,?,?)",
                       (topic, app.notes_hash(body.encode()), body))
        for n, (state, reason) in enumerate((("review", "conflict"), ("review", ""), ("ready", "conflict"))):
            db.execute("INSERT INTO candidates VALUES(?,'demo','topic','fact','add','sample','[]','',?,?,?)",
                       (str(n), state, reason, time.time()))


def exercise(root: Path, baseline: float, hold: float) -> None:
    root = app.notes_safe_path(root.absolute())
    if any(p.name.lower() in (".codex", ".codex-shared") or app.path_exists_or_link(p / ".stfolder")
           for p in (root, *root.parents)):
        raise ValueError("Choose a new isolated directory outside the Codex and synced folders")
    root.mkdir(mode=0o700)
    profile, state, shared, prefix, samples, scratch = (
        root / n for n in ("profile", "state", "exchange", "prefix", "samples", "scratch"))
    for folder in (profile, state, shared, samples, scratch, root / "project"):
        folder.mkdir(mode=0o700)
    environment = {k: v for k, v in os.environ.items()
                   if k.upper() in {"SYSTEMROOT", "WINDIR", "COMSPEC", "PATH", "PATHEXT", "LANG", "LC_ALL"}}
    environment.update(HOME=str(root), USERPROFILE=str(root), LOCALAPPDATA=str(state),
                       APPDATA=str(root / "roaming"), XDG_STATE_HOME=str(state), CODEX_HOME=str(profile),
                       TMP=str(scratch), TEMP=str(scratch), TMPDIR=str(scratch))
    with contextlib.ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ, environment, clear=True))
        stack.enter_context(patch.object(tempfile, "tempdir", str(scratch)))
        stack.callback(os.chdir, Path.cwd())
        ctx = app.Context(profile, shared, True)
        folder = app.quest_folder(ctx, state)
        print("profile", profile, "\nstate", state, "\nfiles", folder, flush=True)
        original_run = subprocess.run

        def skip_doctor(command, *args, **kwargs):
            if isinstance(command, list) and command[-1] == "doctor":
                return subprocess.CompletedProcess([], 0, b"")
            return original_run(command, *args, **kwargs)

        with contextlib.redirect_stdout(io.StringIO()), patch.object(app.subprocess, "run", skip_doctor):
            code = app.main(["--codex-dir", str(profile), "--shared-dir", str(shared), "setup",
                             "--prefix", str(prefix), "--bin-dir", str(prefix / "bin"), "--no-path-update", "--apply"])
        if code or any(profile.iterdir()) or any(shared.iterdir()):
            raise RuntimeError("Isolated registration failed")
        capture(folder, samples, "00-installed", lambda s, a: s["daemon"] == "stopped")
        seed(ctx, root)
        service = app._daemon_service(prefix, create=True)
        request = app._daemon_new_request(ctx, service, "sync")
        os.environ[app.DAEMON_TOKEN_ENV] = request["token"]
        original = asyncio.BaseEventLoop.subprocess_exec
        launches = []

        async def synthetic(loop, factory, *command, **options):
            assert command[0] == sys.executable
            launches.append(1)
            return await original(loop, factory, sys.executable, "-I", "-B", "-u", "-X", "utf8", str(SCRIPT),
                                  "--child", str(folder), str(baseline), str(hold), *command[1:], **options)

        for name, value in (("_auto_workspace_roots", ()), ("_auto_absolute_paths", [Path(sys.executable).parent]),
                            ("_auto_codex_executable", sys.executable), ("_auto_scratch_root", scratch)):
            stack.enter_context(patch.object(app, name, return_value=value))
        stack.enter_context(patch.object(app, "auto_sync", return_value=False))
        stack.enter_context(patch.object(asyncio.BaseEventLoop, "subprocess_exec", synthetic))
        def capture_finished(stage, sample):
            original_stage = getattr(app, "auto_" + stage)

            def run(*args, **kwargs):
                original_stage(*args, **kwargs)
                capture(folder, samples, sample, lambda s, a: a["state"] == "idle" and a["last"]
                        and (a["last"]["activity"], a["last"]["result"]) == (stage, "ended"))

            stack.enter_context(patch.object(app, "auto_" + stage, run))

        capture_finished("extract", "04-ended")
        capture_finished("consolidate", "06-ended")
        original_cycle = app.auto_cycle

        def one_cycle(cycle, options):
            try:
                original_cycle(cycle, options)
            finally:
                (service / "request.json").unlink(missing_ok=True)

        stack.enter_context(patch.object(app, "auto_cycle", one_cycle))
        app._daemon_run(ctx, service, "sync", login=False)
        capture(folder, samples, "07-stopped", lambda s, a: s["daemon"] == "stopped")
        records = sorted(samples.glob("*/status.json"))
        snapshots = [json.loads(p.read_bytes()) for p in records]
        assert len(launches) == 2 and len(snapshots) == 8
        assert not json.loads((service / "process.json").read_bytes())["error"]
        assert len({s["installation_id"] for s in snapshots}) == 1
        assert all(a["revision"] < b["revision"] for a, b in zip(snapshots, snapshots[1:]))
        memory = snapshots[1]["memory"]
        assert memory == dict(COUNTS, observed_at_ms=memory["observed_at_ms"])
        assert all(s["memory"] == memory for s in snapshots[1:5])
        refreshed = snapshots[5]["memory"]
        assert refreshed == dict(COUNTS, observed_at_ms=refreshed["observed_at_ms"])
        assert refreshed["observed_at_ms"] > memory["observed_at_ms"]
        assert snapshots[6]["memory"] == refreshed
        assert snapshots[2]["sources"]["shared"]["since_ms"] == snapshots[3]["sources"]["shared"]["since_ms"]
        assert snapshots[-1]["sources"]["shared"]["last"]["result"] == "ended"
        assert not snapshots[-1]["memory"] and not (profile / "sessions").exists()
        assert not any(shared.iterdir())
        for path in [*samples.glob("*/*.json"), service / "worker.log"]:
            data = path.read_text("utf-8")
            assert PRIVATE not in data and request["token"] not in data
            if path.suffix == ".json":
                assert json.dumps(str(root))[1:-1] not in data and set(json.loads(data).get("sources", {"shared": None})) == {"shared"}
        print("PASS", " ".join(f"{p.parent.name}@{s['revision']}" for p, s in zip(records, snapshots)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="new directory with an existing parent")
    parser.add_argument("--baseline-seconds", type=float, default=0.2)
    parser.add_argument("--hold-seconds", type=float, default=0.2, help="extra time for each observed turn")
    args = parser.parse_args()
    if not all(0 <= x <= 60 for x in (args.baseline_seconds, args.hold_seconds)):
        parser.error("use durations from 0 to 60 seconds")
    with contextlib.ExitStack() as stack:
        root = args.output or Path(stack.enter_context(tempfile.TemporaryDirectory())) / "fixture"
        exercise(root, args.baseline_seconds, args.hold_seconds)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        child(Path(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5:])
    else:
        main()

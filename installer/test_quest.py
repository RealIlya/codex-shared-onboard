"""Exercise the local Shared publisher with isolated profiles and no model access."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import codex_shared_onboard as app


class PublisherTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="shared-quest-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir()
        self.state = self.home / "state"
        self.profile = self.home / "private profile"
        self.shared = self.home / "shared"
        self.profile.mkdir()
        self.shared.mkdir()
        self.ctx = app.Context(self.profile, self.shared, True)
        env = patch.dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                         CODEX_HOME=str(self.home / "wrong"), LOCALAPPDATA=str(self.state),
                         XDG_STATE_HOME=str(self.state), APPDATA=str(self.home / "roaming"))
        env.start()
        self.addCleanup(env.stop)
        key = hashlib.sha256(os.path.normcase(str(self.profile)).encode()).hexdigest()
        self.folder = self.state / ("CodexShared" if os.name == "nt" else "codex-shared") / "integrations/quest" / key
        self.provider = self.folder / "provider.json"
        self.status = self.folder / "status.json"

    def cli(self, *flags, prefix="app", fail=False):
        args = ["--codex-dir", str(self.profile), "--shared-dir", str(self.shared),
                flags[0], "--prefix", str(self.root / prefix), *flags[1:]]
        if flags[0] == "setup":
            args.extend(["--bin-dir", str(self.root / prefix / "bin"), "--no-path-update"])
        buf = io.StringIO()
        run = app.subprocess.run

        def skip_doctor(command, *args, **kwargs):
            if isinstance(command, list) and command[-1] == "doctor":
                return app.subprocess.CompletedProcess([], 0, b"")
            return run(command, *args, **kwargs)

        with contextlib.redirect_stdout(buf), patch.object(app.subprocess, "run", skip_doctor):
            code = app.main(args)
        self.assertEqual(code, int(fail), buf.getvalue())
        return buf.getvalue()

    def pair(self):
        return json.loads(self.provider.read_bytes()), json.loads(self.status.read_bytes())

    def test_lifecycle(self):
        self.cli("setup")
        self.assertFalse(self.folder.exists())
        self.cli("setup", "--apply")
        provider, initial = self.pair()
        self.assertEqual(provider["capabilities"], ["shared"])
        self.assertEqual(initial["installation_id"], provider["installation_id"])
        self.assertEqual(initial["daemon"], "stopped")
        self.assertIsNone(initial["memory"])
        self.assertEqual(list(self.profile.iterdir()), [])
        self.assertEqual(list(self.shared.iterdir()), [])
        self.cli("setup", "--mode", "update")
        self.cli("uninstall")
        self.assertEqual(self.pair(), (provider, initial))
        original = app.setup_integrations

        def fail_activation(ctx, args):
            if ctx.apply:
                raise ValueError("synthetic rollback")
            original(ctx, args)

        with patch.object(app, "setup_integrations", fail_activation):
            self.cli("setup", "--mode", "update", "--apply", fail=True)
        self.assertEqual(self.pair(), (provider, initial))
        self.cli("setup", "--apply", prefix="other")
        self.assertEqual(self.pair(), (provider, initial))
        self.cli("uninstall", "--apply", prefix="other")
        self.assertEqual(self.pair(), (provider, initial))
        with patch.dict(os.environ, LOCALAPPDATA=str(self.root / "changed"), XDG_STATE_HOME=str(self.root / "changed")):
            self.cli("setup", "--mode", "update", "--apply")
            self.assertEqual(self.pair()[0], provider)
            self.assertGreater(self.pair()[1]["revision"], initial["revision"])
            self.cli("uninstall", "--apply")
        self.assertFalse(self.provider.exists() or self.status.exists())
        self.cli("setup", "--apply")
        self.assertNotEqual(self.pair()[0]["installation_id"], provider["installation_id"])

    def test_owner_fencing_and_interrupted_write(self):
        self.cli("setup", "--apply")
        record = app.setup_record(self.root / "app")
        old = app.QuestRegistration(self.ctx, record)
        old.mutate("start", app.quest_initial("running"))
        self.cli("setup", "--mode", "update", "--apply")
        upgraded = self.pair()
        with self.assertRaises(ValueError):
            old.mutate("refresh", app.quest_initial("running"))
        self.assertEqual(upgraded, self.pair())
        current = app.QuestRegistration(self.ctx, record)
        write = current._write

        def interrupted(path, *args):
            if path == self.status:
                raise OSError("interrupted")
            write(path, *args)

        with patch.object(current, "_write", side_effect=interrupted), self.assertRaises(OSError):
            current.mutate("start", app.quest_initial("running"))
        self.assertEqual(upgraded, self.pair())
        current.mutate("start", app.quest_initial("running"))
        self.assertGreaterEqual(self.pair()[1]["revision"], upgraded[1]["revision"] + 2)
        self.status.unlink()
        fresh = app.QuestRegistration(self.ctx, record)
        fresh.mutate("start", app.quest_initial("running"))
        baseline = self.pair()
        with self.assertRaises(ValueError):
            current.mutate("stop", app.quest_initial("stopped"))
        self.assertEqual(baseline, self.pair())
        self.assertEqual(baseline[0], upgraded[0])

    def test_uninstall_rollback_and_interruption(self):
        self.cli("setup", "--apply")
        receipt = self.root / "app" / app.SETUP_RECORD
        private = self.folder / ".publisher.json"
        original = self.pair()
        owner = receipt.read_bytes(), private.read_bytes()
        unlink = Path.unlink

        def blocked(path, *args, **kwargs):
            if path == self.status:
                raise PermissionError("test sharing violation")
            return unlink(path, *args, **kwargs)

        with patch.object(Path, "unlink", blocked):
            self.cli("uninstall", "--apply", fail=True)
        self.assertEqual((receipt.read_bytes(), private.read_bytes()), owner)
        self.assertEqual(self.pair(), original)
        with app.memory_file_lock(self.folder / ".lock", "test"):
            self.cli("uninstall", "--apply", fail=True)
        self.assertEqual(self.pair(), original)
        self.assertEqual(receipt.read_bytes(), owner[0])

        def interrupt(path, *args, **kwargs):
            if path == private:
                raise SystemExit(22)
            return unlink(path, *args, **kwargs)

        with patch.object(Path, "unlink", interrupt), self.assertRaises(SystemExit):
            self.cli("uninstall", "--apply")
        self.assertFalse(self.provider.exists() or self.status.exists())
        self.assertEqual((receipt.read_bytes(), private.read_bytes()), owner)
        self.cli("uninstall", "--apply")
        self.assertFalse(receipt.exists() or private.exists())
        self.cli("setup", "--apply")
        self.assertNotEqual(self.pair()[0]["installation_id"], original[0]["installation_id"])

    def test_interrupted_first_publication(self):
        replace = os.replace

        def interrupt(source, target, *args, **kwargs):
            replace(source, target, *args, **kwargs)
            if target == self.status:
                raise SystemExit(23)

        with patch.object(os, "replace", interrupt), self.assertRaises(SystemExit):
            self.cli("setup", "--apply")
        self.assertFalse(self.provider.exists())
        self.assertEqual(self.status.stat().st_nlink, 1)
        original = json.loads(self.status.read_bytes())
        self.cli("setup", "--mode", "update", "--apply")
        provider, recovered = self.pair()
        self.assertEqual(provider["installation_id"], original["installation_id"])
        self.assertGreater(recovered["revision"], original["revision"])

    def test_clock_and_signal_loss(self):
        self.cli("setup", "--apply")
        record = app.setup_record(self.root / "app")
        activity = app.QuestActivity(app.QuestRegistration(self.ctx, record))
        activity.turn("archive", "started")
        self.assertEqual(activity.source["state"], "idle")
        activity.turn("extract", "started")
        start = activity.source["since_ms"]
        activity.turn("extract", "completed")
        self.assertEqual(activity.source["state"], "idle")
        self.assertIsNone(activity.source["last"])
        end = activity.source["since_ms"]
        activity.turn("extract", "ended")
        self.assertEqual(activity.source["since_ms"], end)
        self.assertEqual(activity.source["last"]["ended_ms"], end)
        self.assertEqual(activity.source["last"]["started_ms"], start)
        self.assertEqual(activity.source["last"]["result"], "ended")
        activity.turn("consolidate", "started")
        activity.turn("consolidate", "unknown")
        unknown = activity.source.copy()
        activity.turn("consolidate", "heartbeat")
        activity.turn("consolidate", "ended")
        activity.turn("consolidate", "failed")
        self.assertEqual(activity.source, unknown)
        self.assertEqual(unknown["state"], "unknown")
        self.assertEqual(unknown["last"]["activity"], "extract")
        activity.turn("extract", "started")
        with patch.object(app.time, "time_ns", return_value=1):
            activity.turn("extract", "heartbeat")
            self.assertEqual(activity.source["state"], "unknown")
            self.assertIsNone(activity.source["last"])

    def test_quiet_refresh_does_not_renew_counts_or_turn(self):
        self.cli("setup", "--apply")

        def newer(previous, predicate):
            deadline = time.monotonic() + 6
            while time.monotonic() < deadline:
                status = self.pair()[1]
                if status["revision"] > previous["revision"] and predicate(status):
                    return status
                time.sleep(0.02)
            self.fail("Missing expected publication")

        with patch.object(app, "DAEMON_INTERVAL", 0.05), app.quest_worker(self.ctx, self.root / "app") as worker:
            baseline = self.pair()[1]
            self.assertEqual(baseline["daemon"], "running")
            self.assertIsNone(baseline["memory"])
            with app.auto_database(self.ctx, write=True, create=True) as db:
                worker.sample(db)
            initial = newer(baseline, lambda s: s["memory"] is not None)
            self.assertEqual(initial["memory"]["pending_review"], 0)
            worker.turn("extract", "started")
            active = newer(initial, lambda s: s["sources"]["shared"]["state"] == "extract")
            again = newer(active, lambda s: True)
            self.assertEqual(active["sources"], again["sources"])
            self.assertEqual(initial["memory"], again["memory"])
            worker.turn("extract", "failed")
            ended = newer(again, lambda s: s["sources"]["shared"]["state"] == "idle")
            self.assertEqual(ended["sources"]["shared"]["last"]["result"], "failed")
            with contextlib.closing(sqlite3.connect(":memory:")) as missing:
                worker.sample(missing)
            newer(ended, lambda s: s["memory"] is None)
        final = self.pair()[1]
        self.assertEqual(final["daemon"], "stopped")
        self.assertGreater(final["revision"], ended["revision"])
        self.assertEqual(final["sources"]["shared"]["last"], ended["sources"]["shared"]["last"])

    def test_cycle_resamples_review_after_extraction(self):
        self.cli("setup", "--apply")
        record = app.setup_record(self.root / "app")
        worker = app.QuestActivity(app.QuestRegistration(self.ctx, record))
        self.ctx.quest_sample = worker.sample
        with app.auto_database(self.ctx, write=True, create=True) as db:
            db.execute("INSERT INTO projects VALUES('demo',?, '[]','[]','[]','fixture')", (str(self.root / "project"),))

        def extract(*args):
            self.assertEqual(worker.memory["pending_review"], 0)
            with app.auto_database(self.ctx, write=True) as db:
                for i, reason in enumerate(("conflict", "review")):
                    db.execute("INSERT INTO candidates VALUES(?,'demo','example','fact','add','sample','[]','',"
                               "'review',?,0)", (str(i), reason))

        options = app.argparse.Namespace(memories_command="daemon", idle_seconds=600, model_home=None, native=False)
        with patch.object(app, "auto_extract", extract), patch.object(app, "auto_sync", return_value=False):
            app.auto_cycle(self.ctx, options)
        self.assertEqual(worker.memory["pending_review"], 2)
        self.assertEqual(worker.memory["review_conflicts"], 1)

    def test_link_ancestor(self):
        target = self.root / "target"
        target.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(app.create_directory_link(self.ctx, self.state, target))
        self.cli("setup", "--apply")
        self.assertFalse(list(target.iterdir()))

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux mount metadata")
    def test_network_and_public_storage(self):
        mount = b"1 2 3:4 / /mnt/remote\\040state rw - cifs example rw"
        with patch.object(Path, "read_bytes", return_value=mount):
            with self.assertRaises(ValueError):
                app.quest_folder(self.ctx, Path("/mnt/remote state"))
        self.folder.mkdir(parents=True)
        self.folder.chmod(0o755)
        self.cli("setup", "--apply")
        self.assertFalse(self.provider.exists())
        self.assertEqual(self.folder.stat().st_mode & 0o777, 0o755)

    @unittest.skipUnless(os.name == "nt", "Windows user ACL")
    def test_private_windows_leaf_and_remote_drive(self):
        import ctypes

        with patch.object(ctypes.windll.kernel32, "GetDriveTypeW", return_value=4):
            self.cli("setup", "--apply")
            self.assertFalse(self.folder.exists())
        self.cli("uninstall", "--apply")
        self.cli("setup", "--apply")
        app.quest_private_directory(self.folder)
        self.assertTrue(self.provider.is_file())
        with self.assertRaises(ValueError):
            app.quest_private_directory(self.folder.parent)

    def test_protected_state(self):
        for state in (self.profile, self.shared, self.state):
            with self.subTest(state=state):
                if state == self.state:
                    (self.state / ".stfolder").mkdir(parents=True)
                with patch.dict(os.environ, LOCALAPPDATA=str(state), XDG_STATE_HOME=str(state)):
                    self.cli("setup", "--apply")
                    self.assertFalse(list(state.rglob("provider.json")))
                    self.cli("uninstall", "--apply")

    def test_foreign_and_linked_files(self):
        app.quest_private_directory(self.folder, create=True)
        self.provider.write_bytes(b"foreign")
        self.cli("setup", "--apply")
        self.assertFalse(self.status.exists())
        self.cli("uninstall", "--apply")
        self.assertEqual(self.provider.read_bytes(), b"foreign")
        self.provider.unlink()
        self.cli("setup", "--apply")
        sentinel = self.root / "user data"
        sentinel.write_bytes(b"private")
        self.status.unlink()
        os.link(sentinel, self.status)
        self.cli("setup", "--mode", "update", "--apply")
        self.cli("uninstall", "--apply")
        self.assertTrue(self.status.samefile(sentinel))
        self.assertEqual(sentinel.read_bytes(), b"private")


if __name__ == "__main__":
    unittest.main()

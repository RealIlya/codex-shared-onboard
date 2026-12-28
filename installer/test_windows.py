"""Smoke-test a Windows installer in a disposable profile."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time


APP_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{74E267EE-C170-4BF4-9896-B332F2312852}_is1"
SILENT = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/TESTPROFILE=1"]


def user_path() -> tuple[str, int] | None:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            return winreg.QueryValueEx(key, "Path")
    except FileNotFoundError:
        return None


def installer_registration() -> tuple[str, ...] | None:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APP_KEY, access=winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            return tuple(str(winreg.EnumValue(key, index)) for index in range(winreg.QueryInfoKey(key)[1]))
    except FileNotFoundError:
        return None


def run(
    command: list[str], *,
    env: dict[str, str], cwd: Path, failure: bool = False, log: Path | None = None
) -> str:
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    result = subprocess.run(
        command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True,
        timeout=120, startupinfo=startup, encoding="utf-8", errors="replace",
    )
    if (result.returncode != 0) != failure:
        log_tail = ""
        if log is not None and log.is_file():
            log_tail = log.read_text(encoding="utf-8-sig", errors="replace")[-6000:]
        raise AssertionError(
            f"Unexpected exit {result.returncode} for {command!r}\n"
            f"{result.stdout}\n{result.stderr}\n{log_tail}"
        )
    return result.stdout


def fixture_env(root: Path) -> tuple[dict[str, str], Path, Path]:
    home, temporary = root / "Profile Ё", root / "temp"
    local, roaming = home / "AppData" / "Local", home / "AppData" / "Roaming"
    codex, shared = home / ".codex", home / ".codex-shared"
    for directory in (temporary, local, roaming, codex, shared):
        directory.mkdir(parents=True)
    env = os.environ.copy()
    env.pop("CODEX_SQLITE_HOME", None)
    env.update(
        HOME=str(home), USERPROFILE=str(home), LOCALAPPDATA=str(local), APPDATA=str(roaming),
        TMP=str(temporary), TEMP=str(temporary), CODEX_HOME=str(codex), CODEX_SHARED_UI_LANGUAGE="en",
    )
    return env, codex, shared


def await_removed(paths: tuple[Path, ...], temporary: Path) -> None:
    # Inno's last helper can still be removing its executable when the launcher exits.
    deadline = time.monotonic() + 8
    while True:
        remaining = [path for path in paths if path.exists()]
        if not remaining and not list(temporary.glob("is-*-uninstall.tmp")):
            return
        if time.monotonic() >= deadline:
            assert not remaining, f"Uninstall left files behind: {remaining}"
            return
        time.sleep(0.05)


def short_alias(directory: Path) -> Path:
    """Use a real 8.3 alias when the test volume provides one."""
    import ctypes

    buffer = ctypes.create_unicode_buffer(32768)
    length = ctypes.windll.kernel32.GetShortPathNameW(str(directory), buffer, len(buffer))
    if not length:
        raise ctypes.WinError()
    assert length < len(buffer)
    alias = Path(buffer.value)
    assert alias.samefile(directory)
    if alias == directory:
        print("No distinct 8.3 name on this volume. Running the long-path checks only.")
    else:
        print("Testing a short install path and a long update path.")
    return alias


def expected_setup_language() -> str:
    import ctypes

    get_ui_language = ctypes.windll.kernel32.GetUserDefaultUILanguage
    get_ui_language.restype = ctypes.c_ushort
    # Windows LANGID stores the primary language in the low ten bits.
    return "russian" if get_ui_language() & 0x03FF == 0x19 else "english"


def exercise(installer: Path, root: Path, version: str) -> None:
    env, codex, shared = fixture_env(root)
    prefix = root / "Codex Shared Ё"
    key = hashlib.sha256(os.path.normcase(str(codex.resolve())).encode("utf-8")).hexdigest()
    quest = Path(env["LOCALAPPDATA"]) / "CodexShared" / "integrations" / "quest" / key
    provider_file, status_file = quest / "provider.json", quest / "status.json"

    def setup_command(parent: Path, language: str | None = "english") -> list[str]:
        command = [str(installer), *SILENT, f"/DIR={parent / prefix.name}",
                   f"/CODEXDIR={parent / codex.relative_to(root)}", f"/SHAREDDIR={parent / shared.relative_to(root)}"]
        if language is not None:
            command.append(f"/LANG={language}")
        return command

    setup = setup_command(root)
    uninstaller = prefix / "unins000.exe"
    uninstall = [str(uninstaller), *SILENT]
    script = prefix / "app" / "codex_shared_onboard.py"
    launcher = prefix / "bin" / "codex-shared.cmd"
    onboarding = prefix / "bin" / "codex-shared-onboard.cmd"
    marker = prefix / "install.json"
    existing = {codex / "codex-data.txt": b"local profile", shared / "shared-data.txt": b"shared data"}
    for path, data in existing.items():
        path.write_bytes(data)

    def installed(command: list[str], name: str, *, failure: bool = False, inherited_language: str = "en") -> str:
        log = root / f"{name}.log"
        process_env = dict(env, CODEX_SHARED_UI_LANGUAGE=inherited_language)
        run([*command, f"/LOG={log}"], env=process_env, cwd=root, failure=failure, log=log)
        return log.read_text(encoding="utf-8-sig")

    localized_refusal = {
        "english": ("Review the installation plan", "No managed installation here."),
        "russian": ("План установки", "Установка Codex Shared не найдена"),
    }
    for language in (None, "english", "russian"):
        expected_language = language or expected_setup_language()
        log = installed([*setup_command(root, language), "/UPDATEONLY=1"],
                        f"missing-update-target-{language or 'automatic'}", failure=True,
                        inherited_language="en" if expected_language == "russian" else "ru")
        heading, backend_error = localized_refusal[expected_language]
        assert heading in log and backend_error in log, log
        assert not marker.exists() and not uninstaller.exists(), "An update recreated a removed installation."
        assert not provider_file.exists() and not status_file.exists(), "Refused setup registered with Quest."
    # The prefix does not exist yet. Only its parent can have an 8.3 name.
    short_root = short_alias(root)
    setup_started_ms = time.time_ns() // 1_000_000
    fresh = installed(setup_command(short_root), "connect")
    record = json.loads(marker.read_text(encoding="utf-8"))
    python = Path(record["python"])
    for key, path in (("prefix", prefix), ("bin_dir", prefix / "bin"), ("codex_dir", codex), ("shared_dir", shared)):
        assert Path(record[key]) == path, f"Unexpected {key} in installation receipt"
    assert python.parent.parent == prefix / "runtime" and re.fullmatch(r"python-[a-f0-9]{16}", python.parent.name)
    assert "mode=connect" in fresh and "preview-runtime\\python.exe" in fresh, fresh
    assert all(path.is_file() for path in (python, script, launcher, onboarding, marker, uninstaller))
    assert "Local diagnostics" in fresh, "The installed doctor did not report."
    assert record["installer"] and record["path"] == "none"
    expected = f"codex-shared-onboard {version}"
    output = run([str(python), "-I", "-B", "-X", "utf8", str(script), "--version"], env=env, cwd=root)
    assert output.strip() == expected, output
    cmd = env.get("COMSPEC") or str(Path(env["SYSTEMROOT"]) / "System32" / "cmd.exe")
    output = run([cmd, "/d", "/c", "call", str(launcher), "--version"], env=env, cwd=root)
    assert output.strip() == f"codex-shared {version}", output
    exercise_rules(python, script, root / "rules", env)
    assert set(codex.iterdir()) == {codex / "codex-data.txt"}
    assert set(shared.iterdir()) == {shared / "shared-data.txt"}

    provider = json.loads(provider_file.read_text(encoding="utf-8"))
    installation_id = provider["installation_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", installation_id)
    assert provider == {"schema_version": 1, "installation_id": installation_id, "capabilities": ["shared"]}

    def quest_status(daemon: str, previous_revision: int = 0) -> dict:
        assert json.loads(provider_file.read_text(encoding="utf-8")) == provider
        status = json.loads(status_file.read_text(encoding="utf-8"))
        assert status["schema_version"] == 1 and status["installation_id"] == installation_id
        assert type(status["revision"]) is int and status["revision"] > previous_revision, status
        assert status["daemon"] == daemon and set(status["sources"]) == {"shared"}, status
        source = status["sources"]["shared"]
        assert source["state"] in {"idle", "unknown", "error"} and source["last"] is None, status
        return status

    fresh_status = quest_status("stopped")
    assert fresh_status["memory"] is None, fresh_status
    assert setup_started_ms <= fresh_status["written_at_ms"] <= time.time_ns() // 1_000_000 + 2_000
    initial_pair = (provider_file.read_bytes(), status_file.read_bytes())
    preview_profile = root / "Preview Profile"
    preview_key = hashlib.sha256(os.path.normcase(str(preview_profile.resolve())).encode("utf-8")).hexdigest()
    preview_quest = quest.with_name(preview_key)
    run([str(python), "-I", "-B", "-X", "utf8", str(script), "--codex-dir", str(preview_profile),
         "--shared-dir", str(shared), "setup", "--mode", "connect", "--prefix", str(root / "preview install"),
         "--no-path-update"], env=env, cwd=root)
    assert not (preview_quest / "provider.json").exists() and not (preview_quest / "status.json").exists(), (
        "Fresh setup preview registered with Quest."
    )
    run([str(python), "-I", "-B", "-X", "utf8", str(script), "setup", "--mode", "update", "--no-path-update"],
        env=env, cwd=root)
    assert (provider_file.read_bytes(), status_file.read_bytes()) == initial_pair, "Setup preview rewrote the pair."

    def rejected(target: Path, error: str, *options: str, profile: Path = codex) -> None:
        output = run([sys.executable, "-I", "-B", "-X", "utf8", str(script),
                      "--codex-dir", str(profile), "--shared-dir", str(shared),
                      "setup", "--prefix", str(target), "--no-path-update", *options],
                     env=env, cwd=root, failure=True)
        assert error in output, output

    short_prefix = short_root / prefix.name
    rejected(short_prefix, "installed runtime", "--from-installer", python.parent.name, "--apply")
    rejected(short_prefix, "bound to different Codex or shared directories", profile=root / "other-profile")
    rejected(short_prefix, "cannot move the command directory", "--bin-dir", str(root / "other-bin"))
    short_codex = short_root / codex.relative_to(root)
    rejected(short_codex / "app", "must not overlap")
    rejected(root / "other-app", "Project and Codex/shared directories must not overlap",
             "--project", "fixture", "--root", str(short_codex))
    run([cmd, "/d", "/c", "mklink", "/J", "junction", "temp"], env=env, cwd=root)
    try:
        rejected(root / "junction" / "app", "links/junctions")
    finally:
        (root / "junction").rmdir()

    # Older receipts can use short names. Their exact strings identify the
    # existing launchers, PATH entry and daemon, even during a long-name update.
    keys = ("prefix", "python", "bin_dir", "codex_dir", "shared_dir")
    legacy = {key: str(short_root / Path(record[key]).relative_to(root)) for key in keys}
    marker.write_text(json.dumps({**record, **legacy}), encoding="utf-8")

    # Use an empty profile so the real worker never has model work to do.
    def daemon(action: str) -> str:
        return run([str(python), "-I", "-B", "-X", "utf8", str(script),
                    "daemon", action, "--apply"], env=env, cwd=root)

    process = prefix / "service" / "process.json"
    launcher_bytes = launcher.read_bytes()
    try:
        daemon("start")
        running_status = quest_status("running", fresh_status["revision"])
        token = json.loads(process.read_bytes())["token"]
        launcher.unlink()
        update = installed(setup, "update")
        assert "mode=update" in update and launcher.read_bytes() == launcher_bytes
        updated = json.loads(marker.read_text(encoding="utf-8"))
        assert all(updated[key] == legacy[key] for key in keys), "Update changed existing path bindings"
        new_worker = json.loads(process.read_bytes())
        assert new_worker["token"] != token and new_worker["phase"] == "running"
        restarted_status = quest_status("running", running_status["revision"])
    finally:
        daemon("stop")
    quest_status("stopped", restarted_status["revision"])

    stopped_pair = (provider_file.read_bytes(), status_file.read_bytes())
    run([str(python), "-I", "-B", "-X", "utf8", str(script), "uninstall"], env=env, cwd=root)
    assert (provider_file.read_bytes(), status_file.read_bytes()) == stopped_pair, "Uninstall preview rewrote the pair."

    script_bytes = script.read_bytes()
    for edited_path, original, changed in (
        (launcher, launcher_bytes, b"@echo off\r\necho user launcher\r\n"),
        (script, script_bytes, script_bytes + b"\n# changed by user\n"),
    ):
        edited_path.write_bytes(changed)
        try:
            installed(setup, f"update-refusal-{edited_path.suffix[1:]}", failure=True)
            assert (provider_file.read_bytes(), status_file.read_bytes()) == stopped_pair, "Update rewrote the pair."
            installed(uninstall, f"uninstall-refusal-{edited_path.suffix[1:]}", failure=True)
            assert (provider_file.read_bytes(), status_file.read_bytes()) == stopped_pair, "Uninstall rewrote the pair."
            assert edited_path.read_bytes() == changed, f"Installer changed {edited_path}"
            assert python.is_file() and launcher.is_file() and marker.is_file() and uninstaller.is_file()
        finally:
            edited_path.write_bytes(original)

    assert not (codex / "hooks.json").exists()
    existing[prefix / "user-owned.txt"] = b"unmanaged installation neighbor"
    (prefix / "user-owned.txt").write_bytes(existing[prefix / "user-owned.txt"])
    existing[quest / "user-owned.txt"] = b"unmanaged registration neighbor"
    (quest / "user-owned.txt").write_bytes(existing[quest / "user-owned.txt"])
    # A failed update can leave the prior app and receipt beside a newer Inno uninstaller.
    previous_script = script_bytes.replace(b"\r\n", b"\n") + b"\n# previously installed build\n"
    script.write_bytes(previous_script)
    record = json.loads(marker.read_text(encoding="utf-8"))
    record["script_sha256"] = hashlib.sha256(previous_script).hexdigest()
    marker.write_text(json.dumps(record), encoding="utf-8")
    other_state_root = root / "other local state"
    other_state_root.mkdir()
    env["LOCALAPPDATA"] = str(other_state_root)
    installed(uninstall, "uninstall")
    await_removed((python, script, launcher, onboarding, marker, uninstaller, provider_file, status_file),
                  Path(env["TEMP"]))
    for path, data in existing.items():
        assert path.read_bytes() == data, f"Existing file changed: {path}"


def exercise_rules(python: Path, script: Path, root: Path, env: dict[str, str]) -> None:
    """Check the packaged TOML reader and a real protected file outside the managed profile."""
    import ctypes
    from ctypes import wintypes

    first, second, exchange = (root / part for part in ("source", "destination", "exchange"))
    exchange.mkdir(parents=True)
    role = "agents/deep_reviewer.toml"
    for folder, mode, text in ((first, "workspace-write", "Review."), (second, "read-only", "Old.")):
        (folder / "agents").mkdir(parents=True)
        (folder / role).write_bytes(f'sandbox_mode="{mode}"\ndeveloper_instructions="{text}"\n'.encode())

    def invoke(folder: Path, *args: str) -> dict:
        result = json.loads(run([str(python), "-I", "-B", "-X", "utf8", str(script),
                                 "--codex-dir", str(folder), "--shared-dir", str(exchange),
                                 "manage", "rules", *args, "--json"], env=env, cwd=root))
        assert result["ok"] and result["schema"] == 1
        return result

    api = ctypes.windll.advapi32
    target = str(second / role)
    acl = ctypes.c_void_p()
    if not api.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            "D:P(A;;FA;;;OW)(A;;FA;;;SY)", 1, ctypes.byref(acl), None):
        raise ctypes.WinError()
    try:
        if not api.SetFileSecurityW(target, 0x80000004, acl):
            raise ctypes.WinError()
    finally:
        ctypes.windll.kernel32.LocalFree(acl)

    def permissions() -> str:
        data, length = ctypes.create_string_buffer(4096), wintypes.DWORD()
        if not api.GetFileSecurityW(target, 4, data, len(data), ctypes.byref(length)):
            raise ctypes.WinError()
        value = ctypes.c_wchar_p()
        if not api.ConvertSecurityDescriptorToStringSecurityDescriptorW(data, 1, 4, ctypes.byref(value), None):
            raise ctypes.WinError()
        try:
            # ReplaceFileW may mark the protected ACL auto-inherited. Require
            # the same protection flag and exactly the same access entries.
            return value.value.replace("D:PAI(", "D:P(")
        finally:
            ctypes.windll.kernel32.LocalFree(value)

    original = permissions()
    assert original == "D:P(A;;FA;;;OW)(A;;FA;;;SY)"
    revision = invoke(first, "preview", "--file", role)["revision"]
    invoke(first, "publish", "--file", role, "--if-match", revision, "--apply")
    peer, = invoke(second, "list")["peers"]
    preview = invoke(second, "preview", "--file", role, "--peer", peer)
    assert preview["remote"] == "Review."
    invoke(second, "resolve", "--file", role, "--peer", peer, "--if-match", preview["revision"],
           "--choose", "peer", "--apply")
    assert (second / role).read_bytes() == b'sandbox_mode="read-only"\ndeveloper_instructions="Review."\n'
    assert permissions() == original, "Instruction replacement changed the local DACL"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", required=True, type=Path)
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("Run the Windows installer smoke test on Windows.")
    installer = args.installer.resolve(strict=True)
    match = re.fullmatch(r"CodexShared-Setup-(\d+\.\d+\.\d+)\.exe", installer.name, re.IGNORECASE)
    if not match:
        parser.error("Expected a CodexShared-Setup-X.Y.Z.exe artifact.")

    before = user_path(), installer_registration()
    with tempfile.TemporaryDirectory(prefix="codex-shared-test-", ignore_cleanup_errors=True) as folder:
        exercise(installer, Path(folder).resolve(strict=True), match[1])
    assert (user_path(), installer_registration()) == before, "Test mode changed the user registry."
    print("Windows installer smoke test passed.")


if __name__ == "__main__":
    main()

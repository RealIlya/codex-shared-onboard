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
        TMP=str(temporary), TEMP=str(temporary), CODEX_HOME=str(codex),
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


def exercise(installer: Path, root: Path, version: str) -> None:
    env, codex, shared = fixture_env(root)
    prefix = root / "Codex Shared Ё"

    def setup_command(parent: Path) -> list[str]:
        return [str(installer), *SILENT, "/LANG=english", f"/DIR={parent / prefix.name}",
                f"/CODEXDIR={parent / codex.relative_to(root)}", f"/SHAREDDIR={parent / shared.relative_to(root)}"]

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

    def installed(command: list[str], name: str, *, failure: bool = False) -> str:
        log = root / f"{name}.log"
        run([*command, f"/LOG={log}"], env=env, cwd=root, failure=failure, log=log)
        return log.read_text(encoding="utf-8-sig")

    installed([*setup, "/UPDATEONLY=1"], "missing-update-target", failure=True)
    assert not marker.exists() and not uninstaller.exists(), "An update recreated a removed installation."
    # The prefix does not exist yet. Only its parent can have an 8.3 name.
    short_root = short_alias(root)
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
    assert set(codex.iterdir()) == {codex / "codex-data.txt"}
    assert set(shared.iterdir()) == {shared / "shared-data.txt"}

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
        token = json.loads(process.read_bytes())["token"]
        launcher.unlink()
        update = installed(setup, "update")
        assert "mode=update" in update and launcher.read_bytes() == launcher_bytes
        updated = json.loads(marker.read_text(encoding="utf-8"))
        assert all(updated[key] == legacy[key] for key in keys), "Update changed existing path bindings"
        new_worker = json.loads(process.read_bytes())
        assert new_worker["token"] != token and new_worker["phase"] == "running"
    finally:
        daemon("stop")

    script_bytes = script.read_bytes()
    for edited_path, original, changed in (
        (launcher, launcher_bytes, b"@echo off\r\necho user launcher\r\n"),
        (script, script_bytes, script_bytes + b"\n# changed by user\n"),
    ):
        edited_path.write_bytes(changed)
        try:
            installed(setup, f"update-refusal-{edited_path.suffix[1:]}", failure=True)
            installed(uninstall, f"uninstall-refusal-{edited_path.suffix[1:]}", failure=True)
            assert edited_path.read_bytes() == changed, f"Installer changed {edited_path}"
            assert python.is_file() and launcher.is_file() and marker.is_file() and uninstaller.is_file()
        finally:
            edited_path.write_bytes(original)

    assert not (codex / "hooks.json").exists()
    existing[prefix / "user-owned.txt"] = b"unmanaged installation neighbor"
    (prefix / "user-owned.txt").write_bytes(existing[prefix / "user-owned.txt"])
    # A failed update can leave the prior app and receipt beside a newer Inno uninstaller.
    previous_script = script_bytes.replace(b"\r\n", b"\n") + b"\n# previously installed build\n"
    script.write_bytes(previous_script)
    record = json.loads(marker.read_text(encoding="utf-8"))
    record["script_sha256"] = hashlib.sha256(previous_script).hexdigest()
    marker.write_text(json.dumps(record), encoding="utf-8")
    installed(uninstall, "uninstall")
    await_removed((python, script, launcher, onboarding, marker, uninstaller), Path(env["TEMP"]))
    for path, data in existing.items():
        assert path.read_bytes() == data, f"Existing file changed: {path}"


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

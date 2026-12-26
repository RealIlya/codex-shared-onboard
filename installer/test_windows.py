"""Smoke-test a Windows installer in a disposable profile."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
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


def exercise(installer: Path, root: Path, version: str) -> None:
    env, codex, shared = fixture_env(root)
    prefix = root / "Codex Shared Ё"
    setup = [str(installer), *SILENT, "/LANG=english",
             f"/DIR={prefix}", f"/CODEXDIR={codex}", f"/SHAREDDIR={shared}"]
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
    fresh = installed(setup, "connect")
    record = json.loads(marker.read_text(encoding="utf-8"))
    python = Path(record["python"])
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
        exercise(installer, Path(folder), match[1])
    assert (user_path(), installer_registration()) == before, "Test mode changed the user registry."
    print("Windows installer smoke test passed.")


if __name__ == "__main__":
    main()

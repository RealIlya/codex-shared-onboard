"""Smoke-test the Linux installer with isolated profiles and release assets."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
PACKAGER = [sys.executable, "-I", "-B", "-X", "utf8", str(ROOT / "installer/package_release.py")]


def run(command: list[str], *, env: dict[str, str] | None = None, cwd: Path | None = None,
        input_text: str = "", expect: int = 0) -> str:
    result = subprocess.run(command, env=env, cwd=cwd, input=input_text, text=True, encoding="utf-8",
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    if result.returncode != expect:
        raise AssertionError(f"{command} exited {result.returncode}, expected {expect}\n{result.stdout}")
    return result.stdout


def isolated_env(root: Path) -> dict[str, str]:
    home = root / "home"
    home.mkdir(parents=True)
    env = {key: value for key, value in os.environ.items() if not key.startswith("CODEX_")}
    env.update(HOME=str(home), CODEX_HOME=str(root / "profile with spaces"),
               XDG_CONFIG_HOME=str(home / ".config"), XDG_DATA_HOME=str(home / ".local/share"),
               XDG_CACHE_HOME=str(home / ".cache"), XDG_STATE_HOME=str(root / "local state"),
               LC_ALL="C", LC_MESSAGES="", LANG="C", LANGUAGE="")
    return env


def quest_registration(state_root: Path, profile: Path) -> tuple[Path, Path]:
    key = hashlib.sha256(os.path.normcase(str(profile.resolve())).encode("utf-8")).hexdigest()
    directory = state_root / "codex-shared" / "integrations" / "quest" / key
    return directory / "provider.json", directory / "status.json"


def install_smoke(entry: list[str], root: Path) -> None:
    env = isolated_env(root)
    profile = Path(env["CODEX_HOME"])
    shared = root / "shared data"
    prefix = root / "local install"
    bin_dir = root / "local bin"
    provider_file, status_file = quest_registration(Path(env["XDG_STATE_HOME"]), profile)
    options = ["--prefix", str(prefix), "--codex-dir", str(profile),
               f"--shared-dir={shared}", "--bin-dir", str(bin_dir)]
    profile.mkdir()
    sentinel = profile / "auth.json"
    sentinel.write_bytes(b'{"synthetic": true}\n')

    run([*entry, "--mode", "create", *options], env=env)
    assert not prefix.exists() and not bin_dir.exists() and not shared.exists(), "Dry-run created directories."
    assert list(profile.iterdir()) == [sentinel], "Dry-run changed the profile."
    assert not provider_file.exists() and not status_file.exists(), "Dry-run registered with Quest."
    setup_started_ms = time.time_ns() // 1_000_000
    run([*entry, "--mode", "create", *options, "--apply"], env=env)
    launcher = bin_dir / "codex-shared"
    onboarding = bin_dir / "codex-shared-onboard"
    assert launcher.is_file() and onboarding.is_file(), "Setup did not install both launchers."
    run([str(launcher), "status"], env=env)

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

    try:
        run([str(onboarding), "daemon", "start", "--apply"], env=env)
        before = run([str(onboarding), "daemon", "status"], env=env)
        assert "daemon is running" in before
        running_status = quest_status("running", fresh_status["revision"])
        launcher.unlink()
        run([*entry, "--mode", "repair", *options], env=env)
        assert not launcher.exists(), "Dry-run repair created the missing launcher."
        run([*entry, "--mode", "repair", *options, "--apply"], env=env)
        after = run([str(launcher), "daemon", "status"], env=env)
        assert "daemon is running" in after and after != before, "Repair must restart the managed worker."
        run([str(launcher), "status"], env=env)
        restarted_status = quest_status("running", running_status["revision"])
    finally:
        run([str(onboarding), "daemon", "stop", "--apply"], env=env)
    stopped_status = quest_status("stopped", restarted_status["revision"])

    stopped_pair = (provider_file.read_bytes(), status_file.read_bytes())
    run([*entry, "--mode", "update", *options], env=env)
    assert (provider_file.read_bytes(), status_file.read_bytes()) == stopped_pair, "Update preview rewrote the pair."
    run([*entry, "--mode", "update", *options, "--apply"], env=env)
    quest_status("stopped", stopped_status["revision"])
    stopped_pair = (provider_file.read_bytes(), status_file.read_bytes())
    run([str(launcher), "uninstall"], env=env)
    assert launcher.is_file() and onboarding.is_file(), "Dry-run uninstall removed a launcher."
    assert (provider_file.read_bytes(), status_file.read_bytes()) == stopped_pair, "Uninstall preview rewrote the pair."

    original = onboarding.read_bytes()
    edited = b"#!/bin/sh\nexit 2\n"
    onboarding.write_bytes(edited)
    try:
        refused = run([*entry, "--mode", "update", *options, "--apply"], env=env, expect=1)
        assert "Preserving independently edited launcher" in refused, refused
        assert (provider_file.read_bytes(), status_file.read_bytes()) == stopped_pair, "Update rewrote the pair."
        refused = run([str(launcher), "uninstall", "--apply"], env=env, expect=1)
        assert "Preserving independently edited launcher" in refused, refused
        assert (provider_file.read_bytes(), status_file.read_bytes()) == stopped_pair, "Uninstall rewrote the pair."
        assert onboarding.read_bytes() == edited, "A refused operation changed the edited launcher."
    finally:
        onboarding.write_bytes(original)

    neighbor = provider_file.with_name("user-owned.txt")
    neighbor.write_bytes(b"unmanaged registration neighbor")
    changed_env = {**env, "XDG_STATE_HOME": str(root / "other state")}
    run([str(launcher), "uninstall", "--apply"], env=changed_env)
    assert not launcher.exists() and not onboarding.exists(), "Uninstall left a managed launcher."
    assert not provider_file.exists() and not status_file.exists(), "Uninstall left the registered pair."
    assert neighbor.read_bytes() == b"unmanaged registration neighbor", "Uninstall changed an unmanaged file."
    assert sentinel.read_bytes() == b'{"synthetic": true}\n', "The local profile fixture changed."


def wizard_smoke(entry: list[str], root: Path) -> None:
    env = isolated_env(root)
    env["XDG_STATE_HOME"] = "relative state"
    profile = Path(env["CODEX_HOME"])
    provider_file, status_file = quest_registration(Path(env["HOME"]) / ".local" / "state", profile)
    shared = root / "wizard shared"
    prefix = root / "wizard prefix"
    bin_dir = root / "wizard bin"
    entry = [*entry, "--wizard", "--codex-dir", str(profile), "--shared-dir", str(shared)]
    answers = "\n".join(["create", str(prefix), str(bin_dir), "n", "n", "n", "n", "n", "n", "n", ""])
    preview = run(entry, env=env, cwd=root, input_text=answers + "no\n")
    assert "Preview:" in preview and "Apply this setup plan?" in preview
    assert not any(path.exists() for path in (profile, shared, prefix, bin_dir)), "Wizard declined changes."
    assert not provider_file.exists() and not status_file.exists(), "Declined setup registered with Quest."
    run(entry, env=env, cwd=root, input_text=answers + "yes\n")
    assert provider_file.is_file() and status_file.is_file(), "Setup ignored the fallback state root."
    run([str(bin_dir / "codex-shared"), "status"], env=env, cwd=root)
    run([str(bin_dir / "codex-shared"), "uninstall", "--apply"], env=env, cwd=root)
    assert not provider_file.exists() and not status_file.exists(), "Uninstall left the registered pair."


def wizard_locale_smoke(launcher: Path, root: Path) -> None:
    env = isolated_env(root)
    empty_path = root / "empty path"
    empty_path.mkdir()
    sh = shutil.which("sh")
    assert sh is not None
    entry = [sh, str(launcher)]
    profile = Path(env["CODEX_HOME"])
    shared = root / "wizard shared"
    prefix = root / "wizard prefix"
    bin_dir = root / "wizard bin"
    provider_file, status_file = quest_registration(Path(env["XDG_STATE_HOME"]), profile)
    answers = "\n".join(["bad-mode", "create", str(prefix), str(bin_dir), *(["n"] * 7), ""])
    cases = (
        ({"LC_ALL": "en_US.UTF-8", "LC_MESSAGES": "ru_RU.UTF-8", "LANG": "ru_RU.UTF-8"}, False),
        ({"LC_ALL": "", "LC_MESSAGES": "ru_RU.UTF-8", "LANG": "en_US.UTF-8"}, True),
        ({"LC_ALL": "", "LANG": "ru-RU"}, True),
        ({"LC_ALL": "", "LANG": "en_US.UTF-8", "LANGUAGE": ":ru:en"}, True),
        ({"LC_ALL": "", "LANG": "ru_RU.UTF-8", "LANGUAGE": "fr:ru"}, False),
        ({"LC_ALL": "fr_FR.UTF-8"}, False),
        ({"LC_ALL": "C.UTF-8", "LANGUAGE": "ru"}, False),
        ({"LC_ALL": "POSIX", "LANGUAGE": "ru"}, False),
        ({"LC_ALL": "", "LANG": ""}, False),
        ({"LC_ALL": "en_US.UTF-8", "CODEX_SHARED_UI_LANGUAGE": "ru"}, True),
        ({"LC_ALL": "ru_RU.UTF-8", "CODEX_SHARED_UI_LANGUAGE": "en"}, False),
        ({"LC_ALL": "ru_RU.UTF-8", "CODEX_SHARED_UI_LANGUAGE": "fr"}, False),
    )
    for locale_env, russian in cases:
        case_env = {**env, **locale_env}
        output = run([*entry, "--wizard", "--codex-dir", str(profile), "--shared-dir", str(shared)],
                     env=case_env, cwd=root, input_text=answers, expect=130)
        expected = (
            ("Мастер настройки Codex Shared", "Введите connect", "Предпросмотр:",
             "Применить план установки?", "Настройка Codex Shared отменена.") if russian else
            ("Codex Shared setup wizard", "Enter connect", "Preview:",
             "Apply this setup plan?", "Codex Shared setup cancelled.")
        )
        assert all(message in output for message in expected), (locale_env, output)
        preview = next(line for line in output.splitlines() if line.startswith(expected[2]))
        assert "--mode create" in preview and "--apply" not in preview, preview
        error = run([*entry, "--codex-dir"], env=case_env, cwd=root, expect=2)
        expected_error = "Для --codex-dir нужно указать путь." if russian else "--codex-dir requires a path."
        assert expected_error in error, (locale_env, error)
        error = run([*entry, "--help"], env={**case_env, "PATH": str(empty_path)}, cwd=root, expect=1)
        expected_error = ("Для Codex Shared нужен Python 3.10" if russian else "Codex Shared requires Python 3.10")
        assert expected_error in error, (locale_env, error)
    assert not any(path.exists() for path in (profile, shared, prefix, bin_dir, provider_file, status_file)), (
        "Cancelled setup created local state."
    )


def release_smoke(release_dir: Path, root: Path) -> None:
    version = run([*PACKAGER, "--version-only"]).strip()
    linux_name = f"codex-shared-{version}-linux.tar.gz"
    windows_name = f"CodexShared-Setup-{version}.exe"
    names = sorted((linux_name, windows_name, "install.sh"))
    expected = "".join(
        f"{hashlib.sha256((release_dir / name).read_bytes()).hexdigest()}  {name}\n" for name in names
    )
    manifest = (release_dir / "SHA256SUMS").read_bytes().decode("ascii")
    assert manifest == expected, "SHA256SUMS is incorrect."

    rebuilt = root / "rebuilt release"
    run([*PACKAGER, "--version", version, "--windows-installer", str(release_dir / windows_name),
         "--output-dir", str(rebuilt)])
    for name in [*names, "SHA256SUMS"]:
        assert (release_dir / name).read_bytes() == (rebuilt / name).read_bytes(), f"{name} changed when rebuilt."

    extracted = root / "extracted archive"
    files = {"codex_shared_onboard.py", "README.md", "README.ru.md", "install.sh"}
    if (ROOT / "LICENSE").is_file():
        files.add("LICENSE")
    with tarfile.open(release_dir / linux_name, "r:gz") as archive:
        entries = archive.getmembers()
        assert len(entries) == len(files) and {entry.name for entry in entries} == files
        for entry in entries:
            assert entry.isfile() and entry.mtime == 0 and entry.uid == 0 and entry.gid == 0
            assert entry.mode == (0o755 if entry.name == "install.sh" else 0o644)
        archive.extractall(extracted)
    install_smoke([str(extracted / "install.sh")], root / "archive smoke")

    standalone = root / "standalone"
    standalone.mkdir()
    shell = standalone / "install.sh"
    payload = (release_dir / "install.sh").read_bytes()
    assert b"\r\n" not in payload, "Standalone installer is not a Linux text file."
    shell.write_bytes(payload)
    (standalone / "codex_shared_onboard.py").write_text("raise SystemExit('Unexpected adjacent script')\n",
                                                       encoding="utf-8")
    install_smoke(["sh", str(shell)], root / "standalone smoke")
    wizard_smoke(["sh", str(shell)], root / "wizard smoke")
    wizard_locale_smoke(shell, root / "wizard locale smoke")

    marker = b"\n# CODEX_SHARED_PAYLOAD_SHA256="
    header, found, trailing = payload.rpartition(marker)
    assert found
    shell.write_bytes(header + marker + b"0" * 64 + b"\n" + trailing.partition(b"\n")[2])
    diagnostics_env = isolated_env(root / "payload diagnostics")
    diagnostics = run(["sh", str(shell), "--help"], env=diagnostics_env, expect=2)
    assert "payload checksum does not match" in diagnostics
    diagnostics = run(["sh", str(shell), "--help"], env={**diagnostics_env, "LC_ALL": "ru_RU.UTF-8"}, expect=2)
    assert "Контрольная сумма встроенного пакета Codex Shared не совпадает." in diagnostics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-dir", type=Path, help="Also verify the assets in this directory.")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="codex-shared-smoke-") as directory:
        root = Path(directory)
        if args.release_dir:
            release_smoke(args.release_dir.resolve(), root)
        else:
            install_smoke(["sh", str(ROOT / "install.sh")], root / "source smoke")
            wizard_locale_smoke(ROOT / "install.sh", root / "wizard locale smoke")
    print("Linux installer smoke test passed.")


if __name__ == "__main__":
    main()

"""Smoke-test the Linux installer with isolated profiles and release assets."""

import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PACKAGER = [sys.executable, "-I", "-B", "-X", "utf8", str(ROOT / "installer/package_release.py")]


def run(command: list[str], *, env: dict[str, str] | None = None, input_text: str = "", expect: int = 0) -> str:
    result = subprocess.run(command, env=env, input=input_text, text=True, encoding="utf-8",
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
               XDG_CACHE_HOME=str(home / ".cache"), XDG_STATE_HOME=str(home / ".local/state"))
    return env


def install_smoke(entry: list[str], root: Path) -> None:
    env = isolated_env(root)
    profile = Path(env["CODEX_HOME"])
    shared = root / "shared data"
    prefix = root / "local install"
    bin_dir = root / "local bin"
    options = ["--prefix", str(prefix), "--codex-dir", str(profile),
               f"--shared-dir={shared}", "--bin-dir", str(bin_dir)]
    profile.mkdir()
    sentinel = profile / "auth.json"
    sentinel.write_bytes(b'{"synthetic": true}\n')

    run([*entry, "--mode", "create", *options], env=env)
    assert not prefix.exists() and not bin_dir.exists() and not shared.exists(), "Dry-run created directories."
    assert list(profile.iterdir()) == [sentinel], "Dry-run changed the profile."
    run([*entry, "--mode", "create", *options, "--apply"], env=env)
    launcher = bin_dir / "codex-shared"
    onboarding = bin_dir / "codex-shared-onboard"
    assert launcher.is_file() and onboarding.is_file(), "Setup did not install both launchers."
    run([str(launcher), "status"], env=env)

    try:
        run([str(onboarding), "daemon", "start", "--apply"], env=env)
        before = run([str(onboarding), "daemon", "status"], env=env)
        assert "daemon is running" in before
        launcher.unlink()
        run([*entry, "--mode", "repair", *options], env=env)
        assert not launcher.exists(), "Dry-run repair created the missing launcher."
        run([*entry, "--mode", "repair", *options, "--apply"], env=env)
        after = run([str(launcher), "daemon", "status"], env=env)
        assert "daemon is running" in after and after != before, "Repair must restart the managed worker."
        run([str(launcher), "status"], env=env)
    finally:
        run([str(onboarding), "daemon", "stop", "--apply"], env=env)

    run([str(launcher), "uninstall"], env=env)
    assert launcher.is_file() and onboarding.is_file(), "Dry-run uninstall removed a launcher."
    run([str(launcher), "uninstall", "--apply"], env=env)
    assert not launcher.exists() and not onboarding.exists(), "Uninstall left a managed launcher."
    assert sentinel.read_bytes() == b'{"synthetic": true}\n', "The local profile fixture changed."


def wizard_smoke(entry: list[str], root: Path) -> None:
    env = isolated_env(root)
    profile = Path(env["CODEX_HOME"])
    shared = root / "wizard shared"
    prefix = root / "wizard prefix"
    bin_dir = root / "wizard bin"
    entry = [*entry, "--wizard", "--codex-dir", str(profile), "--shared-dir", str(shared)]
    answers = "\n".join(["create", str(prefix), str(bin_dir), "n", "n", "n", "n", "n", "n", "n", ""])
    preview = run(entry, env=env, input_text=answers + "no\n")
    assert "Preview:" in preview and "Apply this setup plan?" in preview
    assert not any(path.exists() for path in (profile, shared, prefix, bin_dir)), "Wizard declined changes."
    run(entry, env=env, input_text=answers + "yes\n")
    run([str(bin_dir / "codex-shared"), "status"], env=env)
    run([str(bin_dir / "codex-shared"), "uninstall", "--apply"], env=env)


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

    marker = b"\n# CODEX_SHARED_PAYLOAD_SHA256="
    header, found, trailing = payload.rpartition(marker)
    assert found
    shell.write_bytes(header + marker + b"0" * 64 + b"\n" + trailing.partition(b"\n")[2])
    diagnostics = run(["sh", str(shell), "--help"], expect=2)
    assert "payload checksum does not match" in diagnostics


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
    print("Linux installer smoke test passed.")


if __name__ == "__main__":
    main()

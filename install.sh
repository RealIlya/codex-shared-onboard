#!/bin/sh
set -eu

if ! command -v python3 >/dev/null 2>&1 ||
    ! python3 -I -B -X utf8 -c 'import sys; raise SystemExit(sys.version_info < (3, 10))' 2>/dev/null
then
    printf '%s\n' 'Codex Shared requires Python 3.10 or newer as python3.' >&2
    exit 1
fi

# Pass the bootstrap separately so the wizard can read the caller's input.
exec python3 -I -B -X utf8 -c "$(cat <<'PYTHON'
import base64
import binascii
import gzip
import hashlib
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import zlib


PAYLOAD_MARKER = b"\n# CODEX_SHARED_PAYLOAD_SHA256="
PROFILE_OPTIONS = ("--codex-dir", "--shared-dir")
MODES = ("connect", "create", "update", "repair")
SCRIPT_NAME = "codex_shared_onboard.py"


def get_payload(launcher: Path) -> bytes | None:
    _, marker, data = launcher.read_bytes().rpartition(PAYLOAD_MARKER)
    if not marker:
        return None
    expected, _, encoded = data.partition(b"\n")
    lines = encoded.splitlines()
    if not lines or any(not line.startswith(b"# ") for line in lines):
        raise ValueError("The embedded Codex Shared payload has an invalid format.")
    try:
        script = gzip.decompress(base64.b64decode(b"".join(line[2:] for line in lines), validate=True))
    except (binascii.Error, EOFError, OSError, zlib.error) as exc:
        raise ValueError("The embedded Codex Shared payload is damaged.") from exc
    if hashlib.sha256(script).hexdigest().encode("ascii") != expected:
        raise ValueError("The embedded Codex Shared payload checksum does not match.")
    return script


def split_args(argv: list[str]) -> tuple[list[str], list[str], bool]:
    profile = []
    setup = []
    wizard = False
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg == "--":
            setup.extend(argv[index:])
            break
        if arg == "--wizard":
            wizard = True
        elif arg.split("=", 1)[0] in PROFILE_OPTIONS:
            profile.append(arg)
            if "=" not in arg:
                index += 1
                if index == len(argv) or argv[index].startswith("--"):
                    raise ValueError(f"{arg} requires a path.")
                profile.append(argv[index])
        else:
            setup.append(arg)
        index += 1
    return profile, setup, wizard


def yes(prompt: str) -> bool:
    while True:
        answer = input(f"{prompt} [y/N] ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("", "n", "no"):
            return False
        print("Enter yes or no.")


def ask_path(prompt: str) -> str:
    answer = input(prompt).strip()
    return str(Path(answer).expanduser()) if answer else ""


def ask_option(flags: list[str], flag: str, prompt: str) -> bool:
    if yes(prompt):
        flags.append(flag)
        return True
    return False


def run_setup(script: Path, profile: list[str], setup: list[str]) -> int:
    result = subprocess.run([
        sys.executable, "-I", "-B", "-X", "utf8", str(script), *profile, "setup", *setup
    ])
    return result.returncode if result.returncode >= 0 else 128 - result.returncode


def run_wizard(script: Path, profile: list[str]) -> int:
    print("Codex Shared setup wizard")
    while True:
        mode = input("Mode (connect/create/update/repair) [connect]: ").strip().lower() or "connect"
        if mode in MODES:
            break
        print("Enter connect, create, update, or repair.")

    for option, label in (("--codex-dir", "Codex profile"), ("--shared-dir", "Shared directory")):
        if not any(arg == option or arg.startswith(f"{option}=") for arg in profile):
            path = ask_path(f"{label} [setup default]: ")
            if path:
                profile.extend((option, path))

    setup = ["--mode", mode]
    for option, label in (("--prefix", "Installation directory"), ("--bin-dir", "Launcher directory")):
        path = ask_path(f"{label} [setup default]: ")
        if path:
            setup.extend((option, path))

    ask_option(setup, "--skills", "Link shared skills into the Codex profile?")
    if ask_option(setup, "--exchange", "Enable shared memory-note exchange?"):
        project = input("Project slug [skip project registration]: ").strip()
        if project:
            while True:
                root = ask_path("Existing project directory: ")
                if root and Path(root).is_dir():
                    break
                print("Enter an existing directory.")
            setup.extend(("--project", project, "--root", root))
            ask_option(setup, "--capture", "Enable automatic project memory capture that can use model quota?")
    if ask_option(setup, "--autostart", "Install per-user autostart for the memory worker?"):
        if not ask_option(setup, "--native", "Enable native memory delivery and consolidation that can use model quota?"):
            ask_option(setup, "--delivery", "Enable automatic delivery into local Codex memory?")
    ask_option(setup, "--configure-syncthing", "Configure the shared folder in local Syncthing?")
    ask_option(setup, "--adopt-launchers", "Adopt existing Codex Shared launchers if the plan identifies them?")
    if ask_option(setup, "--migrate", "Include migration of legacy memory in the plan?"):
        source = input("Legacy memory source [active]: ").strip()
        if source:
            setup.extend(("--source", source))
    ask_option(setup, "--add-to-path", "Add the launcher directory to PATH in your shell profile?")

    print("\nPreview:", shlex.join(["sh", sys.argv[1], *profile, *setup]), flush=True)
    code = run_setup(script, profile, setup)
    if code or not yes("Apply this setup plan?"):
        return code
    return run_setup(script, profile, [*setup, "--apply"])


def install(script: Path, profile: list[str], setup: list[str], wizard: bool) -> int:
    if wizard:
        return run_wizard(script, profile)
    return run_setup(script, profile, setup)


def main() -> int:
    launcher = Path(sys.argv[1]).resolve(strict=True)
    argv = sys.argv[2:]
    profile, setup, wizard = split_args(argv)
    if wizard and setup:
        raise ValueError("--wizard accepts only --codex-dir and --shared-dir as additional options.")
    wizard = wizard or (not argv and sys.stdin.isatty() and sys.stdout.isatty())
    if any(arg in ("-h", "--help") for arg in setup):
        print("Run install.sh --wizard for guided setup. Setup options follow.", flush=True)

    payload = get_payload(launcher)
    if payload is None:
        script = launcher.with_name(SCRIPT_NAME)
        if not script.is_file():
            raise ValueError(f"{SCRIPT_NAME} is missing beside install.sh. Use the complete archive or the standalone release asset.")
        return install(script, profile, setup, wizard)

    with tempfile.TemporaryDirectory(prefix="codex-shared-install-") as directory:
        script = Path(directory) / SCRIPT_NAME
        script.write_bytes(payload)
        return install(script, profile, setup, wizard)


try:
    raise SystemExit(main())
except (EOFError, KeyboardInterrupt):
    print("\nCodex Shared setup cancelled.", file=sys.stderr)
    raise SystemExit(130)
except (OSError, ValueError) as exc:
    print(f"Codex Shared installer: {exc}", file=sys.stderr)
    raise SystemExit(2)
PYTHON
)" "$0" "$@"

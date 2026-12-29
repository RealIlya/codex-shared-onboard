#!/bin/sh
set -eu

# Choose the UI language before checking Python so dependency errors can use it too.
locale_name=${LC_ALL:-${LC_MESSAGES:-${LANG:-C}}}
case ${locale_name%%[.@]*} in
    [Cc]|[Pp][Oo][Ss][Ii][Xx]) ;;
    *)
        preferences=${LANGUAGE:-}
        while [ -n "$preferences" ]; do
            preference=${preferences%%:*}
            if [ -n "$preference" ]; then
                locale_name=$preference
                break
            fi
            preferences=${preferences#*:}
        done
        ;;
esac
case ${locale_name%%[.@]*} in
    [Rr][Uu]|[Rr][Uu][-_]*) ui_language=ru ;;
    *) ui_language=en ;;
esac
case ${CODEX_SHARED_UI_LANGUAGE:-} in
    "") ;;
    [Rr][Uu]) ui_language=ru ;;
    *) ui_language=en ;;
esac

if ! command -v python3 >/dev/null 2>&1 ||
    ! python3 -I -B -X utf8 -c 'import sys; raise SystemExit(sys.version_info < (3, 10))' 2>/dev/null
then
    if [ "$ui_language" = ru ]; then
        printf '%s\n' 'Для Codex Shared нужен Python 3.10 или новее, доступный по команде python3.' >&2
    else
        printf '%s\n' 'Codex Shared requires Python 3.10 or newer as python3.' >&2
    fi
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
UI_LANGUAGE = sys.argv[2]


def tr(english: str, russian: str) -> str:
    return russian if UI_LANGUAGE == "ru" else english


def get_payload(launcher: Path) -> bytes | None:
    _, marker, data = launcher.read_bytes().rpartition(PAYLOAD_MARKER)
    if not marker:
        return None
    expected, _, encoded = data.partition(b"\n")
    lines = encoded.splitlines()
    if not lines or any(not line.startswith(b"# ") for line in lines):
        raise ValueError(tr("The embedded Codex Shared payload has an invalid format.",
                            "Встроенный пакет Codex Shared имеет неверный формат."))
    try:
        script = gzip.decompress(base64.b64decode(b"".join(line[2:] for line in lines), validate=True))
    except (binascii.Error, EOFError, OSError, zlib.error) as exc:
        raise ValueError(tr("The embedded Codex Shared payload is damaged.",
                            "Встроенный пакет Codex Shared повреждён.")) from exc
    if hashlib.sha256(script).hexdigest().encode("ascii") != expected:
        raise ValueError(tr("The embedded Codex Shared payload checksum does not match.",
                            "Контрольная сумма встроенного пакета Codex Shared не совпадает."))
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
                    raise ValueError(tr(f"{arg} requires a path.", f"Для {arg} нужно указать путь."))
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
        print(tr("Enter yes or no.", "Введите yes или no."))


def ask_path(prompt: str) -> str:
    answer = input(prompt).strip()
    return str(Path(answer).expanduser()) if answer else ""


def ask_default_path(label: str) -> str:
    return ask_path(tr(f"{label} [setup default]: ", f"{label} [по умолчанию]: "))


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
    print(tr("Codex Shared setup wizard", "Мастер настройки Codex Shared"))
    while True:
        prompt = tr("Mode (connect/create/update/repair) [connect]: ",
                    "Режим (connect/create/update/repair) [connect]: ")
        mode = input(prompt).strip().lower() or "connect"
        if mode in MODES:
            break
        print(tr("Enter connect, create, update, or repair.", "Введите connect, create, update или repair."))

    for option, label in (("--codex-dir", tr("Codex profile", "Профиль Codex")),
                          ("--shared-dir", tr("Shared directory", "Общая папка"))):
        if not any(arg == option or arg.startswith(f"{option}=") for arg in profile):
            path = ask_default_path(label)
            if path:
                profile.extend((option, path))

    setup = ["--mode", mode]
    for option, label in (("--prefix", tr("Installation directory", "Папка установки")),
                          ("--bin-dir", tr("Launcher directory", "Папка для команд запуска"))):
        path = ask_default_path(label)
        if path:
            setup.extend((option, path))

    ask_option(setup, "--skills", tr("Link shared skills into the Codex profile?",
                                    "Добавить ссылки на общие навыки в профиль Codex?"))
    if ask_option(setup, "--exchange", tr("Enable shared memory-note exchange?",
                                         "Включить обмен заметками памяти?")):
        project = input(tr("Project slug [skip project registration]: ",
                           "Идентификатор проекта [пропустить регистрацию]: ")).strip()
        if project:
            while True:
                root = ask_path(tr("Existing project directory: ", "Существующая папка проекта: "))
                if root and Path(root).is_dir():
                    break
                print(tr("Enter an existing directory.", "Укажите существующую папку."))
            setup.extend(("--project", project, "--root", root))
            ask_option(setup, "--capture", tr("Enable automatic project memory capture that can use model quota?",
                                             "Включить автоматический сбор памяти проекта? Он может расходовать квоту модели."))
    if ask_option(setup, "--autostart", tr("Install per-user autostart for the memory worker?",
                                          "Настроить автозапуск службы памяти для текущего пользователя?")):
        if not ask_option(setup, "--native", tr("Enable native memory delivery and consolidation that can use model quota?",
                                                "Включить доставку и объединение записей в памяти Codex? Возможен расход квоты модели.")):
            ask_option(setup, "--delivery", tr("Enable automatic delivery into local Codex memory?",
                                              "Включить автоматическую доставку записей в локальную память Codex?"))
    ask_option(setup, "--configure-syncthing", tr("Configure the shared folder in local Syncthing?",
                                                 "Настроить общую папку в локальном Syncthing?"))
    ask_option(setup, "--adopt-launchers", tr("Adopt existing Codex Shared launchers if the plan identifies them?",
                                             "Передать установщику управление найденными командами запуска Codex Shared?"))
    if ask_option(setup, "--migrate", tr("Include migration of legacy memory in the plan?",
                                        "Включить перенос старой памяти в план установки?")):
        source = input(tr("Legacy memory source [active]: ", "Источник старой памяти [active]: ")).strip()
        if source:
            setup.extend(("--source", source))
    ask_option(setup, "--add-to-path", tr("Add the launcher directory to PATH in your shell profile?",
                                         "Добавить папку команд запуска в PATH в профиле оболочки?"))

    print(tr("\nPreview:", "\nПредпросмотр:"), shlex.join(["sh", sys.argv[1], *profile, *setup]), flush=True)
    code = run_setup(script, profile, setup)
    if code or not yes(tr("Apply this setup plan?", "Применить план установки?")):
        return code
    return run_setup(script, profile, [*setup, "--apply"])


def install(script: Path, profile: list[str], setup: list[str], wizard: bool) -> int:
    if wizard:
        return run_wizard(script, profile)
    return run_setup(script, profile, setup)


def main() -> int:
    launcher = Path(sys.argv[1]).resolve(strict=True)
    argv = sys.argv[3:]
    profile, setup, wizard = split_args(argv)
    if wizard and setup:
        raise ValueError(tr("--wizard accepts only --codex-dir and --shared-dir as additional options.",
                            "С --wizard можно указать только --codex-dir и --shared-dir."))
    wizard = wizard or (not argv and sys.stdin.isatty() and sys.stdout.isatty())
    if any(arg in ("-h", "--help") for arg in setup):
        print(tr("Run install.sh --wizard for guided setup. Setup options follow.",
                 "Запустите install.sh --wizard для пошаговой настройки. Ниже приведены параметры установки."), flush=True)

    payload = get_payload(launcher)
    if payload is None:
        script = launcher.with_name(SCRIPT_NAME)
        if not script.is_file():
            raise ValueError(tr(
                f"{SCRIPT_NAME} is missing beside install.sh. Use the complete archive or the standalone release asset.",
                f"Рядом с install.sh нет файла {SCRIPT_NAME}. Используйте полный архив или автономный установщик."
            ))
        return install(script, profile, setup, wizard)

    with tempfile.TemporaryDirectory(prefix="codex-shared-install-") as directory:
        script = Path(directory) / SCRIPT_NAME
        script.write_bytes(payload)
        return install(script, profile, setup, wizard)


try:
    raise SystemExit(main())
except (EOFError, KeyboardInterrupt):
    print(tr("\nCodex Shared setup cancelled.", "\nНастройка Codex Shared отменена."), file=sys.stderr)
    raise SystemExit(130)
except (OSError, ValueError) as exc:
    print(tr(f"Codex Shared installer: {exc}", f"Установщик Codex Shared: {exc}"), file=sys.stderr)
    raise SystemExit(2)
PYTHON
)" "$0" "$ui_language" "$@"

"""Build the versioned Linux and Windows GitHub Release assets."""

import argparse
import ast
import base64
import gzip
import hashlib
import io
import re
import shutil
import tarfile
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = "codex_shared_onboard.py"
PAYLOAD_MARKER = b"\n# CODEX_SHARED_PAYLOAD_SHA256="
VERSION_PATTERN = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}\Z")


def source_version(source: bytes) -> str:
    version_values = [
        statement.value
        for statement in ast.parse(source, filename=SOURCE).body
        if isinstance(statement, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "APP_VERSION" for target in statement.targets)
    ]
    if len(version_values) != 1:
        raise ValueError(f"Expected one APP_VERSION assignment in {SOURCE}.")
    version = ast.literal_eval(version_values[0])
    if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version):
        raise ValueError(f"Invalid APP_VERSION in {SOURCE}. Expected X.Y.Z.")
    return version


def linux_text(name: str) -> bytes:
    return (ROOT / name).read_bytes().replace(b"\r\n", b"\n")


def standalone_installer(shell: bytes, source: bytes) -> bytes:
    if PAYLOAD_MARKER in shell:
        raise ValueError("Source install.sh already contains an embedded payload.")
    compressed = io.BytesIO()
    with gzip.GzipFile(fileobj=compressed, filename="", mode="wb", mtime=0) as stream:
        stream.write(source)
    encoded = base64.b64encode(compressed.getvalue())
    lines = (b"# " + encoded[start:start + 76] for start in range(0, len(encoded), 76))
    return (shell.rstrip(b"\n") + PAYLOAD_MARKER + hashlib.sha256(source).hexdigest().encode("ascii")
            + b"\n" + b"\n".join(lines) + b"\n")


def write_linux_archive(path: Path, files: dict[str, bytes]) -> None:
    with path.open("wb") as file:
        with gzip.GzipFile(fileobj=file, filename="", mode="wb", mtime=0) as stream:
            with tarfile.open(fileobj=stream, mode="w|", format=tarfile.USTAR_FORMAT) as archive:
                for name, content in sorted(files.items()):
                    entry = tarfile.TarInfo(name)
                    entry.size = len(content)
                    entry.mode = 0o755 if name == "install.sh" else 0o644
                    archive.addfile(entry, io.BytesIO(content))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_release(version: str, source: bytes, windows_installer: Path, output_dir: Path) -> None:
    windows_name = f"CodexShared-Setup-{version}.exe"
    if windows_installer.name != windows_name or not windows_installer.is_file():
        raise ValueError(f"Expected the built Windows installer at a path named {windows_name}.")
    with windows_installer.open("rb") as installer:
        if installer.read(2) != b"MZ":
            raise ValueError(f"The Windows installer is missing its executable header: {windows_installer}")

    linux_name = f"codex-shared-{version}-linux.tar.gz"
    shell = linux_text("install.sh")
    files = {SOURCE: source, "install.sh": shell, "README.md": linux_text("README.md"),
             "README.ru.md": linux_text("README.ru.md")}
    if (ROOT / "LICENSE").is_file():
        files["LICENSE"] = linux_text("LICENSE")

    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".package-", dir=output_dir) as directory:
        stage = Path(directory)
        shutil.copyfile(windows_installer, stage / windows_name)
        (stage / "install.sh").write_bytes(standalone_installer(shell, source))
        (stage / "install.sh").chmod(0o755)
        write_linux_archive(stage / linux_name, files)

        names = sorted((windows_name, linux_name, "install.sh"))
        checksums = "".join(f"{sha256(stage / name)}  {name}\n" for name in names)
        (stage / "SHA256SUMS").write_bytes(checksums.encode("ascii"))

        for name in [*names, "SHA256SUMS"]:
            (stage / name).replace(output_dir / name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Require the specified version to match APP_VERSION.")
    parser.add_argument("--version-only", action="store_true", help="Print the validated source version and exit.")
    parser.add_argument("--windows-installer", type=Path, help="The built CodexShared-Setup-X.Y.Z.exe file.")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist", help="Directory for release assets.")
    args = parser.parse_args()
    try:
        source = linux_text(SOURCE)
        version = source_version(source)
        if args.version is not None and args.version != version:
            raise ValueError(f"Release version {args.version!r} does not match source version {version!r}.")
        if args.version_only:
            print(version)
        elif args.windows_installer is None:
            parser.error("--windows-installer is required to create release assets.")
        else:
            package_release(version, source, args.windows_installer, args.output_dir)
    except (OSError, SyntaxError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

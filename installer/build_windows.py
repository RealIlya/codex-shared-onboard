"""Build the per-user Windows x64 installer using pinned, private build tools."""
from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent.parent
# Python.org release page and the publisher's GitHub release asset digests.
RUNTIME = ("https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip",
           "52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964")
INNO = ("https://github.com/jrsoftware/issrc/releases/download/is-6_7_4/innosetup-6.7.4.exe",
        "a549929319f9120716677c685535ca4671e4b937b5fdc87e2585f32d8eb30e8c")


def artifact(cache: Path, item: tuple[str, str]) -> Path:
    url, checksum = item
    result = cache / url.rsplit("/", 1)[1]
    if not result.exists():
        print(f"Download {url}", flush=True)
        with urllib.request.urlopen(url, timeout=90) as response:
            data = response.read(64 * 1024**2)
        if hashlib.sha256(data).hexdigest() != checksum:
            raise ValueError(f"Unexpected downloaded file digest for {result.name}")
        with result.open("xb") as output:
            output.write(data)
    if hashlib.sha256(result.read_bytes()).hexdigest() != checksum:
        raise ValueError(f"Unexpected cached file digest for {result}")
    return result


def run(command: list[str], cwd: Path, timeout: int = 240) -> None:
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    subprocess.run(command, cwd=cwd, check=True, timeout=timeout, startupinfo=startup)


def build(output: Path, cache: Path, compiler: Path | None) -> Path:
    if os.name != "nt":
        raise ValueError("Build the Windows installer on a Windows x64 host")
    source = ROOT / "codex_shared_onboard.py"
    version = re.search(r'^APP_VERSION = "(\d+\.\d+\.\d+)"$', source.read_text("utf-8"), re.M)
    if not version:
        raise ValueError("Expected a stable APP_VERSION")
    release = version[1]
    cache.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="csbuild-") as folder:
        stage = Path(folder)
        runtime = stage / "runtime"
        with zipfile.ZipFile(artifact(cache, RUNTIME)) as archive:
            if any(Path(member).name != member for member in archive.namelist()):
                raise ValueError("Unexpected embedded Python directory layout")
            archive.extractall(runtime)
        run([str(runtime / "python.exe"), "-I", "-B", "-X", "utf8", str(source), "--version"], stage)
        if compiler is None:
            tools = stage / "compiler"
            run([str(artifact(cache, INNO)), "/PORTABLE=1", "/CURRENTUSER", "/VERYSILENT", "/NORESTART",
                 "/NOICONS", "/SUPPRESSMSGBOXES", "/SP-", "/TASKS=", f"/DIR={tools}"], stage)
            compiler = tools / "ISCC.exe"
        # A running updater still maps the old Python executable and DLLs.
        # A changed runtime always gets a distinct destination on Windows.
        runtime_id = "python-" + RUNTIME[1][:16]
        run([str(compiler), "/Qp", f"/DAppVersion={release}", f"/DRuntimeDir={runtime}", f"/DRuntimeId={runtime_id}",
             f"/O{stage}", str(ROOT / "installer/windows.iss")], stage)
        name = f"CodexShared-Setup-{release}.exe"
        result = output / name
        shutil.copyfile(stage / name, result)
        print(f"{hashlib.sha256(result.read_bytes()).hexdigest()}  {result}")
        return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("dist"))
    parser.add_argument("--cache-dir", type=Path, help="Reuse the two verified vendor downloads for offline builds.")
    parser.add_argument("--compiler", type=Path, help="Use a trusted local ISCC.exe instead of unpacking Inno Setup.")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="csdownloads-") as folder:
        build(args.output_dir.resolve(), (args.cache_dir or Path(folder)).resolve(),
              args.compiler.resolve() if args.compiler else None)


if __name__ == "__main__":
    main()

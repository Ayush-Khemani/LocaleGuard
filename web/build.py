"""Validate the public demos and publish their normalized reports with the site."""
from hashlib import sha256
from pathlib import Path
import json
import os
import shutil
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from examples.xrechnung_generator.reproduce import reproduce
from localeguard.xrechnung import demo, install

JRE_URL = (
    "https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/"
    "OpenJDK21U-jre_x64_linux_hotspot_21.0.13.1_2.tar.gz"
)
JRE_DIGEST = "18f44fab9065217f3ba61d0eef8a7b5f3c3713aa7293001b0d4ac10ede3850f0"
JRE_SIZE = 52_190_567


def configure_java(work: Path) -> None:
    if shutil.which("java"):
        return
    archive = work / "jre.tar.gz"
    with urlopen(JRE_URL, timeout=60) as response:
        data = response.read(JRE_SIZE + 1)
    if len(data) != JRE_SIZE or sha256(data).hexdigest() != JRE_DIGEST:
        raise RuntimeError("The Temurin runtime failed SHA-256 verification")
    archive.write_bytes(data)
    # This is the exact hash-pinned vendor archive, extracted into a fresh directory.
    destination = work / "java"
    with tarfile.open(archive, "r:gz") as runtime:
        runtime.extractall(destination, filter="data")
    java, = destination.glob("*/bin/java")
    os.environ["PATH"] = str(java.parent) + os.pathsep + os.environ.get("PATH", "")


def main() -> None:
    root = Path(__file__).resolve().parent
    with TemporaryDirectory(prefix="localeguard-web-") as directory:
        work = Path(directory)
        configure_java(work)
        toolchain = work / "kosit"
        install(toolchain, with_fixtures=True)
        if demo(toolchain, work / "batch") != 1 or reproduce(toolchain, work / "generator") != 0:
            raise RuntimeError("KoSIT public examples did not produce the expected verdicts")
        batch = json.loads((work / "batch" / "report.json").read_text(encoding="utf-8"))
        if batch["summary"]["regression"] != 1 or batch["summary"]["improvement"] != 1:
            raise RuntimeError("The public batch must demonstrate both regression and repair")
        output = root / "dist"
        shutil.copytree(root / "static", output, dirs_exist_ok=True)
        evidence = output / "evidence"
        evidence.mkdir(exist_ok=True)
        for name in ("batch", "generator"):
            shutil.copyfile(work / name / "report.json", evidence / f"{name}.json")


if __name__ == "__main__":
    main()

"""Reproduce the source defect and reviewed repair with the real validator."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import runpy
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from localeguard.kosit import FIXTURES, ValidationError
from localeguard.xrechnung import CII_FIXTURE, compare


def reproduce(toolchain: Path, out: Path) -> int:
    with ZipFile(BytesIO(FIXTURES.read(toolchain))) as archive:
        template = archive.read(CII_FIXTURE)
    here = Path(__file__).resolve().parent
    with TemporaryDirectory(prefix="localeguard-generator-") as directory:
        root = Path(directory)
        before, after = root / "before", root / "after"
        before.mkdir()
        after.mkdir()
        source = root / "buggy_generator.py"
        shutil.copyfile(here / source.name, source)
        cases = {
            "buyer-present-without-order": ("04011000-12345-03", ""),
            "buyer-and-order": ("04011000-12345-03", "PO-123"),
        }
        for side in (before, after):
            if side == after:
                # This harness applies only the reviewed patch shipped with this exercise.
                subprocess.run(["git", "apply", "--no-index", str(here / "reviewed-fix.patch")],
                               cwd=root, check=True, timeout=10)
            render = runpy.run_path(str(source))["render"]
            for case_id, inputs in cases.items():
                invoice = render(template, *inputs)
                if side == after:
                    references = ET.fromstring(invoice).findall(
                        ".//{urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100}"
                        "BuyerReference"
                    )
                    if [reference.text for reference in references] != [inputs[0]]:
                        raise ValidationError("The repaired generator did not preserve the requested buyer reference")
                (side / f"{case_id}.xml").write_bytes(invoice)
        status = compare(before, after, toolchain, out)
        if status != 0:
            return status
    cases = {case["id"]: case for case in json.loads((out / "report.json").read_text())["cases"]}
    repaired = cases["buyer-present-without-order"]
    control = cases["buyer-and-order"]
    if (repaired["classification"] != "improvement" or control["classification"] != "unchanged_pass"
            or "BR-DE-15" not in {finding["rule_id"] for finding in repaired["before"]["findings"]}):
        raise ValidationError("Generator exercise did not reproduce the expected repair and control outcomes")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toolchain", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        status = reproduce(args.toolchain, args.out)
    except (OSError, ValidationError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"Generator reproduction failed: {exc}\n")
    print(f"Generator comparison reports in {args.out}")
    return status


if __name__ == "__main__":
    raise SystemExit(main())

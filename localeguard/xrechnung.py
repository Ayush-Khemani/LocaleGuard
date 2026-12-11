"""Compare before/after batches using the same pinned KoSIT runtime."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from .kosit import (
    CONFIG, FIXTURES, MAX_INVOICE_BYTES, MAX_REPORT_BYTES, VALIDATOR, ValidationError,
    parse_report, preflight_xml,
)

TRANSITIONS = {
    ("pass", "pass"): "unchanged_pass",
    ("pass", "fail"): "regression",
    ("fail", "pass"): "improvement",
    ("fail", "fail"): "persistent_failure",
}


def install(directory: Path, with_fixtures: bool) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for asset in (VALIDATOR, CONFIG, FIXTURES) if with_fixtures else (VALIDATOR, CONFIG):
        asset.install(directory)


def _xml_files(directory: Path) -> dict[str, Path]:
    invoices = {}
    for path in sorted(directory.iterdir()):
        if path.suffix.lower() != ".xml":
            continue
        if path.is_symlink() or not path.is_file():
            raise ValidationError(f"Invoice must be a regular file: {path.name}")
        if not path.stem.isprintable():
            raise ValidationError("Invoice names must contain printable characters")
        if path.stem in invoices:
            raise ValidationError(f"Duplicate invoice case ID: {path.stem}")
        invoices[path.stem] = path
    return invoices


def _run_batch(files: dict[str, Path], runtime: Path, scratch: Path, raw_dir: Path, timeout: int) -> dict:
    scratch.mkdir()
    raw_dir.mkdir(parents=True)
    results = {}
    staged = {}
    for index, (case_id, invoice) in enumerate(files.items(), start=1):
        details = {"file": invoice.name, "sha256": None, "raw_report": None}
        try:
            with invoice.open("rb") as source:
                data = source.read(MAX_INVOICE_BYTES + 1)
            if len(data) > MAX_INVOICE_BYTES:
                raise ValidationError("Invoice exceeds the 4 MiB limit")
            details["sha256"] = sha256(data).hexdigest()
            preflight_xml(data)
            name = f"invoice-{index:06d}.xml"
            (scratch / name).write_bytes(data)
            staged[case_id] = name
        except (OSError, ValidationError) as exc:
            details.update(status="error", reason=str(exc) if isinstance(exc, ValidationError) else "Cannot read invoice")
        results[case_id] = details

    if not staged:
        return results

    config = runtime / "config"
    command = [
        "java", "-Xmx512m", "-Djavax.xml.accessExternalDTD=", "-Djavax.xml.accessExternalSchema=",
        "-Djavax.xml.accessExternalStylesheet=", "-jar", str(runtime / VALIDATOR.filename),
        "-s", str(config / "scenarios.xml"), "-r", str(config), "-o", str(raw_dir),
        *staged.values(),
    ]
    environment = {key: os.environ[key] for key in ("PATH", "SystemRoot", "WINDIR") if key in os.environ}
    runtime_error = None
    process_status = None
    try:
        completed = subprocess.run(command, cwd=scratch, env=environment, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout)
        # KoSIT's positive exit status counts rejected documents. Assess each
        # structured report and use the process status to diagnose missing ones.
        process_status = completed.returncode
        if process_status < 0:
            runtime_error = f"KoSIT was terminated by signal {-process_status}"
    except OSError:
        runtime_error = "Could not start Java. Install Java 11 or later"
    except subprocess.TimeoutExpired:
        runtime_error = f"KoSIT exceeded the {timeout}-second batch timeout"

    for case_id, name in staged.items():
        details = results[case_id]
        raw = raw_dir / f"{Path(name).stem}-report.xml"
        if raw.is_file():
            details["raw_report"] = f"raw/{raw_dir.name}/{raw.name}"
        try:
            if runtime_error:
                raise ValidationError(runtime_error)
            if details["raw_report"] is None:
                raise ValidationError(f"KoSIT produced no report for this invoice (exit {process_status})")
            with raw.open("rb") as stream:
                data = stream.read(MAX_REPORT_BYTES + 1)
            if len(data) > MAX_REPORT_BYTES:
                raise ValidationError("KoSIT report exceeds the parsing limit")
            details.update(parse_report(data))
        except (OSError, ValidationError) as exc:
            details.update(status="error", reason=str(exc) if isinstance(exc, ValidationError) else "Cannot read KoSIT report")
    return results


def _classification(before: dict | None, after: dict | None) -> str:
    if before is None:
        return "only_after"
    if after is None:
        return "only_before"
    return TRANSITIONS.get((before["status"], after["status"]), "evaluation_error")


def _render(report: dict) -> str:
    rows = ["LocaleGuard XRechnung regression review", ""]
    for case in report["cases"]:
        rows.append(f"{case['id']}  {case['classification']}")
        for side in ("before", "after"):
            record = case[side]
            if record is None:
                continue
            rows.append(f"  {side}  {record['status']}")
            if "reason" in record:
                rows.append(f"    {record['reason']}")
            for finding in record.get("findings", ()):
                rows.append(f"    {finding['severity'] or 'unknown'} {finding['rule_id'] or 'unavailable'}"
                            f"  {finding['message']}")
                rows.append(f"      XPath  {finding['xpath'] or 'unavailable'}")
    rows.extend(("", "Verdict  " + report["verdict"]))
    return "\n".join(rows) + "\n"


def compare(before: Path, after: Path, toolchain: Path, out: Path, timeout: int = 120) -> int:
    before_files, after_files = _xml_files(before), _xml_files(after)
    if not (before_files or after_files):
        raise ValidationError("No XML invoices found in either batch")
    if timeout < 1:
        raise ValidationError("Timeout must be a positive number of seconds")
    jar = VALIDATOR.read(toolchain)
    config = CONFIG.read(toolchain)
    out = out.resolve()
    out.mkdir(mode=0o700, parents=True)

    with TemporaryDirectory(prefix="localeguard-xrechnung-") as directory:
        runtime = Path(directory)
        (runtime / VALIDATOR.filename).write_bytes(jar)
        with ZipFile(BytesIO(config)) as archive:
            # The archive's exact bytes were verified against the pinned upstream release.
            archive.extractall(runtime / "config")
        sides = {
            side: _run_batch(files, runtime, runtime / side, out / "raw" / side, timeout)
            for side, files in (("before", before_files), ("after", after_files))
        }

    summary = dict.fromkeys((*TRANSITIONS.values(), "only_before", "only_after", "evaluation_error"), 0)
    rows = []
    for case_id in sorted(before_files.keys() | after_files.keys()):
        original, candidate = (sides[side].get(case_id) for side in ("before", "after"))
        classification = _classification(original, candidate)
        summary[classification] += 1
        rows.append({"id": case_id, "classification": classification, "before": original, "after": candidate})

    errors = any(result["status"] == "error" for side in sides.values() for result in side.values())
    needs_review = any(summary[key] for key in ("regression", "only_before", "only_after"))
    verdict = "incomplete" if errors else "review_required" if needs_review else "no_new_rejections"
    report = {
        "schema_version": 1, "verdict": verdict,
        "validator": {"version": VALIDATOR.tag, "sha256": VALIDATOR.sha256},
        "configuration": {"version": CONFIG.tag, "sha256": CONFIG.sha256},
        "summary": summary, "cases": rows,
    }
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "report.txt").write_text(_render(report), encoding="utf-8")
    return 2 if errors else int(needs_review)


CII_FIXTURE = "instances/standard/01.01a-INVOICE_uncefact.xml"
UBL_FIXTURE = "instances/standard/01.01a-INVOICE_ubl.xml"


def demo(toolchain: Path, out: Path) -> int:
    """Run a public example without re-distributing the KoSIT source fixtures."""
    assets = FIXTURES.read(toolchain)
    with TemporaryDirectory(prefix="localeguard-demo-") as directory, ZipFile(BytesIO(assets)) as archive:
        root = Path(directory)
        before, after = root / "before", root / "after"
        before.mkdir()
        after.mkdir()
        cii, ubl = archive.read(CII_FIXTURE), archive.read(UBL_FIXTURE)
        reference = b"<ram:BuyerReference>04011000-12345-03</ram:BuyerReference>"
        if cii.count(reference) != 1:
            raise ValidationError("The pinned CII fixture no longer has the expected buyer reference")
        defective = cii.replace(reference, b"", 1)
        for path, invoices in (
            (before, {"buyer-reference-regression": cii, "buyer-reference-fixed": defective,
                      "persistent": defective, "unchanged-ubl": ubl}),
            (after, {"buyer-reference-regression": defective, "buyer-reference-fixed": cii,
                     "persistent": defective, "unchanged-ubl": ubl, "only-after": ubl}),
        ):
            for case_id, data in invoices.items():
                (path / f"{case_id}.xml").write_bytes(data)
        status = compare(before, after, toolchain, out)
    provenance = {
        "source": FIXTURES.url, "sha256": FIXTURES.sha256,
        "fixtures": [CII_FIXTURE, UBL_FIXTURE],
        "mutation": "Remove the CII BuyerReference element (BT-10)",
    }
    (out / "fixture-provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    return status

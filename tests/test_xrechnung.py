import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from localeguard.kosit import ValidationError, parse_report, preflight_xml


def report_xml(decision: str, scenario: str, findings: str = "") -> bytes:
    return f"""<rep:report xmlns:rep="http://www.xoev.de/de/validator/varl/1"
                  xmlns:s="http://www.xoev.de/de/validator/framework/1/scenarios">
      <rep:engine><rep:name>KoSIT Validator 1.6.3</rep:name></rep:engine>
      <rep:scenarioMatched><s:scenario><s:name>{scenario}</s:name></s:scenario>
        <rep:validationStepResult id="val-sch.2" valid="false">{findings}</rep:validationStepResult>
      </rep:scenarioMatched>
      <rep:assessment>{decision}</rep:assessment>
    </rep:report>""".encode()


class KositReportTests(unittest.TestCase):
    def test_acceptance_and_emitted_locations(self):
        findings = """<rep:message code="BR-DE-TMP-32" level="information">  Note  </rep:message>
            <rep:message xpathLocation="/Invoice" level="warning">Check here</rep:message>"""
        result = parse_report(report_xml("<rep:accept/>", "EN16931 XRechnung (CII)", findings))
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["findings"], [
            {"step": "val-sch.2", "rule_id": "BR-DE-TMP-32", "severity": "information",
             "xpath": None, "message": "Note"},
            {"step": "val-sch.2", "rule_id": None, "severity": "warning",
             "xpath": "/Invoice", "message": "Check here"},
        ])

    def test_unknown_profile_and_ambiguous_decision(self):
        report = report_xml("<rep:accept/>", "EN16931 (CII)")
        self.assertEqual(parse_report(report)["status"], "error")
        with self.assertRaisesRegex(ValidationError, "unambiguous"):
            parse_report(report_xml("<rep:accept/><rep:reject/>", "EN16931 XRechnung (CII)"))

    def test_rejects_doctype_in_multiple_encodings_and_xinclude(self):
        for document in (
            b"<!DOCTYPE Invoice><Invoice/>",
            "<!DOCTYPE Invoice><Invoice/>".encode("utf-16"),
            b'<Invoice><xi:include xmlns:xi="http://www.w3.org/2001/XInclude"/></Invoice>',
            b"<Invoice>",
            b'<?xml version="1.0" encoding="invalid"?><Invoice/>',
        ):
            with self.subTest(document=document), self.assertRaises(ValidationError):
                preflight_xml(document)


@unittest.skipUnless(os.environ.get("LOCALEGUARD_KOSIT_DIR"), "set LOCALEGUARD_KOSIT_DIR for KoSIT integration")
class KositIntegrationTests(unittest.TestCase):
    def command(self, *args: str | Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-m", "localeguard", *args, "--toolchain", os.environ["LOCALEGUARD_KOSIT_DIR"]],
            capture_output=True, timeout=180, text=True,
        )

    def test_public_demo_classifications_and_raw_report(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "demo"
            run = self.command("xrechnung-demo", "--out", output)
            self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
            report = json.loads((output / "report.json").read_text())
            expected = {
                "buyer-reference-fixed": "improvement",
                "buyer-reference-regression": "regression",
                "only-after": "only_after",
                "persistent": "persistent_failure",
                "unchanged-ubl": "unchanged_pass",
            }
            self.assertEqual({row["id"]: row["classification"] for row in report["cases"]}, expected)
            regression = report["cases"][1]
            rejection = regression["after"]
            errors = [finding for finding in rejection["findings"] if finding["severity"] == "error"]
            self.assertEqual([finding["rule_id"] for finding in errors], ["BR-DE-15"])
            self.assertIn("CrossIndustryInvoice", errors[0]["xpath"])
            self.assertNotEqual(regression["before"]["sha256"], rejection["sha256"])
            self.assertEqual(parse_report((output / rejection["raw_report"]).read_bytes())["status"], "fail")
            self.assertIn("BR-DE-15", (output / "report.txt").read_text())
            self.assertTrue((output / "fixture-provenance.json").is_file())

    def test_unsafe_input_is_incomplete_and_duplicate_ids_rejected(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            before, after = base / "before", base / "after"
            before.mkdir()
            after.mkdir()
            for path in (before, after):
                (path / "invoice.xml").write_bytes(b"<!DOCTYPE Invoice><Invoice/>")
            output = base / "out"
            run = self.command("xrechnung-compare", "--before", before, "--after", after, "--out", output)
            self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
            report = json.loads((output / "report.json").read_text())
            self.assertEqual(report["cases"][0]["classification"], "evaluation_error")
            self.assertIsNone(report["cases"][0]["before"]["raw_report"])
            (before / "invoice.XML").touch()
            run = self.command("xrechnung-compare", "--before", before, "--after", after, "--out", base / "duplicate")
            self.assertEqual(run.returncode, 2)
            self.assertIn("Duplicate invoice case ID", run.stderr)

    def test_reviewed_source_fix_repairs_invoice_and_preserves_control(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "generator"
            run = subprocess.run(
                [sys.executable, "-m", "examples.xrechnung_generator.reproduce", "--out", output,
                 "--toolchain", os.environ["LOCALEGUARD_KOSIT_DIR"]],
                capture_output=True, timeout=180, text=True,
            )
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            report = json.loads((output / "report.json").read_text())
            self.assertEqual(report["summary"]["improvement"], 1)
            self.assertEqual(report["summary"]["unchanged_pass"], 1)
            self.assertEqual(report["summary"]["persistent_failure"], 0)

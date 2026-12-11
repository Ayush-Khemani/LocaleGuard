import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from localeguard.evaluate import benchmark, check
from localeguard.mutations import MUTANTS, candidate
from localeguard.oracle import CASES
from localeguard.rules import Invoice, validate


class ValidatorEdgeTests(unittest.TestCase):
    def test_nonfinite_amounts_in_supported_locales(self):
        for country, currency, reference in (
            ("HU", "HUF", "HU-1"), ("DE", "EUR", "DE-1"), ("CZ", "CZK", "CZ-1")
        ):
            for value in ("NaN", "sNaN", "Infinity", "-Infinity", "-0"):
                with self.subTest(country=country, value=value):
                    invoice = Invoice(country, currency, Decimal(value), reference)
                    self.assertEqual(validate(invoice), ("invalid_amount",))

    def test_whitespace_and_error_order(self):
        for invoice, expected in (
            (Invoice("HU", "EUR", Decimal("100000"), "\t\u00a0", "\n\u00a0"),
             ("missing_reference", "invalid_currency", "missing_customer_id")),
            (Invoice("DE", "CZK", Decimal("-1"), "\t"),
             ("invalid_amount", "missing_reference", "invalid_currency", "invalid_reference_prefix")),
            (Invoice("CZ", "HUF", Decimal("0"), "\u00a0"),
             ("invalid_amount", "missing_reference", "invalid_currency", "short_reference")),
            (Invoice("XX", "", Decimal("sNaN"), ""), ("unsupported_country",)),
            (Invoice("DE", "EUR", Decimal("1"), " DE-1 "), ("invalid_reference_prefix",)),
            (Invoice("CZ", "CZK", Decimal("1"), "\t1234 "), ()),
            (Invoice("HU", "HUF", Decimal("100000"), "HU-1", " C "), ()),
        ):
            with self.subTest(invoice=invoice):
                self.assertEqual(validate(invoice), expected)

    def test_malformed_fields_fail_consistently(self):
        invoice = Invoice("HU", "HUF", Decimal("1"), "HU-1")
        for field, value in (
            ("country", []), ("currency", None), ("amount", 1.0),
            ("reference", b"HU-1"), ("customer_id", None),
        ):
            with self.subTest(field=field):
                with self.assertRaisesRegex(TypeError, rf"invoice\.{field}"):
                    validate(replace(invoice, **{field: value}))
        with self.assertRaisesRegex(TypeError, "invoice must be an Invoice"):
            validate({})

    def test_original_policy_disables_hungarian_threshold(self):
        invoice = Invoice("HU", "EUR", Decimal("100000"), "")
        self.assertEqual(validate(invoice, new_policy=False), ("missing_reference", "invalid_currency"))

class VerificationTests(unittest.TestCase):
    def test_reference_passes(self):
        self.assertEqual(check(validate)["failures"], [])

    def test_original_policy_diff_is_local(self):
        for c in CASES:
            if c.invoice.country != "HU":
                self.assertEqual(validate(c.invoice, new_policy=False), validate(c.invoice))

    def test_every_seeded_fault_is_detected(self):
        for name in MUTANTS:
            with self.subTest(name=name):
                self.assertTrue(check(lambda i: candidate(name, i))["failures"])

    def test_smoke_misses_some_faults(self):
        result = benchmark()
        self.assertLess(result["summary"]["smoke"]["detected"], result["summary"]["full"]["detected"])
        self.assertEqual(result["ai_runs"], 0)
        self.assertTrue(result["summary"]["full"]["correct_candidate_passes"])

    def test_cli_reports_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"report.json"
            subprocess.run([sys.executable,"-m","localeguard","benchmark","--out",str(path)],check=True,capture_output=True)
            self.assertEqual(json.loads(path.read_text())["experiment"], "curated_fault_injection")
        proc = subprocess.run([sys.executable,"-m","localeguard","check","--candidate","cross_country_id"],capture_output=True)
        self.assertEqual(proc.returncode, 1)
        proc = subprocess.run([sys.executable, "-m", "localeguard", "check"], capture_output=True)
        self.assertEqual(proc.returncode, 0)
        proc = subprocess.run(
            [sys.executable, "-m", "localeguard", "check", "--candidate", "unknown"], capture_output=True
        )
        self.assertEqual(proc.returncode, 2)

    def test_invalid_candidate_result_is_serializable(self):
        for result in (None, "missing_customer_id", [], (object(),)):
            with self.subTest(result=result):
                report = check(lambda invoice: result, CASES[:1])
                self.assertEqual(report["passed"], 0)
                self.assertEqual(report["failures"][0]["error"], "invalid_candidate_result")
                json.dumps(report)

    def test_candidate_exception_is_reported_by_type(self):
        def faulty(invoice):
            raise RuntimeError("private diagnostic detail")

        report = check(faulty, CASES[:1])
        self.assertEqual(report["failures"][0]["error"], "RuntimeError")
        self.assertNotIn("private diagnostic detail", json.dumps(report))

    def test_case_ids_unique(self):
        self.assertEqual(len({c.id for c in CASES}), len(CASES))

if __name__ == "__main__":
    unittest.main()

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from localeguard import source_calibration
from localeguard.evaluate import check
from localeguard.impact import change_impact
from localeguard.oracle import CASES
from localeguard.rules import validate


class SourceCalibrationTests(unittest.TestCase):
    def test_tampered_catalog_is_rejected_before_applying_patches(self):
        cases = (
            ("manifest.json", "bundled manifest"),
            ("rules.py.txt", "frozen validator source"),
            ("hu_threshold_exclusive.patch", "hu_threshold_exclusive patch"),
        )
        for filename, label in cases:
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as directory:
                catalog = Path(directory) / "catalog"
                shutil.copytree(source_calibration.CATALOG, catalog)
                path = catalog / filename
                path.write_bytes(path.read_bytes() + b"\n")
                with patch.object(source_calibration, "CATALOG", catalog), patch.object(
                    source_calibration, "_apply_patch"
                ) as apply_patch:
                    with self.assertRaisesRegex(source_calibration.CalibrationError, label):
                        source_calibration.source_benchmark()
                    apply_patch.assert_not_called()

    @unittest.skipUnless(shutil.which("git"), "source calibration requires Git")
    def test_reports_fixture_failures_for_each_reviewed_source_diff(self):
        report = source_calibration.source_benchmark()
        self.assertEqual(report["experiment"], "curated_source_mutation")
        self.assertEqual(report["ai_runs"], 0)
        self.assertEqual(report["summary"]["smoke"]["detected"], 0)
        self.assertEqual(report["summary"]["full"]["detected"], 6)
        expected_cases = {
            "correct": [],
            "hu_threshold_exclusive": ["hu-boundary", "hu-whitespace"],
            "hu_threshold_lowered": ["hu-below"],
            "de_customer_id_leak": ["de-high"],
            "de_missing_prefix_check": ["de-prefix"],
            "cz_missing_length_check": ["cz-short"],
            "shared_zero_accepted": ["zero"],
        }
        actual_cases = {}
        for candidate in report["candidates"]:
            failures = candidate["full"]["failures"]
            self.assertTrue(all("actual" in failure for failure in failures))
            actual_cases[candidate["candidate"]] = [failure["case"] for failure in failures]
        self.assertEqual(actual_cases, expected_cases)

    @unittest.skipUnless(shutil.which("git"), "source calibration requires Git")
    def test_impact_distinguishes_targeted_and_unintended_changes(self):
        report = source_calibration.source_benchmark()
        self.assertEqual(report["schema_version"], 2)
        self.assertRegex(report["provenance"]["oracle_sha256"], r"^[0-9a-f]{64}$")
        impacts = {row["candidate"]: row["impact"] for row in report["candidates"]}
        reference = impacts["correct"]["locales"]
        self.assertTrue(reference["HU"]["targeted"])
        self.assertEqual(reference["HU"]["intended_changes"], 3)
        for country in ("DE", "CZ", "XX"):
            self.assertFalse(reference[country]["targeted"])
            self.assertEqual(reference[country]["unchanged"], reference[country]["cases"])

        self.assertEqual(impacts["hu_threshold_exclusive"]["locales"]["HU"]["missed_changes"], 2)
        self.assertEqual(impacts["hu_threshold_lowered"]["locales"]["HU"]["unintended_changes"], 1)
        leak = impacts["de_customer_id_leak"]
        self.assertEqual(leak["locales"]["DE"]["unintended_changes"], 1)
        de_changes = [change for change in leak["changes"] if change["country"] == "DE"]
        self.assertEqual(de_changes, [{
            "case": "de-high", "country": "DE", "before": [], "expected": [],
            "actual": ["missing_customer_id"], "classification": "unintended_changes",
        }])

    def test_evaluation_error_does_not_count_as_an_observed_change(self):
        cases = CASES[:1]
        original = {case.id: validate(case.invoice, new_policy=False) for case in cases}
        impact = change_impact(cases, original, check(lambda invoice: None, cases), frozenset({"HU"}))
        self.assertEqual(impact["changes"][0]["error"], "invalid_candidate_result")
        counts = impact["locales"]["HU"]
        self.assertEqual(counts["evaluation_errors"], 1)
        self.assertEqual(counts["intended_changes"], 0)
        self.assertEqual(counts["unintended_changes"], 0)

    @unittest.skipUnless(shutil.which("git"), "source calibration requires Git")
    def test_cli_writes_identical_reports_and_rejects_external_patch(self):
        with tempfile.TemporaryDirectory() as directory:
            outputs = [Path(directory) / name for name in ("first.json", "second.json")]
            for output in outputs:
                result = subprocess.run(
                    [sys.executable, "-m", "localeguard", "source-benchmark", "--out", str(output)],
                    capture_output=True, check=True,
                )
                self.assertIn(b"full  6/6", result.stdout)
            self.assertEqual(outputs[0].read_bytes(), outputs[1].read_bytes())

        rejected = subprocess.run(
            [sys.executable, "-m", "localeguard", "source-benchmark", "--patch", "other.patch"],
            capture_output=True,
        )
        self.assertEqual(rejected.returncode, 2)

    @unittest.skipUnless(shutil.which("git"), "source calibration requires Git")
    def test_details_show_patch_locale_and_case_with_unchanged_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            command = [sys.executable, "-m", "localeguard", "source-benchmark", "--out", str(path)]
            summary = subprocess.run(command, capture_output=True, check=True, text=True)
            report = path.read_bytes()
            detailed = subprocess.run([*command, "--details"], capture_output=True, check=True, text=True)
            self.assertEqual(path.read_bytes(), report)
        self.assertNotIn("de-high", summary.stdout)
        self.assertIn("localeguard/source_fixtures/de_customer_id_leak.patch", detailed.stdout)
        self.assertIn("DE (unaffected, 5 cases)  4 unchanged, 1 unintended change", detailed.stdout)
        self.assertIn(
            "de-high (unintended change)  before [no errors]"
            "  expected [no errors]  actual [missing_customer_id]",
            detailed.stdout,
        )

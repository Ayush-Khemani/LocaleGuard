import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from localeguard import source_calibration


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

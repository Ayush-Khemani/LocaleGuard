import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from localeguard.evaluate import benchmark, check
from localeguard.mutations import MUTANTS, candidate
from localeguard.oracle import CASES
from localeguard.rules import validate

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

    def test_case_ids_unique(self):
        self.assertEqual(len({c.id for c in CASES}), len(CASES))

if __name__ == "__main__":
    unittest.main()

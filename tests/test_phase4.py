"""Offline checks for the scheduled denominator and paired direction in the P0 report."""
import json
import runpy
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = runpy.run_path(str(ROOT / "scripts/analyze-p0.py"))
RUNS = ROOT / "results/phase4/p0-01"


class PhaseFourTests(unittest.TestCase):
    def test_archived_results_reproduce(self):
        rows = ANALYSIS["read_campaign"](RUNS, False)
        summary = ANALYSIS["summarize"](rows)
        archived = json.loads((ROOT / "results/processed/p0-01/summary.json").read_text())
        self.assertEqual(summary, archived)
        self.assertEqual(len(rows), 30)
        pairs = summary["paired_cases"]
        self.assertEqual(sum(map(len, pairs.values())), 10)
        self.assertEqual(summary["C_minus_B_pp"], 10 * (len(pairs["C_only"]) - len(pairs["B_only"])))
        for arm in ("A", "B", "C"):
            with self.subTest(arm=arm):
                subset = [row for row in rows if row["strategy"] == arm]
                self.assertEqual(len(subset), 10)
                self.assertEqual(summary["arms"][arm]["verified"], sum(r["status"] == "verified" for r in subset))
                self.assertEqual(sum(r["input_tokens"] + r["output_tokens"] for r in subset),
                                 summary["arms"][arm]["tokens"])

    def test_missing_records_are_detected(self):
        with tempfile.TemporaryDirectory() as folder:
            partial = Path(folder)
            (partial / "manifest.json").write_bytes((RUNS / "manifest.json").read_bytes())
            with self.assertRaisesRegex(ValueError, "Missing or unexpected"):
                ANALYSIS["read_campaign"](partial, False)

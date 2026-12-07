import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from vericode.campaign import check_freeze, run_case
from vericode.engine import repair
from vericode.execution import ROOT
from vericode.fixture import public_context

CASE = ROOT / "benchmark/cases/interval-contact"
CONFIG = json.loads((ROOT / "configs/phase3-pilot.json").read_text())


class Replay:
    def __init__(self, answers):
        self.answers = iter(answers)
        self.payloads = []

    def complete(self, messages, seed):
        self.payloads.append(json.loads(messages[1]["content"]))
        return {"answer": next(self.answers), "usage": {"prompt_tokens": 1,
                "completion_tokens": 1, "total_tokens": 2}}


class StaticFeedbackTests(unittest.TestCase):
    @patch("vericode.engine.evaluate", return_value={"status": "passed", "passed": 3, "total": 3})
    def test_only_intervention_and_fresh_second_prompt(self, _):
        public = public_context(CASE / "public")
        reference = (CASE / "evaluation/reference.py").read_text()
        answers = [reference, "malformed", "DONE"]
        agents = {}
        scans = []

        def analyze(source):
            scans.append(source)
            return {"findings": [{"rule": "initial"}] if len(scans) == 1 else []}

        for arm in ("B", "C"):
            model = Replay(answers)
            agents[arm] = model
            run = {"turns": [], "strategy": arm, "seed": 17}
            repair(run, public, "touches", model, CONFIG["worker"], lambda: None, analyze)
            self.assertEqual(run["candidate"], reference)
            self.assertEqual(len(run["turns"]), 3)
        self.assertEqual(scans, [public["solution.py"], reference])
        for index, (b, c) in enumerate(zip(agents["B"].payloads, agents["C"].payloads, strict=True)):
            self.assertEqual(c.pop("static_findings"), [{"rule": "initial"}] if index == 0 else [])
            self.assertEqual(b, c)

    @patch("vericode.campaign.sonar.scan", side_effect=RuntimeError("scanner unavailable"))
    def test_scanner_failure_preserved_without_inference(self, _):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "result.json"
            model = Replay([])
            status = run_case(path, CASE.name, "C", 17, CONFIG, model)
            self.assertEqual(status, "scanner_error")
            self.assertFalse(model.payloads)
            self.assertIn("scanner unavailable", json.loads(path.read_text())["error"])

    def test_missing_diagnostic_source_fails_closed(self):
        with self.assertRaisesRegex(RuntimeError, "requires live"):
            repair({"strategy":"C","seed":17,"turns":[]}, public_context(CASE / "public"),
                   "touches", Replay([]), CONFIG["worker"], lambda: None)

    def test_pilot_records_and_source_identity(self):
        directory = ROOT / "results/phase3/comparative-01"
        manifest = json.loads((directory / "manifest.json").read_text())
        ids = set()
        for case, arm, seed in manifest["schedule"]:
            run = json.loads((directory / f"{case}-{arm}-{seed}.json").read_text())
            self.assertIn(run["status"], ("verified", "failed_acceptance"))
            source = (ROOT / "benchmark/cases" / case / "public/solution.py").read_text()
            current = run.get("baseline_scan")
            for turn in run["turns"]:
                payload = json.loads(turn["messages"][1]["content"])
                self.assertEqual(payload["source"], source)
                if arm == "C":
                    self.assertEqual(hashlib.sha256(source.encode()).hexdigest(), current["source_sha256"])
                    self.assertEqual(payload["static_findings"], current["findings"])
                else:
                    self.assertNotIn("static_findings", payload)
                if turn["action"] == "patch":
                    source = turn["source"]
                    current = turn.get("scan")
            self.assertEqual(run["final_scan"]["source_sha256"], hashlib.sha256(source.encode()).hexdigest())
            snapshots = [run["baseline_scan"], *(t["scan"] for t in run["turns"] if "scan" in t)] if arm == "C" else [run["final_scan"]]
            for snapshot in snapshots:
                self.assertNotIn(snapshot["analysis_id"], ids)
                ids.add(snapshot["analysis_id"])

    def test_freeze_change_refused(self):
        cfg = {"kind": "confirmatory"}
        with self.assertRaisesRegex(ValueError, "require a freeze"):
            check_freeze({"config": cfg})
        cfg["freeze"] = "benchmark/manifests/p0-freeze.json"
        with self.assertRaisesRegex(ValueError, "differ"):
            check_freeze({"config": cfg})

import hashlib
import json
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from vericode import fixture, pilot, sonar


class PilotTest(unittest.TestCase):
    def setUp(self):
        self.context = fixture.public_context(pilot.CASE / "public")
        self.source = self.context["solution.py"]
        self.hidden = runpy.run_path(str(pilot.CASE / "evaluation/hidden.py"))["cases"]

    def test_independent_acceptance(self):
        original = fixture.scores(self.source, self.context, self.hidden)
        reference = (pilot.CASE / "evaluation/reference.py").read_text()
        correct = fixture.scores(reference, self.context, self.hidden)
        for suite in ("visible", "hidden"):
            self.assertLess(original[suite]["passed"], original[suite]["total"])
            self.assertEqual(correct[suite]["passed"], correct[suite]["total"])
        self.assertEqual(correct["hidden"]["total"], 784)

    def test_visible_pass_can_fail_hidden(self):
        source = fixture.patched(self.source, "a <= d and (c <= a or b == c)")
        s = fixture.scores(source, self.context, self.hidden)
        self.assertEqual(s["visible"]["passed"], 3)
        self.assertLess(s["hidden"]["passed"], s["hidden"]["total"])

    def test_archived_candidates_and_snapshots(self):
        reference = (pilot.CASE / "evaluation/reference.py").read_text()
        for filename in ("attempt-01.json", "replay-01.json"):
            with self.subTest(filename=filename):
                run = json.loads((pilot.ROOT / "results/pilot" / filename).read_text())
                candidate = fixture.patched(self.source, run["completion"]["answer"])
                self.assertEqual(candidate, run["candidate_source"])
                score = fixture.scores(candidate, self.context, self.hidden)
                self.assertEqual(score, run["candidate_scores"])
                verified = all(s["passed"] == s["total"] for s in score.values())
                self.assertEqual(verified, run["candidate_status"] == "verified")
                snapshots = [(self.source, "before"), (candidate, "candidate_scan"),
                             (reference, "reference_scan")]
                for source, key in snapshots:
                    self.assertEqual(hashlib.sha256(source.encode()).hexdigest(),
                                     run[key]["source_sha256"])
                self.assertEqual(len({run[key]["analysis_id"] for _, key in snapshots}), 3)

    def test_expression_boundary(self):
        for reply in ("open('x')", "a.__class__", "True", "a**b", "x < b",
                      "a\nimport os", "a " * 200):
            with self.subTest(reply=reply), self.assertRaises((SyntaxError, ValueError)):
                fixture.patched(self.source, reply)

    def test_symlink_denied(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "task.txt").symlink_to(pilot.CASE / "evaluation/reference.py")
            with self.assertRaises(ValueError):
                fixture.public_context(root)

    @patch("vericode.provider.urlopen")
    def test_exact_payload_boundary(self, open_request):
        config = json.loads((pilot.ROOT / "configs/pilot.json").read_text())
        response = {"choices": [{"message": {"content": "a<b"}, "finish_reason": "stop"}],
                    "model": config["model"], "usage": {}}
        open_request.return_value.__enter__.return_value.read.return_value = json.dumps(response)
        self.context["evaluation/hidden.py"] = "PRIVATE_CANARY"
        pilot.ask(self.context, [], config)
        request = open_request.call_args.args[0]
        self.assertNotIn(b"PRIVATE_CANARY", request.data)
        payload = json.loads(json.loads(request.data)["messages"][1]["content"])
        self.assertEqual(payload, {"examples": json.loads(self.context["visible.json"]),
                         "source": self.source, "task": self.context["task.txt"], "findings": []})
        self.assertEqual(request.full_url, pilot.MODEL_API + "/v1/chat/completions")

    @patch("vericode.provider.urlopen")
    def test_spending_guard_precedes_request(self, open_request):
        with self.assertRaises(ValueError):
            pilot.ask(self.context, [], {"max_spend_usd": 1})
        open_request.assert_not_called()

    @patch.dict(os.environ, SONAR_TOKEN="test-only")
    @patch("vericode.sonar.get")
    @patch("vericode.sonar.subprocess.run")
    def test_stale_snapshot_rejected(self, execute, get):
        def submit(command, *, cwd, **kwargs):
            report = cwd / ".scannerwork"
            report.mkdir()
            (report / "report-task.txt").write_text("ceTaskId=task-1\n")
            return MagicMock(returncode=0)
        execute.side_effect = submit
        get.side_effect = [{"task": {"status": "SUCCESS", "analysisId": "new"}},
                           {"analyses": [{"key": "old"}]}]
        with self.assertRaisesRegex(RuntimeError, "Latest analysis"):
            sonar.scan(self.source, "vericode-test")

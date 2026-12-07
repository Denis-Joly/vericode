import copy
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from vericode.campaign import campaign, run_case
from vericode.engine import account, repair
from vericode.execution import ROOT, RUNTIME, evaluate
from vericode.fixture import public_context
from vericode.provider import ContextLimit, LocalProvider

CONFIG = json.loads((ROOT / "configs/phase2.json").read_text())
CASE = ROOT / "benchmark/cases/interval-contact"
CONTEXT = public_context(CASE / "public")
REFERENCE = (CASE / "evaluation/reference.py").read_text()
WORKER_READY = importlib.util.find_spec("wasmtime") is not None and (RUNTIME / "python.wasm").is_file()


class Scripted:
    def __init__(self, *answers):
        self.answers = iter(answers)
        self.requests = []

    def complete(self, messages, seed):
        self.requests.append(messages)
        answer = next(self.answers)
        if isinstance(answer, Exception):
            raise answer
        return {"answer": answer, "usage": {"prompt_tokens": 20, "completion_tokens": 5,
                "total_tokens": 25}, "finish_reason": "stop", "model": "fixture", "seconds": 0}


class EngineTests(unittest.TestCase):
    def test_interrupted_request_never_repeats_inference(self):
        run = {"strategy": "A", "seed": 17, "turns": [{"state": "requesting"}]}
        model = Scripted()
        repair(run, CONTEXT, "touches", model, CONFIG["worker"], lambda: None)
        account(run)
        self.assertEqual(run["status"], "interrupted_request")
        self.assertEqual(run["unknown_usage_calls"], 1)
        self.assertFalse(model.requests)

    def test_provider_failure_and_budget(self):
        for error, status, unknown in ((OSError("unavailable"), "provider_error", 1),
                                       (ContextLimit("too long"), "context_limit", 0)):
            run = {"strategy": "B", "seed": 17, "turns": []}
            repair(run, CONTEXT, "touches", Scripted(error), CONFIG["worker"], lambda: None)
            account(run)
            self.assertEqual((run["status"], run["unknown_usage_calls"]), (status, unknown))
        with self.assertRaises(ValueError):
            LocalProvider({**CONFIG, "max_spend_usd": 1})
        with patch("vericode.provider.post_json", side_effect=[{"prompt": "text"}, {"tokens": [1]*1900}]) as api:
            with self.assertRaises(ContextLimit):
                LocalProvider(CONFIG).complete([], 17)
            self.assertEqual(api.call_count, 2)

    def test_invalid_attempts_stop_at_cap(self):
        run = {"strategy": "B", "seed": 17, "turns": []}
        repair(run, CONTEXT, "touches", Scripted("bad", "bad", "bad"), CONFIG["worker"], lambda: None)
        self.assertEqual(run["status"], "invalid_patch")
        account(run)
        self.assertEqual(run["tokens"]["total_tokens"], 75)


@unittest.skipUnless(WORKER_READY, "Run scripts/setup-worker.sh to enable real WASI tests")
class WorkerTests(unittest.TestCase):
    def run_source(self, source, expected=True, **overrides):
        return evaluate(source, "f", [{"args": [], "expected": expected}], CONFIG["worker"] | overrides)

    def test_host_files_environment_and_network(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, VERICODE_TEST_CANARY="private"):
            canary = Path(tmp) / "hidden.json"
            canary.write_text("private")
            source = f"""
def f():
    import os
    paths = [{str(canary)!r}, {str(CASE / 'evaluation/reference.py')!r},
             {str(CASE / 'evaluation/hidden.py')!r}, {str(ROOT / '.local/pilot-admin')!r}]
    for filename in paths:
        try:
            open(filename).close()
            return False
        except OSError:
            pass
    try:
        open('/runtime/lib/_vericode_probe', 'w').close()
        return False
    except OSError:
        pass
    try:
        import socket
        socket.socket()
        return False
    except (ImportError, OSError, AttributeError):
        pass
    return 'VERICODE_TEST_CANARY' not in os.environ
"""
            self.assertEqual(self.run_source(source)["status"], "passed")

    def test_resource_limits(self):
        self.assertEqual(self.run_source("def f():\n while True: pass")["status"], "fuel_limit")
        self.assertEqual(self.run_source("def f():\n import time\n time.sleep(20)",
                                         wall_seconds=2)["status"], "wall_timeout")
        result = self.run_source("def f():\n return bytearray(100 * 1024 * 1024)")
        self.assertEqual(result["failures"][0]["observed"], "MemoryError")
        self.assertEqual(self.run_source("def f():\n print('A' * 70000)\n return True")["status"],
                         "output_limit")

    def test_host_checks_types_and_rejects_missing_results(self):
        self.assertEqual(self.run_source("def f():\n return 1")["status"], "failed")
        self.assertEqual(self.run_source("def f():\n import sys\n sys.exit(0)")["status"], "invalid_output")

    def test_strategies_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            a = Scripted(CONTEXT["solution.py"])
            b = Scripted(CONTEXT["solution.py"], REFERENCE, "DONE")
            for strategy, model in (("A", a), ("B", b)):
                path = directory / (strategy + ".json")
                run_case(path, CASE.name, strategy, 17, CONFIG, model)
                record = json.loads(path.read_text())
                expected = "failed_acceptance" if strategy == "A" else "verified"
                self.assertEqual(record["status"], expected)
                self.assertEqual(record["tokens"]["total_tokens"], len(model.requests)*25)
                frozen = path.read_bytes()
                run_case(path, CASE.name, strategy, 17, CONFIG, Scripted())
                self.assertEqual(path.read_bytes(), frozen)
            self.assertEqual(a.requests[0], b.requests[0])
            feedback = json.loads(b.requests[1][1]["content"])["visible_test_feedback"]
            self.assertEqual((feedback["passed"], feedback["total"]), (2, 3))
            self.assertTrue(feedback["failures"])
            self.assertNotIn("hidden", json.dumps(b.requests))
            self.assertEqual(len(a.requests), 1)

    def test_resume_after_reply_and_keep_last_valid_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "B.json"
            reply = Scripted(REFERENCE).complete([], 17)
            run = {"strategy": "B", "seed": 17, "status": "running", "active_seconds": 0,
                   "turns": [{"state": "received", "completion": reply}]}
            path.write_text(json.dumps(run))
            model = Scripted("invalid", "invalid")
            run_case(path, CASE.name, "B", 17, CONFIG, model)
            record = json.loads(path.read_text())
            self.assertEqual(record["status"], "verified")
            self.assertEqual(record["candidate"], REFERENCE)
            self.assertEqual(len(model.requests), 2)

    @patch("vericode.campaign.model_environment", return_value={"context": 2048})
    @patch("vericode.campaign.LocalProvider")
    def test_campaign_restart_and_manifest_drift(self, provider, environment):
        cfg = copy.deepcopy(CONFIG)
        cfg["strategies"] = ["A"]
        provider.return_value = Scripted("invalid")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            first = campaign(cfg, dest)
            self.assertEqual(campaign(cfg, dest), first)
            self.assertEqual(environment.call_count, 1)
            with self.assertRaisesRegex(ValueError, "differs"):
                campaign(cfg | {"seeds": [42]}, dest)

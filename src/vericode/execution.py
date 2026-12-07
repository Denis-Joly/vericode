"""Score candidate outputs outside the WASI guest. Inputs and expectations stay separate."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKER = Path(__file__).with_name("wasi_worker.py")
RUNTIME = ROOT / ".local/wasi"


def evaluate(source: str, entrypoint: str, examples: list[dict], limits: dict,
             *, forbidden: tuple[str, ...] = (), record_outcomes: bool = False) -> dict:
    if not examples:
        raise ValueError("Cannot evaluate an empty suite")
    result = {"status": "worker_error", "passed": 0, "total": len(examples), "failures": []}
    job = {"source": source, "entrypoint": entrypoint, "inputs": [x["args"] for x in examples]}
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)
        (directory / "input").write_text(json.dumps(job))
        try:
            worker = subprocess.run(
                [sys.executable, "-I", str(WORKER), temporary, str(RUNTIME), json.dumps(limits)],
                cwd=directory, env={}, capture_output=True, timeout=limits["wall_seconds"],
            )
        except subprocess.TimeoutExpired:
            return {**result, "status": "wall_timeout"}
        output, errors = directory / "out", directory / "err"
        if any(p.exists() and p.stat().st_size >= limits["output_bytes"] for p in (output, errors)):
            return {**result, "status": "output_limit"}
        if worker.returncode:
            detail = worker.stderr.decode(errors="replace").strip().splitlines()
            raise RuntimeError("Worker setup or host failed: " + (detail[-1][:200] if detail else str(worker.returncode)))
        status = worker.stdout.decode().strip()
        if status != "ok":
            return {**result, "status": status}
        raw = output.read_bytes()
        if forbidden:
            streams = raw + b"\n" + errors.read_bytes()
            if any(marker.encode() in streams for marker in forbidden):
                return {**result, "status": "private_value_emitted"}
        outcomes = []
        try:
            rows = json.loads(raw)
            if not isinstance(rows, list) or len(rows) != len(examples):
                raise ValueError("Wrong output count")
            for row, example in zip(rows, examples, strict=True):
                if not isinstance(row, dict) or set(row) not in ({"value"}, {"error"}):
                    raise ValueError("Malformed output")
                # Compare JSON types recursively. Python otherwise equates True and 1.
                actual = json.dumps(row.get("value"), sort_keys=True, allow_nan=False)
                expected = json.dumps(example["expected"], sort_keys=True, allow_nan=False)
                passed = "value" in row and actual == expected
                outcomes.append("1" if passed else "0")
                if passed:
                    result["passed"] += 1
                elif len(result["failures"]) < 3:
                    result["failures"].append({"args": example["args"], "expected": example["expected"],
                                               "observed": (row.get("error") or actual)[:200]})
        except (ValueError, UnicodeError, RecursionError, TypeError):
            return {"status": "invalid_output", "passed": 0, "total": len(examples), "failures": []}
        if record_outcomes:
            result["outcomes"] = "".join(outcomes)
        result["status"] = "passed" if result["passed"] == len(examples) else "failed"
        return result

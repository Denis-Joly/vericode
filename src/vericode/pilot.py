"""Run one engineering smoke test. All provider and analysis traffic stays on loopback."""
import argparse
import datetime as dt
import json
import platform
import runpy
import time
import uuid
from pathlib import Path

from .fixture import patched, public_context, scores
from .provider import MODEL_API, completion, model_environment
from .sonar import get, scan

ROOT = Path(__file__).resolve().parents[2]
CASE = ROOT / "benchmark/cases/interval-contact"


def ask(context: dict[str, str], findings: list[dict], config: dict) -> dict:
    if config["max_spend_usd"] != 0:
        raise ValueError("This local-only pilot requires a zero API budget")
    messages = [
        {"role": "system", "content": "Repair the single return expression. Respond with just "
         "one Python expression using the arguments, comparisons, and boolean operators."},
        {"role": "user", "content": json.dumps({"task": context["task.txt"],
         "source": context["solution.py"], "examples": json.loads(context["visible.json"]),
         "findings": findings})},
    ]
    body = {key: config[key] for key in ("model", "temperature", "seed", "max_tokens")}
    body["messages"] = messages
    return completion(body)


def pilot(record: dict) -> None:
    context = public_context(CASE / "public")
    source = context["solution.py"]
    private = CASE / "evaluation"
    hidden = runpy.run_path(str(private / "hidden.py"))["cases"]
    reference = (private / "reference.py").read_text()
    record["fixture"] = {name: scores(code, context, hidden)
                         for name, code in [("defective", source), ("reference", reference)]}
    for suite in ("visible", "hidden"):
        bad = record["fixture"]["defective"][suite]
        good = record["fixture"]["reference"][suite]
        if not (bad["passed"] < bad["total"] and good["passed"] == good["total"] > 0):
            raise RuntimeError("Fixture failed qualification")
    record["server"] = get("/api/system/status")["version"]
    record["python_analyzer"] = next(p["version"] for p in get("/api/plugins/installed")["plugins"]
                                     if p["key"] == "python")
    record["project"] = "vericode-pilot-" + uuid.uuid4().hex
    record["model_environment"] = model_environment(record["config"])
    before = record["before"] = scan(source, record["project"])
    profile, = get("/api/qualityprofiles/search", project=record["project"], language="py")["profiles"]
    record["python_profile"] = {key: profile[key] for key in ("name", "activeRuleCount", "rulesUpdatedAt")}
    # Only the initial source, examples and its own findings can reach the model.
    model = record["completion"] = ask(context, before["findings"], record["config"])
    try:
        candidate = patched(source, model["answer"])
    except (ValueError, SyntaxError) as error:
        record["candidate_status"] = "invalid_patch"
        record["patch_error"] = type(error).__name__
    else:
        record["candidate_source"] = candidate
        score = record["candidate_scores"] = scores(candidate, context, hidden)
        record["candidate_status"] = ("verified" if all(s["passed"] == s["total"]
                                      for s in score.values()) else "failed_acceptance")
        record["candidate_scan"] = scan(candidate, record["project"])
    # A known-good reference tests diagnostic sensitivity even if the model fails.
    if record.get("candidate_source") == reference:
        after = record["candidate_scan"]
        record["reference_scan_reused_candidate"] = True
    else:
        after = scan(reference, record["project"])
    record["reference_scan"] = after
    rule = "python:S1764"
    if (not any(i["rule"] == rule for i in before["findings"])
            or any(i["rule"] == rule for i in after["findings"])
            or before["analysis_id"] == after["analysis_id"]):
        raise RuntimeError("Expected a fresh diagnostic transition for S1764")
    record["status"] = "completed"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    config = json.loads((ROOT / "configs/pilot.json").read_text())
    record = {"kind": "engineering_pilot", "case": "interval-contact", "config": config,
              "python": platform.python_version(), "started": dt.datetime.now(dt.UTC).isoformat(),
              "api_cost_usd": 0}
    start = time.monotonic()
    with args.output.open("x") as output:
        try:
            pilot(record)
        except Exception as error:
            record.update(status="infrastructure_error", error=f"{type(error).__name__}: {error}")
            raise
        finally:
            record["elapsed_seconds"] = round(time.monotonic() - start, 3)
            json.dump(record, output, indent=2)
            output.write("\n")
    print(record["status"], record["candidate_status"], args.output)


if __name__ == "__main__":
    main()

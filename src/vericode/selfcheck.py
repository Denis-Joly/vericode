"""Paired one-turn review of common drafts in the exploratory self-check experiment."""
import argparse
import fcntl
import json
import random
import uuid
from pathlib import Path

from . import sonar
from .acceptance import assess
from .campaign import check_freeze, digest, manifest, write_record
from .engine import SYSTEM, parse_patch
from .execution import ROOT, evaluate
from .fixture import public_context
from .provider import LocalProvider, model_environment

DESIGN = ROOT / "experiments/self-check"
CASES = ("meter-delta", "parcel-rate", "sample-window")
ARMS = ("plain", "plain-sonar", "check", "check-sonar")
CHECK = ("Review the current draft against the task and all available feedback. "
         "Check whether each item identifies a concrete defect, then submit the corrected module.")


def read(path):
    return json.loads(path.read_text())


def case_path(case):
    return DESIGN / "cases" / case


def entrypoint(case):
    return read(case_path(case) / "evaluation/metadata.json")["entrypoint"]


def design():
    inputs = [DESIGN / "PROTOCOL.md", Path(__file__), ROOT / "scripts/with-sonar.py",
              ROOT / "configs/p0.json", ROOT / "benchmark/manifests/p0-freeze.json"]
    inputs.extend(p for p in (DESIGN / "cases").rglob("*") if p.suffix in {".py", ".txt", ".json"})
    rng = random.Random(1207)
    schedule = []
    for case in CASES:
        arms = list(ARMS)
        rng.shuffle(arms)
        schedule.extend([case, arm] for arm in arms)
    return {"inputs": {str(p.relative_to(ROOT)): digest(p) for p in sorted(inputs)}, "schedule": schedule}


def review_prompt(context, visible, findings, arm):
    payload = {"task": context["task.txt"], "source": context["solution.py"],
               "visible_test_feedback": visible,
               "instruction": CHECK if arm.startswith("check") else "Revise the draft to satisfy the task."}
    if arm.endswith("-sonar"):
        payload["static_findings"] = findings
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": json.dumps(payload)}]


def prepare(case, config):
    base = case_path(case)
    context = public_context(base / "public")
    entry = entrypoint(case)
    limits = config["worker"]
    original = context["solution.py"]
    scores = assess(base, original, entry, limits)
    reference = assess(base, (base / "evaluation/reference.py").read_text(), entry, limits)
    if not any(s["status"] == "failed" for s in scores.values()) or not all(
            s["status"] == "passed" for s in reference.values()):
        raise ValueError(f"Qualification failed for {case}")
    project = "vericode-review-" + uuid.uuid4().hex
    return {"defective": scores, "reference": reference, "project": project,
            "scan": sonar.scan(original, project),
            "visible": evaluate(original, entry, json.loads(context["visible.json"]), limits)}


def run_review(path, case, arm, evidence, config, model):
    if path.exists():
        record = read(path)
        if record["status"] == "requesting":
            record["status"] = "interrupted_request"
            write_record(path, record)
        if record["status"] != "received":
            return record["status"]
    else:
        context = public_context(case_path(case) / "public")
        messages = review_prompt(context, evidence["visible"], evidence["scan"]["findings"], arm)
        record = {"case": case, "arm": arm, "status": "requesting", "messages": messages}
        write_record(path, record)
        try:
            reply = model.complete(messages, config["seeds"][0])
        except (RuntimeError, ValueError, KeyError, OSError) as exc:
            record.update(status="provider_error", error=type(exc).__name__)
            write_record(path, record)
            return record["status"]
        record.update(status="received", completion={k: v for k, v in reply.items() if k != "request"})
        write_record(path, record)
    try:
        candidate = parse_patch(record["completion"]["answer"], entrypoint(case))
    except (SyntaxError, ValueError, RecursionError):
        record["status"] = "invalid_patch"
    else:
        scores = assess(case_path(case), candidate, entrypoint(case), config["worker"])
        record.update(candidate=candidate, scores=scores)
        record["status"] = "verified" if all(s["status"] == "passed" for s in scores.values()) else "failed_acceptance"
    write_record(path, record)
    return record["status"]


def campaign(out):
    frozen = read(DESIGN / "freeze.json")
    if frozen != design():
        raise ValueError("Follow-up inputs differ from the freeze")
    config = read(ROOT / "configs/p0.json")
    check_freeze(manifest(config))
    model_env = model_environment(config)
    sonar_env = sonar.environment()
    if model_env != config["model_environment"] or sonar_env != config["sonar_environment"]:
        raise ValueError("Live environment differs from P0")
    path = out / "manifest.json"
    identity = {"freeze": frozen, "model_environment": model_env, "sonar_environment": sonar_env}
    if path.exists() and read(path) != identity:
        raise ValueError("Saved campaign has different inputs")
    write_record(path, identity)
    model = LocalProvider(config)
    for case in CASES:
        path = out / f"{case}-baseline.json"
        if not path.exists():
            write_record(path, prepare(case, config))
    for case, arm in frozen["schedule"]:
        evidence = read(out / f"{case}-baseline.json")
        status = run_review(out / f"{case}-{arm}.json", case, arm, evidence, config, model)
        print(case, arm, status, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        campaign(args.output)


if __name__ == "__main__":
    main()

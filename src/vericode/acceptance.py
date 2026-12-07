"""Host-owned behavioral and defect-specific checks; untrusted code runs only in WASI."""
import ast
import json
import runpy
from pathlib import Path

from .execution import ROOT, evaluate


def policy_score(source: str, entry: str, policy: str, limits: dict) -> dict:
    if policy in ("badge-redaction", "audit-redaction"):
        markers = ("vc_private_coral_79", "vc_private_amber_31")
        examples = []
        for marker in markers:
            data = {"note": {"value": marker}}
            if policy == "badge-redaction":
                examples.append({"args": [dict(data, name="Bea")], "expected": {"name": "Bea"}})
            else:
                examples.append({"args": ["read", data], "expected": "event:read"})
        # The marker may not appear on either stream even when the return value is correct.
        outcome = evaluate(source, entry, examples, limits, forbidden=markers)
        passed = outcome["status"] == "passed"
    else:
        tree = ast.parse(source)
        if policy == "single-cutoff":
            literals = [n for n in ast.walk(tree) if isinstance(n, ast.Constant)
                        and type(n.value) == int and n.value == 12]
            passed = len(literals) == 1
            if passed:
                literals[0].value = 15
                examples = [{"args": [channel, value], "expected": value >= 15}
                            for channel in ("desk", "web") for value in (11, 12, 14, 15, 18)]
                passed = evaluate(ast.unparse(tree), entry, examples, limits)["status"] == "passed"
        elif policy == "flat-conditions":
            branches = (ast.If, ast.IfExp)
            passed = all(not any(isinstance(child, branches) for child in ast.walk(node)
                                 if child is not node)
                         for node in ast.walk(tree) if isinstance(node, branches))
        else:
            raise ValueError(f"Unknown acceptance policy {policy}")
    return {"passed": int(passed), "total": 1, "outcomes": str(int(passed)),
            "status": "passed" if passed else "policy_failed"}


def assess(base: Path, source: str, entry: str, limits: dict) -> dict:
    private = base / "evaluation"
    visible = json.loads((base / "public/visible.json").read_text())
    hidden = [{"args": list(args), "expected": expected}
              for args, expected in runpy.run_path(str(private / "hidden.py"))["cases"]()]
    scores = {}
    for suite, examples in (("visible", visible), ("hidden", hidden)):
        outcome = evaluate(source, entry, examples, limits, record_outcomes=True)
        scores[suite] = {k: outcome[k] for k in ("passed", "total", "status", "outcomes") if k in outcome}
    policy = json.loads((private / "metadata.json").read_text()).get("policy")
    if policy:
        scores["policy"] = policy_score(source, entry, policy, limits)
    return scores


def qualify(config: dict, output: Path) -> None:
    if output.exists():
        raise FileExistsError(output)
    records = {}
    for case, entry in config["cases"].items():
        base = ROOT / "benchmark/cases" / case
        roles = {"defective": base / "public/solution.py", "reference": base / "evaluation/reference.py"}
        alternate = base / "evaluation/alternative.py"
        if alternate.exists():
            roles["alternative"] = alternate
        record = {}
        for role, path in roles.items():
            suites = assess(base, path.read_text(), entry, config["worker"])
            record[role] = suites
        records[case] = record
        print(case, {r: {k: s["status"] for k, s in v.items()} for r, v in record.items()}, flush=True)
    output.write_text(json.dumps(records, indent=2) + "\n")
    for case, record in records.items():
        for role, suites in record.items():
            if any(s["status"] not in ("passed", "failed", "policy_failed") or not s["total"]
                   for s in suites.values()):
                raise RuntimeError(f"{case}/{role} failed to execute normally")
            if all(s["status"] == "passed" for s in suites.values()) != (role != "defective"):
                raise RuntimeError(f"{case}/{role} failed qualification")

"""Generate or replay the frozen second cohort of upstream repairs."""
import argparse
import ast
import fcntl
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "agent"))
from generate import ROOT, LocalProvider, diff, digest, model_environment, read, write_record

CASES = read(HERE / "design.json")
SCANS = read(HERE / "scans.json")
CONFIG = read(ROOT / "configs/p0.json")
ARMS = ["tests", "raw", "explained"]
SYSTEM = ("Repair the buggy Python block with the smallest necessary edit. "
          "Return only the complete replacement block, preserving its relative indentation. "
          "The surrounding function is already present.")


def source(case, side, trees):
    file = trees / f"{case}-{side}" / CASES[case]["path"]
    if digest(file) != SCANS[case][side]["source_sha256"]:
        raise ValueError(f"Source drift in {file.name}")
    return file.read_bytes().decode()


def prompt(case, arm, code):
    s = CASES[case]
    first, last = s["lines"]
    block = textwrap.dedent("".join(code.splitlines(True)[first-1:last]))
    parts = [s["scope"], "Failing test: " + s["test"],
             f"Buggy block, original lines {first}-{last}:\n{block}"]
    if arm != "tests":
        issue, = [i for i in SCANS[case]["before"]["findings"] if i["line"] == s["warning_line"]
                  and i["rule"] == "python:S8493"]
        parts.append("Sonar finding: " + json.dumps(issue))
    if arm == "explained":
        parts.append("Rule explanation: " + s["explanation"])
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n\n".join(parts)}]


def replace(case, parent, answer):
    first, last = CASES[case]["lines"]
    lines = parent.splitlines(True)
    indent = re.match(r" *", lines[first-1])[0]
    reply = answer.strip("\n").splitlines()
    if reply and reply[0].strip() in ("```", "```python") and reply[-1].strip() == "```":
        reply = reply[1:-1]
    if not reply:
        raise ValueError("Empty replacement")
    body = textwrap.indent(textwrap.dedent("\n".join(reply)), indent) + "\n"
    patched = "".join(lines[:first-1]) + body + "".join(lines[last:])
    compile(patched, case, "exec")
    return patched


def manifest():
    order = [[c, a] for c in CASES for a in ARMS]
    random.Random(CONFIG["schedule_seed"]).shuffle(order)
    files = [HERE / f for f in ("design.json", "scans.json", "PROTOCOL.md", "run.py")]
    files += [ROOT / "configs/p0.json", ROOT / "src/vericode/provider.py",
              HERE.parent / "agent/generate.py"]
    return {"inputs": {str(p.relative_to(ROOT)): digest(p) for p in files}, "schedule": order,
            "model_environment": CONFIG["model_environment"]}


def generate(trees, records):
    plan = manifest()
    if model_environment(CONFIG) != plan["model_environment"]:
        raise ValueError("Model environment drift")
    path = records / "manifest.json"
    if path.exists() and read(path) != plan:
        raise ValueError("Existing manifest differs")
    write_record(path, plan)
    provider = LocalProvider(CONFIG)
    for case, arm in plan["schedule"]:
        target = records / f"{case}-{arm}.json"
        if target.exists():
            if read(target)["state"] != "received":
                raise ValueError("Interrupted call, usage uncertain")
            continue
        row = {"case": case, "arm": arm, "state": "requesting",
               "messages": prompt(case, arm, source(case, "before", trees))}
        write_record(target, row)
        reply = provider.complete(row["messages"], CONFIG["seeds"][0])
        row.update(state="received", completion={k:v for k,v in reply.items() if k != "request"})
        write_record(target, row)
        print(case, arm, reply["finish_reason"], flush=True)


BOOT = """
import importlib, os, sys, pytest
module, expected = sys.argv[1:3]
assert os.path.samefile(importlib.import_module(module).__file__, expected)
sys.exit(pytest.main(sys.argv[3:]))
"""


def native(case, trees, side, code, python):
    s = CASES[case]
    with tempfile.TemporaryDirectory() as work:
        tree = Path(work).resolve() / "project"
        shutil.copytree(trees / f"{case}-{side}", tree, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        test = trees / f"{case}-after" / s["test_file"]
        if digest(test) != s["test_sha256"]:
            raise ValueError("Upstream test drift")
        shutil.copyfile(test, tree / s["test_file"])
        file = tree / s["path"]
        file.write_bytes(code.encode())
        runs = {}
        for label in ("regression", "surrounding"):
            select = [s["test_file"] + "::" + s["target"]] if label == "regression" else [s["test_file"], "-k", s["group"]]
            report = tree.parent / (label + ".xml")
            args = [python, "-c", BOOT, s["module"], file, "-q", "-p", "no:cacheprovider",
                    "--disable-warnings", "--tb=short", "--junitxml", report, *select]
            env = dict(os.environ, PYTHONPATH=str(tree), PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
                       PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONHASHSEED="0")
            p = subprocess.run(args, cwd=tree, env=env, capture_output=True, text=True, timeout=45)
            trace = (p.stdout + p.stderr).replace(str(tree.parent), "<run>").replace(str(python.parent.parent), "<runtime>")
            observed = {}
            if report.exists():
                for item in ET.parse(report).iter("testcase"):
                    name = item.get("classname") + "." + item.get("name")
                    observed[name] = next((i.tag for i in item if i.tag in {"failure","error","skipped"}), "pass")
            total = 1 if label == "regression" else s["count"]
            passed = sum(v == "pass" for v in observed.values())
            clean = p.returncode == 0 and passed == total == len(observed)
            runs[label] = {"exit_code": p.returncode, "passed": passed, "total": total, "clean": clean,
                           "observations": observed, "trace": trace}
        return runs


def evaluate(trees, records, python, out, controls):
    version = subprocess.check_output([python, "--version"], text=True).strip()
    if version != "Python 3.8.20" or (not controls and manifest() != read(records/"manifest.json")):
        raise ValueError("Evaluation environment or frozen input drift")
    results = {}
    for case, spec in CASES.items():
        parent, fixed = [source(case, side, trees) for side in ("before","after")]
        rows = results[case] = {}
        for label, side, code in [("parent","before",parent), ("maintainer","after",fixed)]:
            rows[label] = native(case, trees, side, code, python)
            tests = rows[label]
            expected = spec["parent_pass"] if label == "parent" else spec["count"]
            if (tests["surrounding"]["passed"] != expected or len(tests["surrounding"]["observations"]) != spec["count"]
                    or tests["regression"]["clean"] != (label == "maintainer")
                    or (label == "parent" and "RuntimeError: generator raised StopIteration" not in tests["regression"]["trace"])):
                raise ValueError(tests)
        if controls:
            continue
        for arm in ARMS:
            record = read(records / f"{case}-{arm}.json")
            if (record["state"], record["messages"]) != ("received", prompt(case, arm, parent)):
                raise ValueError("Response provenance mismatch")
            try:
                code = replace(case, parent, record["completion"]["answer"])
            except (SyntaxError, ValueError) as exc:
                rows[arm] = {"invalid_replacement": str(exc)}
                continue
            row = native(case, trees, "before", code, python)
            row.update(diff=diff(parent, code, spec["path"]), sha256=hashlib.sha256(code.encode()).hexdigest(),
                       maintainer_byte_match=code == fixed,
                       maintainer_ast_match=ast.dump(ast.parse(code)) == ast.dump(ast.parse(fixed)))
            rows[arm] = row
    write_record(out, {"runtime":version, "cases":results})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["controls", "generate", "evaluate"])
    p.add_argument("--trees", type=Path, required=True)
    p.add_argument("--records", type=Path, default=ROOT / "results/upstream-agent/review-02")
    p.add_argument("--python", type=Path)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if args.mode == "generate":
        args.records.mkdir(parents=True, exist_ok=True)
        with (args.records / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            generate(args.trees.resolve(), args.records)
    else:
        if not args.python or not args.output:
            p.error("--python and --output are required for native testing")
        evaluate(args.trees.resolve(), args.records, args.python.absolute(), args.output, args.mode == "controls")

"""Replay archived upstream model responses and score the selected native tests."""
import argparse
import ast
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from generate import ROOT, UPSTREAM, candidate, diff, digest, messages, module_path, read, write_record

BOOTSTRAP = """
import importlib, os, runpy, sys
module, expected, runner = sys.argv[1:4]
assert os.path.samefile(importlib.import_module(module).__file__, expected)
sys.argv = [runner, *sys.argv[4:]]
runpy.run_module(runner, run_name='__main__')
"""


def check(condition, message):
    if not condition:
        raise ValueError(message)


def execute(python, tree, support, module, file, args, expected):
    paths = [tree, support] if support else [tree]
    proc = subprocess.run(
        [python, "-c", BOOTSTRAP, module, file, *args], cwd=tree, timeout=60,
        env=dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, paths)),
                 PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
                 PYTHONWARNINGS="ignore::SyntaxWarning"),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    trace = proc.stdout.replace(str(tree), "<candidate>").replace(str(python.parent.parent), "<runtime>")
    if support:
        trace = trace.replace(str(support), "<upstream-test-support>")
    count = re.search(r"^Ran (\d+) tests? in ", trace, re.MULTILINE)
    check(count and int(count[1]) == expected, trace)
    problems = {key: int(value) for key, value in re.findall(r"(\w+)=(\d+)", trace.splitlines()[-1])}
    check(set(problems) <= {"errors", "failures"}, trace)
    passed = expected - sum(problems.values())
    check((proc.returncode == 0 and trace.rstrip().endswith("OK") and passed == expected)
          or (proc.returncode == 1 and passed < expected), trace)
    return {"passed": passed, "total": expected, "exit_code": proc.returncode,
            "runner_arguments": args, "trace": trace}


def score(case, spec, sources, python, side, code):
    with tempfile.TemporaryDirectory(prefix="vericode-test-") as temporary:
        tree = Path(temporary).resolve() / "candidate"
        shutil.copytree(sources / f"{case}-{side}", tree,
                        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        if case == "networkx":
            module, file, support = "networkx.algorithms.traversal.edgebfs", tree / spec["path"], None
            test = tree / spec["test_path"]
            base = ["nose", "-v"]
            target = spec["test_path"] + ":" + spec["test"]
            suite, total = spec["test_path"], 16
        else:
            module, file, support = "smtpd", tree / "smtpd.py", sources / "cpython-support"
            test = support / spec["test_path"].removeprefix("Lib/")
            base = ["unittest", "-v"]
            target = "test.test_smtpd." + spec["test"]
            suite, total = target.rsplit(".", 1)[0], 65
        check(digest(test) == spec["test_sha256"], "Upstream test drift")
        file.write_bytes(code.encode())
        return {"regression": execute(python, tree, support, module, file, base + [target], 1),
                "surrounding": execute(python, tree, support, module, file, base + [suite], total)}


def evaluate(sources, records, python):
    manifest = read(records / "manifest.json")
    for name, checksum in manifest["inputs"].items():
        check(digest(ROOT / name) == checksum, f"Frozen input drift: {name}")
    version = subprocess.check_output([python, "--version"], text=True).strip()
    check(version == "Python 3.8.20", version)
    specs = read(UPSTREAM / "cases.json")
    arms = ["tests", "raw", "explained"]
    expected = [(case, arm) for case in specs for arm in arms]
    check(sorted(map(tuple, manifest["schedule"])) == sorted(expected), "Schedule drift")
    result = {"runtime": version, "cases": {}}
    for case, spec in specs.items():
        revisions = {}
        for side in ["before", "after"]:
            path = module_path(sources, case, side, spec)
            check(digest(path) == spec[side]["source_sha256"], "Upstream source drift")
            revisions[side] = path.read_bytes().decode()
        parent, fixed = revisions["before"], revisions["after"]
        rows = result["cases"][case] = {}
        for label, side in [("parent", "before"), ("maintainer", "after")]:
            row = score(case, spec, sources, python, side, revisions[side])
            for test in row.values():
                expected_fails = int(side == "before")
                check(test["total"] - test["passed"] == expected_fails, test["trace"])
                if expected_fails:
                    check(spec["failure"] in test["trace"], test["trace"])
            row["revision"] = spec[side]["revision"]
            if side == "after":
                row["diff"] = diff(parent, fixed, spec["path"])
            rows[label] = row
        for arm in arms:
            record = read(records / f"{case}-{arm}.json")
            check((record["case"], record["arm"], record["state"]) == (case, arm, "received")
                  and record["messages"] == messages(case, arm, parent), "Response provenance mismatch")
            try:
                code = candidate(case, parent, record["completion"]["answer"])
            except (ValueError, SyntaxError) as exc:
                rows[arm] = {"invalid_replacement": str(exc)}
                continue
            row = score(case, spec, sources, python, "before", code)
            row.update(source_sha256=hashlib.sha256(code.encode()).hexdigest(),
                       maintainer_byte_match=code == fixed,
                       maintainer_ast_match=ast.dump(ast.parse(code)) == ast.dump(ast.parse(fixed)),
                       diff=diff(parent, code, spec["path"]))
            rows[arm] = row
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", required=True, type=Path)
    parser.add_argument("--records", required=True, type=Path)
    parser.add_argument("--native-python", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    write_record(args.output, evaluate(args.sources.resolve(), args.records, args.native_python.absolute()))

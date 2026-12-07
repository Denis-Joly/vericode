"""Collect or replay one localized repair per case and feedback condition."""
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

SPECS = read(HERE / "design.json")
SCANS = read(HERE / "scans.json")
CFG = read(ROOT / "configs/p0.json")
ARMS = ("tests", "raw", "explained")
SYSTEM = ("Repair the buggy Python block with the smallest necessary edit. "
          "Return only the complete replacement block, preserving its relative indentation. "
          "The surrounding function is already present.")


def source(case, trees, side):
    path = trees / f"{case}-{side}" / SPECS[case]["path"]
    if digest(path) != SCANS[case][side]["source_sha256"]:
        raise ValueError("Upstream module hash mismatch")
    return path.read_text()


def messages(case, arm, parent):
    s = SPECS[case]
    lo, hi = s["lines"]
    block = textwrap.dedent("".join(parent.splitlines(True)[lo-1:hi]))
    parts = [s["scope"], "Failing test: " + s["test"], f"Buggy block, original lines {lo}-{hi}:\n{block}"]
    if arm != "tests":
        issue, = [f for f in SCANS[case]["before"]["findings"] if f["rule"] == s["rule"]
                  and f["line"] == s["warning_line"] and s.get("match","") in f["message"]]
        parts.append("Sonar finding: " + json.dumps(issue))
    if arm == "explained":
        parts.append("Rule explanation: " + s["explanation"])
    return [{"role":"system","content":SYSTEM}, {"role":"user","content":"\n\n".join(parts)}]


def envelope(reply):
    lines = reply.strip().splitlines()
    marks = [i for i, line in enumerate(lines) if line.lstrip().startswith("```")]
    if not lines:
        return "empty", None
    if not marks:
        return "bare", reply.strip("\n")
    if len(marks) != 2:
        return "ambiguous fences", None
    start,end = marks
    if lines[start].strip() not in {"```python", "```"} or lines[end].strip() != "```":
        return "unsupported fence", None
    body = "\n".join(lines[start+1:end])
    if not body.strip():
        return "empty", None
    return ("enclosing fence" if start == 0 and end == len(lines)-1 else "surrounding prose"), body


def test_runs(case, trees, side, code, python):
    s = SPECS[case]
    with tempfile.TemporaryDirectory() as work:
        temp = Path(work).resolve()
        copied = temp / "source"
        shutil.copytree(trees / f"{case}-{side}", copied, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        target_file = copied / s["path"]
        target_file.write_text(code)
        reference = trees / f"{case}-after" / s["path"]
        selectors = []
        if s["test_path"]:
            test = trees / f"{case}-after" / s["test_path"]
            assert digest(test) == s["test_sha256"]
            shutil.copyfile(test, copied / s["test_path"])
            selectors.append(s["test_path"])
        if case in {"exports", "tree"}:
            shutil.copyfile(HERE / "native_examples.py", copied / "test_study_examples.py")
            selectors.append("test_study_examples.py")
        report = temp / "report.xml"
        boot = ("import importlib,sys,os,pytest\n"
                "name,file=sys.argv[1:3]\n"
                "if name != 'tree': assert os.path.samefile(importlib.import_module(name).__file__,file)\n"
                "sys.exit(pytest.main(sys.argv[3:]))")
        args = [python,"-c",boot,s["module"],target_file,"-q","--disable-warnings","--tb=short",
                "--noconftest","-p","no:cacheprovider","--junitxml",report,*selectors]
        env = dict(os.environ,PYTHONPATH=str(copied),PYTHONHASHSEED="0",PYTHONDONTWRITEBYTECODE="1",
                   PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",PYTHONNOUSERSITE="1",STUDY_CASE=case,
                   STUDY_REFERENCE=str(reference),STUDY_CANDIDATE=str(target_file))
        p = subprocess.run(args,env=env,cwd=copied,capture_output=True,text=True,timeout=90)
        trace = (p.stdout+p.stderr).replace(str(temp),"<run>").replace(str(trees),"<inputs>").replace(str(python.parent.parent),"<runtime>")
        outcomes = {}
        if report.exists():
            for item in ET.parse(report).iter("testcase"):
                name = item.get("classname")+"::"+item.get("name")
                outcomes[name] = next((c.tag for c in item if c.tag in {"failure","error","skipped"}),"pass")
        target_name = {"tree":"test_upstream_demo","exports":"test_public_examples[complement_int_list]",
                       "subtract":"test_issue_20222"}[case]
        target = [v for k,v in outcomes.items() if k.endswith("::"+target_name)]
        return {"exit_code":p.returncode,"passed":sum(v=="pass" for v in outcomes.values()),
                "total":s["expected_count"],"target":target[0] if len(target)==1 else "uncollected",
                "observations":outcomes,"trace":trace}


def manifest():
    files = [HERE / n for n in ("design.json","scans.json","PROTOCOL.md","native_examples.py","run.py")]
    files += [HERE.parent / "agent/generate.py",ROOT/"src/vericode/provider.py",ROOT/"configs/p0.json"]
    order = [[case,arm] for case in SPECS for arm in ARMS]
    random.Random(CFG["schedule_seed"]).shuffle(order)
    return {"schedule":order,"inputs":{str(p.relative_to(ROOT)):digest(p) for p in files},
            "model_environment":CFG["model_environment"]}


def generate(trees, records):
    plan = manifest()
    if model_environment(CFG) != plan["model_environment"]:
        raise ValueError("Model runtime mismatch")
    path = records / "manifest.json"
    if path.exists() and read(path) != plan:
        raise ValueError("Manifest changed")
    write_record(path,plan)
    provider = LocalProvider(CFG)
    for case,arm in plan["schedule"]:
        path = records / f"{case}-{arm}.json"
        if path.exists():
            if read(path)["state"] != "received":
                raise ValueError("Previous call has uncertain usage")
            continue
        prompt = messages(case,arm,source(case,trees,"before"))
        row = {"case":case,"arm":arm,"state":"requesting","messages":prompt}
        write_record(path,row)
        reply = provider.complete(prompt,CFG["seeds"][0])
        row.update(state="received",completion={k:v for k,v in reply.items() if k!="request"})
        write_record(path,row)
        print(case,arm,reply["finish_reason"],flush=True)


def evaluate(trees, records, python, controls):
    runtime = subprocess.check_output([python,"--version"],text=True).strip()
    if runtime != "Python 3.8.20":
        raise ValueError("Native runtime mismatch")
    if not controls and read(records/"manifest.json") != manifest():
        raise ValueError("Frozen inputs changed")
    result = {"runtime":runtime,"cases":{}}
    for case,s in SPECS.items():
        rows = result["cases"][case] = {}
        parent,fixed = [source(case,trees,side) for side in ("before","after")]
        for label,side,code in [("parent","before",parent),("maintainer","after",fixed)]:
            row = rows[label] = test_runs(case,trees,side,code,python)
            if (len(row["observations"])!=s["expected_count"] or
                    (label=="parent" and (row["target"]!="failure" or row["exit_code"]!=1)) or
                    (label=="maintainer" and (row["exit_code"]!=0 or row["passed"]!=row["total"]))):
                raise ValueError(row)
        if controls:
            continue
        for arm in ARMS:
            record = read(records/f"{case}-{arm}.json")
            if (record["state"],record["messages"]) != ("received",messages(case,arm,parent)):
                raise ValueError("Prompt provenance mismatch")
            fmt,body = envelope(record["completion"]["answer"])
            row = rows[arm] = {"envelope":fmt,"format_ok":fmt in {"bare","enclosing fence"},
                               "syntax_ok":None,"tests":None}
            if body is None:
                continue
            lo,hi = s["lines"]
            lines = parent.splitlines(True)
            indent = re.match(r" *",lines[lo-1])[0]
            code = "".join(lines[:lo-1])+textwrap.indent(textwrap.dedent(body),indent)+"\n"+"".join(lines[hi:])
            row["diff"] = diff(parent,code,s["path"])
            row["source_sha256"] = hashlib.sha256(code.encode()).hexdigest()
            try:
                compile(code,case,"exec")
            except SyntaxError as e:
                row.update(syntax_ok=False,syntax_error=str(e))
                continue
            row.update(syntax_ok=True,maintainer_ast_match=ast.dump(ast.parse(code))==ast.dump(ast.parse(fixed)),
                       maintainer_byte_match=code==fixed)
            row["tests"] = test_runs(case,trees,"before",code,python)
            row["tests"]["clean"] = (row["tests"]["exit_code"]==0 and row["tests"]["passed"]==s["expected_count"]
                                      and row["tests"]["observations"].keys()==rows["maintainer"]["observations"].keys())
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=["controls","generate","evaluate"])
    p.add_argument("--trees",type=Path,required=True)
    p.add_argument("--records",type=Path,default=ROOT/"results/upstream-agent/review-03")
    p.add_argument("--python",type=Path)
    p.add_argument("--output",type=Path)
    a = p.parse_args()
    if a.mode=="generate":
        a.records.mkdir(parents=True,exist_ok=True)
        with (a.records/".lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            generate(a.trees.resolve(),a.records)
    else:
        if not a.output or not a.python:
            p.error("Native tests require --python and --output")
        write_record(a.output,evaluate(a.trees.resolve(),a.records,a.python.absolute(),a.mode=="controls"))

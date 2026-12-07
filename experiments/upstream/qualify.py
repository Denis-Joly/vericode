"""Check two historical repairs against their upstream regression tests and Sonar evidence."""
import argparse
import ast
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import textwrap
import uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from vericode import sonar
from vericode.execution import evaluate

SIDES = ("before", "after")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_hash(source):
    return sha256(source.encode()).hexdigest()


@contextmanager
def live_scanner():
    from pilot_token import admin_password, post

    password = admin_password()
    name = "vericode-qualification-" + uuid.uuid4().hex
    token = json.loads(post("/api/user_tokens/generate", password, name=name))["token"]
    try:
        os.environ.update(SONAR_TOKEN=token, SONAR_USER_HOME=str(ROOT / ".local/scanner-cache"),
                          SONAR_SCANNER=str(ROOT / ".local/sonar-scanner-8.0.1.6346/bin/sonar-scanner"))
        yield
    finally:
        os.environ.pop("SONAR_TOKEN", None)
        post("/api/user_tokens/revoke", password, name=name)


def native_test(case, meta, sources, side, python):
    tree = sources / f"{case}-{side}"
    if case == "networkx":
        module = "networkx.algorithms.traversal.edgebfs"
        file = tree / meta["path"]
        test = tree / meta["test_path"]
        paths = [tree]
        command = ["nose", "-v", meta["test_path"] + ":" + meta["test"]]
    else:
        module = "smtpd"
        file = tree / "smtpd.py"
        support = sources / "cpython-support"
        test = support / meta["test_path"].removeprefix("Lib/")
        paths = [tree, support]
        command = ["unittest", "-v", "test.test_smtpd." + meta["test"]]
    require(sha256(test.read_bytes()).hexdigest() == meta["test_sha256"], "Upstream test drift")
    source = file.read_bytes().decode()
    require(source_hash(source) == meta[side]["source_sha256"], "Upstream source drift")
    # Import the expected revision in the test process itself. A host stdlib smtpd
    # or an installed networkx must never supply the code being scored.
    bootstrap = (
        "import importlib, os, runpy, sys\n"
        "module, expected, runner = sys.argv[1:4]\n"
        "assert os.path.samefile(importlib.import_module(module).__file__, expected)\n"
        "sys.argv = [runner, *sys.argv[4:]]\n"
        "runpy.run_module(runner, run_name='__main__')\n"
    )
    proc = subprocess.run([python, "-c", bootstrap, module, file, *command], cwd=tree,
                          env=dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, paths)),
                                   PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
                                   PYTHONWARNINGS="ignore::SyntaxWarning"),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60)
    trace = proc.stdout.replace(str(sources), "<inputs>").replace(str(python.parent.parent), "<runtime>")
    ran_one = "Ran 1 test in " in trace
    if side == "before":
        require(proc.returncode == 1 and ran_one and meta["failure"] in trace, trace)
    else:
        require(proc.returncode == 0 and ran_one and trace.rstrip().endswith("OK"), trace)
    return source, {"exit_code": proc.returncode, "runner_arguments": command, "trace": trace}


def worker_probe(case, source):
    if case == "networkx":
        # The empty-graph path needs only nbunch_iter. Keep the full upstream
        # module, satisfying its package import with a guest-local stand-in.
        setup = ("import sys, types\n"
                 "sys.modules['networkx'] = types.ModuleType('networkx')\n")
        driver = ("\nclass EmptyGraph:\n"
                  "    def nbunch_iter(self, source):\n"
                  "        return iter(())\n"
                  "def probe():\n"
                  "    return list(edge_bfs(EmptyGraph()))\n")
        return setup + source + driver, [{"args": [], "expected": []}]
    channel = next(node for node in ast.parse(source).body
                   if isinstance(node, ast.ClassDef) and node.name == "SMTPChannel")
    init = next(node for node in channel.body if isinstance(node, ast.FunctionDef) and node.name == "__init__")
    flag_check, = [node for node in init.body if isinstance(node, ast.If)
                   and isinstance(node.test, ast.Name) and node.test.id == "enable_SMTPUTF8"]
    block = textwrap.dedent(ast.get_source_segment(source, flag_check, padded=True))
    probe = ("def configure(enable_SMTPUTF8, decode_data):\n" + textwrap.indent(block, "    ") +
             "\n    return decode_data\n"
             "def probe(utf8, decode):\n"
             "    try:\n        return configure(utf8, decode)\n"
             "    except ValueError:\n        return 'ValueError'\n")
    examples = [{"args": [utf8, decode], "expected": "ValueError" if utf8 and decode else decode}
                for utf8, decode in [(True, True), (False, True), (True, False), (False, False)]]
    return probe, examples


def check_scan(source, rule, expected_line, side, archived):
    if archived is None:
        project = "vericode-upstream-" + uuid.uuid4().hex
        result = dict(sonar.scan(source, project), project=project)
    else:
        result = archived
    require(result["source_sha256"] == source_hash(source), "Scan source drift")
    lines = [f["line"] for f in result["findings"] if f["rule"] == rule]
    require(expected_line in lines if side == "before" else not lines, f"{rule}: {lines}")
    return result


def qualify(args, archived):
    config = json.loads((ROOT / "configs/p0.json").read_text())
    specs = json.loads((HERE / "cases.json").read_text())
    env = sonar.environment() if archived is None else archived["sonar_environment"]
    require(env == config["sonar_environment"], "Scanner/profile drift")
    runtime = subprocess.check_output([args.native_python, "--version"], text=True).strip()
    require(runtime == "Python 3.8.20", "Use the documented native Python 3.8.20 environment")
    result = {"native_runtime": runtime, "sonar_environment": env, "cases": {}}
    ids = set()
    for case, spec in specs.items():
        rows = result["cases"][case] = {}
        for side in SIDES:
            source, native = native_test(case, spec, args.sources, side, args.native_python)
            probe, examples = worker_probe(case, source)
            score = evaluate(probe, "probe", examples, config["worker"], record_outcomes=True)
            expected = ("0" if side == "before" else "1") + "1" * (len(examples) - 1)
            require(score.get("outcomes") == expected, f"{case}/{side} worker: {score}")
            row = {"revision": spec[side]["revision"], "native": native, "wasi": score}
            if archived is not None:
                recorded = archived["cases"][case][side]
                require(recorded["revision"] == row["revision"] and recorded["wasi"] == score
                        and recorded["native"]["exit_code"] == native["exit_code"],
                        f"{case}/{side} differs from archived test evidence")
            for name, code in [("module_scan", source), ("probe_scan", probe)]:
                previous = archived["cases"][case][side][name] if archived is not None else None
                line = spec["line"]
                if name == "probe_scan" and side == "before":
                    # Map the actual upstream statement into the worker input.
                    statement = source.splitlines()[line - 1].strip()
                    line, = [i for i, text in enumerate(probe.splitlines(), 1) if text.strip() == statement]
                scan = check_scan(code, spec["rule"], line, side, previous)
                require(scan["analysis_id"] not in ids, "Analysis ID reused")
                ids.add(scan["analysis_id"])
                row[name] = scan
            rows[side] = row
            print(case, side, "native exit", native["exit_code"], "WASI", score["outcomes"], flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--native-python", type=Path, required=True)
    parser.add_argument("--live-output", type=Path, help="Make fresh local scans and save the observations")
    args = parser.parse_args()
    args.sources = args.sources.resolve()
    args.native_python = args.native_python.absolute()  # Preserve environment-local interpreter path.
    if args.live_output:
        if args.live_output.exists():
            parser.error("Choose a new output path for the live run")
        with live_scanner():
            data = qualify(args, None)
        with args.live_output.open("x") as stream:
            stream.write(json.dumps(data, indent=2) + "\n")
    else:
        qualify(args, json.loads((HERE / "qualification.json").read_text()))


if __name__ == "__main__":
    main()

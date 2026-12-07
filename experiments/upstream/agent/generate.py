"""Run six bounded upstream patch requests using the project's pinned local provider."""
import argparse
import difflib
import fcntl
import json
from pathlib import Path
import random
import sys
import textwrap

HERE = Path(__file__).resolve().parent
UPSTREAM = HERE.parent
ROOT = UPSTREAM.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vericode.campaign import digest, write_record
from vericode.provider import LocalProvider, model_environment


def read(path):
    return json.loads(path.read_text())


def module_path(sources, case, side, spec):
    return sources / f"{case}-{side}" / (spec["path"] if case == "networkx" else "smtpd.py")


def messages(case, arm, source):
    spec = read(UPSTREAM / "cases.json")[case]
    design = read(HERE / "design.json")[case]
    start, end = design["range"]
    block = textwrap.dedent("".join(source.splitlines(keepends=True)[start-1:end]))
    sections = [design["scope"], f"Failing test: {design['test']}",
                f"Buggy block, original lines {start}-{end}:\n{block}"]
    if arm != "tests":
        scan = read(UPSTREAM / "qualification.json")["cases"][case]["before"]["module_scan"]
        assert scan["source_sha256"] == spec["before"]["source_sha256"]
        finding, = [item for item in scan["findings"] if (item["rule"], item["line"]) ==
                    (spec["rule"], spec["line"])]
        sections.append("Sonar finding: " + json.dumps(finding))
    if arm == "explained":
        sections.append("Rule explanation: " + design["explanation"])
    return [{"role": "system", "content": "Repair the buggy Python block with the smallest necessary edit. "
             "Return only the complete replacement block, preserving its relative indentation. "
             "The surrounding function is already present."},
            {"role": "user", "content": "\n\n".join(sections)}]


def candidate(case, source, answer):
    first, last = read(HERE / "design.json")[case]["range"]
    lines = source.splitlines(keepends=True)
    indent = lines[first-1][:len(lines[first-1]) - len(lines[first-1].lstrip())]
    reply = answer.strip("\n").splitlines()
    if reply and reply[0].strip() in ("```", "```python") and reply[-1].strip() == "```":
        reply = reply[1:-1]
    if not reply:
        raise ValueError("Empty replacement")
    replacement = textwrap.indent(textwrap.dedent("\n".join(reply)), indent) + "\n"
    result = "".join(lines[:first-1]) + replacement + "".join(lines[last:])
    compile(result, case, "exec")
    return result


def diff(original, revised, path):
    return "".join(difflib.unified_diff(original.splitlines(True), revised.splitlines(True),
                                        fromfile="a/" + path, tofile="b/" + path))


def run(sources, out):
    cfg = read(ROOT / "configs/p0.json")
    specs = read(UPSTREAM / "cases.json")
    arms = ["tests", "raw", "explained"]
    schedule = [(case, arm) for case in specs for arm in arms]
    random.Random(cfg["schedule_seed"]).shuffle(schedule)
    live = model_environment(cfg)
    if live != cfg["model_environment"]:
        raise ValueError("Model environment drift")
    dependencies = [HERE / "design.json", HERE / "PROTOCOL.md", Path(__file__).resolve(),
                    UPSTREAM / "cases.json", UPSTREAM / "qualification.json",
                    ROOT / "configs/p0.json", ROOT / "src/vericode/provider.py"]
    manifest = {"inputs": {str(p.relative_to(ROOT)): digest(p) for p in dependencies},
                "schedule": [list(pair) for pair in schedule], "model_environment": live}
    path = out / "manifest.json"
    if path.exists() and read(path) != manifest:
        raise ValueError("Manifest drift")
    write_record(path, manifest)
    model = LocalProvider(cfg)
    for case, arm in schedule:
        path = out / f"{case}-{arm}.json"
        if path.exists():
            if read(path)["state"] == "requesting":
                raise RuntimeError(f"Uncertain model usage at {path.name}")
            continue
        spec = specs[case]
        sourcefile = module_path(sources, case, "before", spec)
        if digest(sourcefile) != spec["before"]["source_sha256"]:
            raise ValueError("Parent source drift")
        source = sourcefile.read_text()
        prompt = messages(case, arm, source)
        row = {"case": case, "arm": arm, "state": "requesting", "messages": prompt}
        write_record(path, row)
        reply = model.complete(prompt, cfg["seeds"][0])
        row.update(state="received", completion={k:v for k,v in reply.items() if k != "request"})
        write_record(path, row)
        print(case, arm, reply["usage"]["total_tokens"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args.sources, args.output)

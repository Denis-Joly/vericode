"""Check each distinct compiled candidate digest against the same Sonar profile after scoring."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

from run import ARMS, CFG, HERE, ROOT, SPECS, read, source, write_record

sys.path.insert(0, str(HERE.parent))
from qualify import live_scanner
from vericode import sonar

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--trees",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
args = p.parse_args()
evaluation = read(ROOT / "results/upstream-agent/review-03/evaluation.json")["cases"]
candidates = {}
for case, spec in SPECS.items():
    parent = source(case,args.trees,"before")
    for arm in ARMS:
        row = evaluation[case][arm]
        if not row["syntax_ok"] or row["source_sha256"] in candidates:
            continue
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / spec["path"]
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(parent)
            if row["diff"]:
                subprocess.run(["git","apply","--whitespace=nowarn","-"],cwd=temporary,
                               input=row["diff"],text=True,check=True)
            code = path.read_text()
        if sha256(code.encode()).hexdigest()!=row["source_sha256"]:
            raise ValueError("Candidate digest mismatch")
        candidates[row["source_sha256"]] = code


def scan(item):
    digest,code = item
    project = "vericode-repair-rule-"+uuid.uuid4().hex
    row = sonar.scan(code,project)
    if row["source_sha256"]!=digest:
        raise ValueError("Scan digest mismatch")
    return digest,dict(row, project=project)


with live_scanner():
    env = sonar.environment()
    if env != CFG["sonar_environment"]:
        raise ValueError("Sonar profile drift")
    with ThreadPoolExecutor(2) as pool:
        rows = dict(pool.map(scan,candidates.items()))
write_record(args.output,{"environment":env,"scans_by_sha256":rows})

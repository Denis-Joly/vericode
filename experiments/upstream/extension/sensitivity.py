"""Post hoc extraction sensitivity, preserving every official repair score."""
import argparse
import re
from pathlib import Path

from run import ROOT, native, read, replace, source, write_record
from hashlib import sha256

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--trees", type=Path, required=True)
p.add_argument("--python", type=Path, required=True)
p.add_argument("--output", type=Path, required=True)
args = p.parse_args()
records = ROOT / "results/upstream-agent/review-02"
raw, explained = [read(records / f"pypdf-{arm}.json")["completion"]["answer"]
                  for arm in ("raw", "explained")]
blocks = re.findall(r"^```python\n(.*?)\n```$", raw, re.MULTILINE | re.DOTALL)
if len(blocks) != 1:
    raise ValueError("Expected exactly one fenced Python block")
parent = source("pypdf", "before", args.trees)
code = replace("pypdf", parent, blocks[0])
if code != replace("pypdf", parent, explained):
    raise ValueError("Extracted modules differ")
result = native("pypdf", args.trees.resolve(), "before", code, args.python.absolute())
write_record(args.output, {"official_score_changed": False, "new_model_calls": 0,
             "identical_to_explained_module": True, "source_sha256": sha256(code.encode()).hexdigest(),
             "native": result})

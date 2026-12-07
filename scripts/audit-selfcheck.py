"""Verify the exploratory review archive and optionally replay its candidates offline."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vericode.acceptance import assess
from vericode.campaign import digest
from vericode.engine import parse_patch
from vericode.fixture import public_context
from vericode.selfcheck import ARMS, CASES, DESIGN, case_path, design, entrypoint, read, review_prompt


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(directory, replay):
    frozen = read(DESIGN / "freeze.json")
    manifest = read(directory / "manifest.json")
    require(frozen == design() == manifest["freeze"], "Design differs from the freeze")
    config = read(ROOT / "configs/p0.json")
    require(all(manifest[k] == config[k] for k in ("model_environment", "sonar_environment")),
            "Runtime differs from the specified environment")
    expected = {"manifest.json", *(case + "-baseline.json" for case in CASES),
                *(f"{case}-{arm}.json" for case, arm in frozen["schedule"])}
    require({p.name for p in directory.glob("*.json")} == expected, "Unexpected or missing record")
    verified = {arm: 0 for arm in ARMS}
    all_tokens = 0
    scan_ids = set()
    for case in CASES:
        base = case_path(case)
        context = public_context(base / "public")
        baseline = read(directory / f"{case}-baseline.json")
        scan = baseline["scan"]
        require(scan["source_sha256"] == digest(base / "public/solution.py"), f"{case} scan mismatch")
        require(scan["analysis_id"] not in scan_ids, f"{case} reused an analysis")
        scan_ids.add(scan["analysis_id"])
        require(any(s["status"] == "failed" for s in baseline["defective"].values()) and
                all(s["status"] == "passed" for s in baseline["reference"].values()),
                f"{case} qualification mismatch")
        for arm in ARMS:
            record = read(directory / f"{case}-{arm}.json")
            expected_prompt = review_prompt(context, baseline["visible"], scan["findings"], arm)
            require((case, arm, expected_prompt) == (record["case"], record["arm"], record["messages"]),
                    f"{case}/{arm} prompt mismatch")
            if record["status"] in ("verified", "failed_acceptance"):
                source = parse_patch(record["completion"]["answer"], entrypoint(case))
                require(source == record["candidate"], f"{case}/{arm} candidate differs from the reply")
                scores = record["scores"]
                require((record["status"] == "verified") == all(s["status"] == "passed" for s in scores.values()),
                        f"{case}/{arm} outcome mismatch")
                if replay:
                    require(scores == assess(base, record["candidate"], entrypoint(case), config["worker"]),
                            f"{case}/{arm} replay mismatch")
            verified[arm] += int(record["status"] == "verified")
            if "completion" in record:
                usage = record["completion"]["usage"]
                require(usage["prompt_tokens"] + usage["completion_tokens"] == usage["total_tokens"],
                        f"{case}/{arm} token ledger mismatch")
                all_tokens += usage["total_tokens"]
            print(case, arm, record["status"])
    print(f"Verified across {len(CASES)} scheduled cases: {verified}. Total tokens: {all_tokens}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=ROOT / "results/self-check/review-01")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    audit(args.runs, args.replay)

"""Audit and summarize the frozen, single-repetition P0 campaign."""
import argparse
import csv
import hashlib
import json
import math
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARMS = ("A", "B", "C")
SCORED = {"verified", "failed_acceptance"}


def read(path: Path) -> dict:
    return json.loads(path.read_text())


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha(source: str) -> str:
    return hashlib.sha256(source.encode()).hexdigest()


def findings(snapshot: dict) -> Counter:
    return Counter((i["rule"], i.get("line")) for i in snapshot["findings"])


def audit_turns(run: dict, original: str, snapshot: dict, seen: set[str]) -> list[dict]:
    arm = run["strategy"]
    source = original
    last_scan = run.get("baseline_scan")
    scans = []
    if last_scan:
        require(arm == "C" and findings(last_scan) == findings(snapshot), "Baseline finding drift")
        scans.append((source, last_scan))
    for turn in run["turns"]:
        payload = json.loads(turn["messages"][1]["content"])
        require(payload["source"] == source, "Prompt source differs from the current candidate")
        if arm == "C":
            require(last_scan and payload["static_findings"] == last_scan["findings"], "Stale C feedback")
        else:
            require("static_findings" not in payload, "Diagnostics exposed to a comparison arm")
        if turn.get("action") == "patch":
            source = turn["source"]
            if arm == "C" and run["status"] in SCORED:
                require("scan" in turn, "Missing C candidate scan")
            if "scan" in turn:
                require(arm == "C", "Unexpected in-loop scan")
                last_scan = turn["scan"]
                scans.append((source, last_scan))
    final = run.get("final_scan")
    if run["status"] in SCORED:
        require(run["candidate"] == source, "Final patch selection mismatch")
    if final:
        if arm == "C":
            require(final == last_scan, "Final C scan does not match the last accepted patch")
        else:
            scans.append((source, final))
    for code, scan in scans:
        require(scan["source_sha256"] == sha(code), "Scanner source digest mismatch")
        require(scan["analysis_id"] not in seen, "Analysis ID reused across submissions")
        seen.add(scan["analysis_id"])
    return [s for _, s in scans]


def summarize_run(run: dict, case_dir: Path, baseline: dict, snapshot: dict,
                  label: dict, seen: set[str], replay: bool, cfg: dict) -> dict:
    case, arm = run["case"], run["strategy"]
    status = run["status"]
    require(status not in ("running", "awaiting_evaluation"), f"Unfinished run: {case}/{arm}")
    initial = (case_dir / "public/solution.py").read_text()
    require(sha(initial) == label["source_sha256"] == snapshot["source_sha256"], "Baseline source drift")
    scans = audit_turns(run, initial, snapshot, seen)
    turns = run["turns"]
    require(len(turns) <= (1 if arm == "A" else 3), "Turn budget exceeded")
    completed = [t["completion"] for t in turns if "completion" in t]
    for key, count in run["tokens"].items():
        require(count == sum(c["usage"][key] for c in completed), f"Token ledger mismatch: {key}")
    scores = run.get("scores", {})
    if status in SCORED:
        require(set(scores) == set(baseline) and
                (status == "verified") == all(s["status"] == "passed" for s in scores.values()),
                "Acceptance outcome inconsistent with suite records")
        if replay:
            from vericode.acceptance import assess
            actual = assess(case_dir, run["candidate"], cfg["cases"][case], cfg["worker"])
            require(actual == scores, f"Independent replay differs: {case}/{arm}")
    regressions = comparable = missing_masks = 0
    for suite, before in baseline.items():
        after = scores.get(suite, {})
        if "outcomes" not in after:
            missing_masks += 1
            continue
        a, b = before["outcomes"], after["outcomes"]
        require(len(a) == len(b) == after["total"] and b.count("1") == after["passed"], "Bad outcome mask")
        comparable += a.count("1")
        regressions += sum(x == "1" and y == "0" for x, y in zip(a, b, strict=True))
    meta = read(case_dir / "evaluation/metadata.json")
    final = run.get("final_scan")
    statuses = Counter(s["status"] for s in scores.values())
    statuses.update(t["feedback"]["status"] for t in turns if "status" in t.get("feedback", {}))
    row = {
        "case": case, "category": meta["category"], "origin": meta["origin"], "relation": label["relation"],
        "candidate_sha256": sha(run["candidate"]) if "candidate" in run else None,
        "score_sha256": sha(json.dumps(scores, sort_keys=True)) if scores else None,
        "strategy": arm, "seed": run["seed"], "status": status, "verified": int(status == "verified"),
        "calls": len(completed), "turns": len(turns),
        "patches": sum(t.get("action") == "patch" for t in turns),
        "invalid_outputs": sum(t.get("action") == "invalid_patch" for t in turns),
        "finished_on_failure": int(any(t.get("action") == "finish" and i > 0 and
                                        turns[i-1].get("feedback", {}).get("status") == "failed"
                                        for i, t in enumerate(turns))),
        "input_tokens": run["tokens"]["prompt_tokens"], "output_tokens": run["tokens"]["completion_tokens"],
        "tokens": run["tokens"]["total_tokens"], "unknown_calls": run["unknown_usage_calls"],
        "repair_s": run.get("repair_seconds"), "active_s": run["active_seconds"],
        "inference_s": math.fsum(c["seconds"] for c in completed), "scan_s": math.fsum(s["seconds"] for s in scans),
        "scans": len(scans), "api_usd": run["api_cost_usd"],
        "added_lines": run.get("lines_added"), "removed_lines": run.get("lines_removed"),
        "initial_findings": len(snapshot["findings"]), "final_findings": len(final["findings"]) if final else None,
        "resolved_locations": (findings(snapshot) - findings(final)).total() if final else None,
        "new_locations": (findings(final) - findings(snapshot)).total() if final else None,
        "regressed_checks": regressions, "comparable_initial_passes": comparable, "missing_masks": missing_masks,
        "worker_timeout_or_fuel_events": statuses["wall_timeout"] + statuses["fuel_limit"],
        "posthoc_scan_error": int("posthoc_scan_error" in run),
    }
    for suite in ("visible", "hidden", "policy"):
        item = scores.get(suite, {})
        row[suite + "_passed"] = item.get("passed")
        row[suite + "_total"] = item.get("total")
    return row


def read_campaign(directory: Path, replay: bool) -> list[dict]:
    manifest = read(directory / "manifest.json")
    cfg = read(ROOT / "configs/p0.json")
    lock = read(ROOT / cfg["freeze"])
    frozen = {k: v for k, v in manifest["inputs"].items() if k not in ("platform", "python")}
    require(frozen == lock["settings"] and frozen["config"] == cfg, "Manifest differs from the P0 freeze")
    for name, expected in {**frozen["files"], **lock["evidence"]}.items():
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, f"Digest drift: {name}")
    for key in ("model_environment", "sonar_environment"):
        require(manifest[key] == cfg[key], f"Runtime drift: {key}")
    rng = random.Random(cfg["schedule_seed"])
    schedule = []
    for case in cfg["cases"]:
        for seed in cfg["seeds"]:
            arms = list(cfg["strategies"])
            rng.shuffle(arms)
            schedule.extend([case, arm, seed] for arm in arms)
    require(schedule == manifest["schedule"] and len(schedule) == 30, "Schedule differs from freeze")
    expected = {f"{case}-{arm}-{seed}.json" for case, arm, seed in schedule}
    require(expected == {p.name for p in directory.glob("*.json") if p.name != "manifest.json"},
            "Missing or unexpected run records")
    qualification = read(ROOT / "results/phase3/p0-qualification.json")
    coverage = read(ROOT / "results/phase3/p0-coverage.json")["cases"]
    labels = read(ROOT / "benchmark/manifests/p0-relevance.json")
    rows = []
    seen = set()
    for case, arm, seed in schedule:
        run = read(directory / f"{case}-{arm}-{seed}.json")
        require((case, arm, seed) == (run["case"], run["strategy"], run["seed"]), "Run ID mismatch")
        rows.append(summarize_run(run, ROOT / "benchmark/cases" / case, qualification[case]["defective"],
                                  coverage[case], labels[case], seen, replay, cfg))
    return rows


def arm_summary(rows: list[dict]) -> dict:
    successes = sum(r["verified"] for r in rows)
    totals = {key: sum(r[key] for r in rows if r[key] is not None) for key in
              ("calls", "patches", "turns", "invalid_outputs", "input_tokens", "output_tokens", "tokens",
               "unknown_calls", "scans",
               "added_lines", "removed_lines", "regressed_checks", "comparable_initial_passes",
               "missing_masks", "resolved_locations", "new_locations", "worker_timeout_or_fuel_events",
               "posthoc_scan_error", "finished_on_failure")}
    for key in ("repair_s", "active_s", "inference_s", "scan_s", "api_usd"):
        totals[key] = math.fsum(r[key] for r in rows if r[key] is not None)
    totals.update(scheduled=len(rows), scored=sum(r["status"] in SCORED for r in rows), verified=successes,
                  statuses=dict(Counter(r["status"] for r in rows)), regressed_runs=sum(r["regressed_checks"]>0 for r in rows),
                  timed_runs=sum(r["repair_s"] is not None for r in rows),
                  visible_pass_but_unverified=sum(r["visible_passed"] is not None and
                                                  r["visible_passed"] == r["visible_total"] and
                                                  not r["verified"] for r in rows),
                  final_scans=sum(r["final_findings"] is not None for r in rows),
                  initial_findings_matched=sum(r["initial_findings"] for r in rows if r["final_findings"] is not None),
                  final_findings=sum(r["final_findings"] for r in rows if r["final_findings"] is not None))
    totals["tokens_per_verified"] = totals["tokens"] / successes if successes else None
    totals["repair_s_per_verified"] = totals["repair_s"] / successes if successes else None
    totals["api_usd_per_verified"] = totals["api_usd"] / successes if successes else None
    return totals


def summarize(rows: list[dict]) -> dict:
    cases = sorted({r["case"] for r in rows})
    lookup = {(r["case"], r["strategy"]): r for r in rows}
    arms = {a: arm_summary([r for r in rows if r["strategy"] == a]) for a in ARMS}
    outcomes = {k: [] for k in ("both", "B_only", "C_only", "neither")}
    for case in cases:
        b, c = (lookup[case, a]["verified"] for a in "BC")
        group = ("neither", "C_only", "B_only", "both")[2*b+c]
        outcomes[group].append(case)
    rng = random.Random(1207)
    samples = {k: [] for k in (*ARMS, "C_minus_B")}
    for _ in range(10000):
        block = rng.choices(cases, k=len(cases))
        pct = {a: 100*sum(lookup[c,a]["verified"] for c in block)/len(block) for a in ARMS}
        for a in ARMS:
            samples[a].append(pct[a])
        samples["C_minus_B"].append(pct["C"]-pct["B"])
    intervals = {}
    for key, sample in samples.items():
        q = statistics.quantiles(sample, n=1000, method="inclusive")
        intervals[key] = [q[24], q[974]]
    strata = []
    for variable in ("category", "relation", "origin", "coverage"):
        def label(row: dict) -> str:
            if variable == "coverage":
                return "none" if row["relation"] == "absent" else "relevant"
            return row[variable]
        for group in sorted({label(r) for r in rows}):
            subset = [r for r in rows if label(r) == group]
            counts = {a: sum(r["verified"] for r in subset if r["strategy"] == a) for a in ARMS}
            strata.append({"group": variable, "label": group, "cases": len(subset)//3, **counts})
    efficiency = {}
    for metric in ("tokens", "repair_s", "active_s", "calls", "patches"):
        deltas = [lookup[c, "C"][metric] - lookup[c, "B"][metric] for c in cases
                  if all(lookup[c, a][metric] is not None for a in ("B", "C"))]
        efficiency[metric] = {"paired_cases": len(deltas),
                              "mean_C_minus_B": statistics.mean(deltas) if deltas else None,
                              "median_C_minus_B": statistics.median(deltas) if deltas else None,
                              "C_greater": sum(d > 0 for d in deltas),
                              "B_greater": sum(d < 0 for d in deltas)}
    same = {}
    for field in ("candidate_sha256", "score_sha256"):
        paired = [(lookup[c,"B"][field], lookup[c,"C"][field]) for c in cases]
        same[field] = [c for c,(b,v) in zip(cases, paired, strict=True) if b and b == v]
    return {"arms": arms, "paired_cases": outcomes, "identical_BC": same, "paired_efficiency": efficiency, "C_minus_B_pp":
            100*(arms["C"]["verified"]-arms["B"]["verified"])/len(cases),
            "case_bootstrap_95_pct": intervals, "strata": strata}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=ROOT/"results/phase4/p0-01")
    parser.add_argument("--output", type=Path, default=ROOT/"results/processed/p0-01")
    parser.add_argument("--replay", action="store_true", help="Re-evaluate every scored final patch under WASI")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / "src"))
    rows = read_campaign(args.runs, args.replay)
    results = summarize(rows)
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "run_metrics.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (args.output / "summary.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    print(f"Reconciled {len(rows)} scheduled records. Paired difference {results['C_minus_B_pp']:+g} pp.")


if __name__ == "__main__":
    main()

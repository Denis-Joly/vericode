"""Combine the prospective endpoints and the explicitly retrospective first two cohorts."""
from collections import Counter
from pathlib import Path
from run import ARMS, ROOT, SPECS, envelope, read, write_record

BASE = ROOT / "results/upstream-agent"
NAMES = {"networkx":"NetworkX", "cpython":"CPython", "more-itertools":"more-itertools",
         "pypdf":"PyPDF2", "tree":"TheAlgorithms", "exports":"boltons", "subtract":"SymPy"}
RULES = {"networkx":"S8493", "cpython":"S3984", "more-itertools":"S8493", "pypdf":"S8493",
         **{c:s["rule"].split(":")[1] for c,s in SPECS.items()}}


def observations():
    rows = []
    for n in (1,2,3):
        records = BASE / f"review-{n:02}"
        cases = read(records / "evaluation.json")["cases"]
        for case, group in cases.items():
            for arm in ARMS:
                entry = group[arm]
                reply = read(records/f"{case}-{arm}.json")["completion"]
                fmt,body = envelope(reply["answer"])
                conforms = fmt in {"bare","enclosing fence"}
                if n == 3:
                    assert entry["envelope"] == fmt and entry["format_ok"] == conforms
                    native = entry["tests"]
                    syntax = entry["syntax_ok"]
                    target = native["target"] == "pass" if native else None
                    clean = native["clean"] if native else None
                else:
                    if "invalid_replacement" in entry:
                        assert (case,arm,fmt) == ("pypdf","raw","surrounding prose")
                        recovery = read(records/"sensitivity.json")
                        assert recovery["identical_to_explained_module"] and recovery["source_sha256"] == group["explained"]["sha256"]
                        entry = recovery["native"]
                    native = entry["surrounding"]
                    assert body is not None
                    syntax = True
                    target = entry["regression"]["exit_code"] == 0
                    clean = native["exit_code"] == 0 and native["passed"] == native["total"]
                rows.append({"cohort":n,"case":case,"project":NAMES[case],"rule":RULES[case],
                            "arm":arm,"envelope":fmt,"format_ok":conforms,"syntax_ok":syntax,
                            "target_pass":target,"passed":native["passed"] if native else None,
                            "total":native["total"] if native else group["maintainer"]["total"],
                            "group_pass":clean,"strict_success":bool(conforms and clean),
                            "tokens":reply["usage"]["total_tokens"]})
    return rows


def summarize(rows):
    results = {}
    for arm in ARMS:
        items = [r for r in rows if r["arm"]==arm]
        out = {key:sum(r[key] is True for r in items) for key in
               ("format_ok","syntax_ok","target_pass","group_pass","strict_success")}
        out.update(attempts=len(items),tested=sum(r["group_pass"] is not None for r in items),
                   tokens=sum(r["tokens"] for r in items))
        if arm != "tests":
            pairs = Counter()
            for r in items:
                other, = [t for t in rows if t["arm"]=="tests" and t["case"]==r["case"]]
                x,y = r["group_pass"],other["group_pass"]
                if x is None or y is None:
                    pairs["unscored"] += 1
                else:
                    pairs["tie" if x==y else ("win" if x else "loss")] += 1
            out["vs_tests_only"] = {k:pairs[k] for k in ("win","tie","loss","unscored")}
        results[arm]=out
    return results


if __name__ == "__main__":
    rows = observations()
    write_record(BASE/"review-03"/"summary.json",
                 {"rows":rows,"new_cases":summarize([r for r in rows if r["cohort"]==3]),"all_cases":summarize(rows)})

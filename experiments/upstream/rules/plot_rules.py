"""Plot behavior by rule, the response-format endpoint, and post-repair scanner findings."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"extension"))
from figures import GREY, ORANGE, TEAL, save

ROOT = HERE.parents[2]
RECORDS = ROOT/"results/upstream-agent/review-03"
read = lambda p: json.loads(p.read_text())
summary = read(RECORDS/"summary.json")
rows = {(r["case"],r["arm"]):r for r in summary["rows"]}
ARMS = ["tests","raw","explained"]
OLD = ["networkx","cpython","more-itertools","pypdf"]
NEW = ["tree","exports","subtract"]


def header(ax, letter, name):
    ax.set_title(f"{letter}   {name}",loc="left",weight="bold",fontsize=11,pad=12)


def matrix(ax, cases, letter, title):
    header(ax,letter,title)
    ax.axis("off")
    ax.set_xlim(-1.95,3.05)
    ax.set_ylim(4.0,-.85)
    for j,title in enumerate(["Tests only","Raw","Explained"]):
        ax.text(j+.48,-.44,title,ha="center",fontsize=8.3,weight="bold")
    for y,case in enumerate(cases):
        r=rows[case,"tests"]
        ax.text(-.09,y+.08,r["project"],ha="right",weight="bold",fontsize=9.2)
        ax.text(-.09,y+.39,r["rule"],ha="right",fontsize=7.9,color=GREY)
        for j,arm in enumerate(ARMS):
            r=rows[case,arm]
            fc,ink=("#dceee8",TEAL) if r["group_pass"] else ("#f5eee3",ORANGE)
            ax.add_patch(Rectangle((j+.015,y-.19),.94,.75,facecolor=fc,edgecolor="white",lw=.7))
            label=f"{r['passed']}/{r['total']}" if r["passed"] is not None else "n/a"
            if not r["format_ok"]:label+="*"
            ax.text(j+.48,y+.17,label,ha="center",va="center",fontsize=10,weight="bold",color=ink)


def outcomes():
    fig,axes=plt.subplots(1,2,figsize=(8.7,3.10))
    fig.subplots_adjust(left=.025,right=.985,top=.78,bottom=.11,wspace=.12)
    matrix(axes[0],NEW,"a","Three new rules")
    matrix(axes[1],OLD,"b","Four earlier cases")
    fig.text(.50,.03,"* PyPDF2 raw code passed after extracting its single fenced block.",ha="center",fontsize=8.6,color=GREY)
    save(fig,"04-rule-outcomes")


def grouped_counts(labels, series, *, ylabel, tick_max, headroom):
    """Draw a single-column count comparison with a shared grayscale legend."""
    fig, ax = plt.subplots(figsize=(3.35, 2.02))
    fig.subplots_adjust(left=.15, right=.98, bottom=.20, top=.82)

    bar_width = .24
    for index, ((name, values), shade) in enumerate(zip(series, ("white", "0.64", "0.15"), strict=True)):
        centers = [x + (index - 1) * bar_width for x in range(len(labels))]
        bars = ax.bar(centers, values, width=bar_width, label=name,
                      color=shade, edgecolor="0.15", linewidth=.55)
        ax.bar_label(bars, padding=1.5, fontsize=7.8, color="0.10")

    ax.set_xlim(-.52, len(labels) - .48)
    ax.set_ylim(0, tick_max + headroom)
    ax.set_xticks(range(len(labels)), labels)
    ax.set_yticks(range(tick_max + 1))
    ax.set_ylabel(ylabel, fontsize=8.5, color="0.10")
    ax.tick_params(axis="both", labelsize=8, colors="0.10", width=.5, length=2.5)
    ax.tick_params(axis="x", length=0, pad=4)
    for spine in ax.spines.values():
        spine.set_color("0.30")
        spine.set_linewidth(.5)
    fig.legend(loc="upper center", bbox_to_anchor=(.51, .99), ncol=3,
               frameon=False, fontsize=7.8, columnspacing=.85,
               handlelength=1.0, handletextpad=.36, labelcolor="0.10")
    return fig


def endpoints():
    metrics = [
        ("format_ok", "Response\nformat"),
        ("target_pass", "Target\ntest"),
        ("group_pass", "Whole\ngroup"),
        ("strict_success", "Format +\ngroup"),
    ]
    data = summary["all_cases"]
    series = []
    for arm, name in (("tests", "Baseline"), ("raw", "Raw warning"), ("explained", "Explained warning")):
        series.append((name, [data[arm][key] for key, _ in metrics]))
    projects = len({row["case"] for row in summary["rows"]})
    fig = grouped_counts([label for _, label in metrics], series,
                         ylabel=f"Projects (of {projects})", tick_max=projects, headroom=.9)
    save(fig, "05-format-and-behavior")


def rescans():
    candidates = read(RECORDS / "evaluation.json")["cases"]
    controls = read(HERE / "scans.json")
    rescanned = read(RECORDS / "post-scans.json")["scans_by_sha256"]
    labels = []
    series = [("Buggy parent", []), ("Raw patch", []), ("Maintainer fix", [])]
    for case in NEW:
        result = rows[case, "raw"]
        labels.append(f"{result['project']}\n{result['rule']} · {result['passed']}/{result['total']}")
        rule = "python:" + result["rule"]
        digest = candidates[case]["raw"]["source_sha256"]
        scans = (controls[case]["before"], rescanned[digest], controls[case]["after"])
        for (_, counts), scan in zip(series, scans, strict=True):
            counts.append(sum(finding["rule"] == rule for finding in scan["findings"]))

    highest_count = max(max(counts) for _, counts in series)
    fig = grouped_counts(labels, series, ylabel="Selected-rule findings",
                         tick_max=highest_count, headroom=.45)
    save(fig, "06-post-repair-findings")


if __name__ == "__main__":
    outcomes()
    endpoints()
    rescans()

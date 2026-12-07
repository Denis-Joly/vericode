"""Render Phase 4 figures from the reconciled P0 tables (Matplotlib 3.10.8)."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import MaxNLocator, PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
ARMS = ("A", "B", "C")
NAMES = ("A   One-shot", "B   Test-guided", "C   Tests + Sonar")
INK, MUTED, GRID = "#142d3a", "#476371", "#d7e1e5"
COLORS = ["#81959f", "#376bb1", "#00816e"]
plt.rcParams.update({"font.size": 11, "axes.labelcolor": INK, "text.color": INK,
                     "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": GRID,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "font.family": "DejaVu Sans"})


def header(fig, title: str, subtitle: str) -> None:
    fig.text(0.045, 0.935, title, fontsize=19, weight="bold", va="top")
    fig.text(0.045, 0.84, subtitle, fontsize=10.5, color=MUTED, va="top")


def finish(fig, path: Path) -> None:
    fig.savefig(path, dpi=220, facecolor="white")
    plt.close(fig)


def success(summary: dict, out: Path) -> None:
    arms = summary["arms"]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    fig.subplots_adjust(left=0.24, right=0.88, top=0.72, bottom=0.25)
    header(fig, "Independently verified repairs", "10 paired cases per strategy  ·  One run per case and strategy")
    for y, (a, color) in enumerate(zip(ARMS, COLORS, strict=True)):
        n = arms[a]["verified"]
        pct = 100*n/arms[a]["scheduled"]
        lo, hi = summary["case_bootstrap_95_pct"][a]
        ax.plot([lo, hi], [y, y], color=color, lw=3, solid_capstyle="round")
        ax.scatter([lo, hi], [y, y], marker="|", color=color, s=75)
        ax.scatter(pct, y, s=105, color=color, ec="white", zorder=3)
        ax.text(1.06, y, f"{n}/10", transform=ax.get_yaxis_transform(), va="center", ha="center",
                weight="bold", color=color)
    ax.set(yticks=[0,1,2], yticklabels=NAMES, ylim=(2.55,-0.55), xlim=(-2,102),
           xticks=[0,20,40,60,80,100], xlabel="Verified repair rate")
    ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.grid(axis="x", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0, pad=8)
    fig.text(0.045, 0.055, "Lines show descriptive 95% case-bootstrap intervals across the frozen cohort.",
             color=MUTED, fontsize=9)
    finish(fig, out / "01-verified-repairs.png")


def case_map(rows: list[dict], out: Path) -> None:
    names = {"QuixBugs algorithm": "Public algorithms", "original logic": "Original logic",
             "exception handling": "Exceptions", "defensive security": "Privacy",
             "maintainability": "Maintainability"}
    by_case = {(r["case"], r["strategy"]): r for r in rows}
    cases = list(dict.fromkeys(r["case"] for r in rows))
    fig, ax = plt.subplots(figsize=(10, 6.4))
    fig.subplots_adjust(left=0.045, right=0.96, top=0.78, bottom=0.13)
    header(fig, "Repair outcomes by case", "The same ten cases appear in A, B and C. Coverage was labeled before generation.")
    ax.set(xlim=(0, 10.8), ylim=(10.2,-0.95))
    ax.axis("off")
    for x, label in [(0, "Category"), (2.2, "Case"), (5.0, "Initial finding"), (7.65, "A"), (8.8, "B"), (9.95, "C")]:
        ax.text(x, -0.62, label, weight="bold", fontsize=10, ha="center" if x>7 else "left")
    prev = None
    for y, case in enumerate(cases):
        row = by_case[case, "B"]
        if prev != row["category"]:
            ax.axhline(y-0.43, lw=0.8, color=GRID)
            ax.text(0, y, names[row["category"]], va="center", fontsize=10, weight="bold")
        prev = row["category"]
        ax.text(2.2,y,case,va="center",fontsize=10)
        ax.text(5.0,y,{"absent":"None","direct":"Direct","indirect":"Indirect"}[row["relation"]],
                va="center",fontsize=10,color=MUTED)
        for x, arm in zip((7.65,8.8,9.95),ARMS,strict=True):
            status = by_case[case, arm]["status"]
            if status == "verified":
                bg, fg, text = "#c7e8df", "#005647", "Pass"
            elif status == "failed_acceptance":
                bg, fg, text = "#f1e7e1", "#75492f", "Fail"
            else:
                bg, fg, text = "#e7e7ef", "#494862", "Other"
            ax.add_patch(Rectangle((x-0.47,y-0.33),0.94,0.66,color=bg,lw=0))
            ax.text(x,y,text,ha="center",va="center",color=fg,weight="bold",fontsize=9)
    fig.text(0.045,0.055,"Pass requires all visible, hidden and applicable policy checks. Each category contains two cases.",
             fontsize=9,color=MUTED)
    finish(fig,out/"02-case-outcomes.png")


def resources(summary: dict, out: Path) -> None:
    fig, axes = plt.subplots(1,3,figsize=(10,4.65),gridspec_kw={"width_ratios":[1,1,1.15]})
    fig.subplots_adjust(left=0.18,right=0.96,top=0.65,bottom=0.21,wspace=0.33)
    header(fig,"Verified repairs and computational cost","Totals over 10 cases per strategy  ·  Local inference  ·  $0 in API fees")
    for j,(ax,key,label) in enumerate(zip(axes,("verified","tokens","repair_s"),
                                           ("Verified cases","Model tokens","Repair time (s)"),strict=True)):
        values = [summary["arms"][a][key] for a in ARMS]
        maxval = max(max(values),1)
        ax.set_title(label,loc="left",fontsize=11,weight="bold")
        ax.barh(range(3),values,height=0.43,color=COLORS)
        ax.set(xlim=(0,10.9 if j==0 else maxval*1.39),ylim=(2.65,-0.65),
               yticks=range(3),yticklabels=NAMES if j==0 else [])
        ax.xaxis.set_major_locator(MaxNLocator(nbins=3,integer=True))
        ax.set_axisbelow(True)
        ax.grid(axis="x",color=GRID,lw=0.7)
        ax.tick_params(axis="both",length=0,pad=5,labelsize=9)
        for i,value in enumerate(values):
            ax.annotate(f"{value:,.0f}",(value,i),xytext=(4,0),textcoords="offset points",
                        va="center",fontsize=10,weight="bold")
    fig.text(0.045,0.055,"Repair time includes in-loop scans for C. Final independent scoring and post-hoc scans are excluded.",
             color=MUTED,fontsize=9)
    finish(fig,out/"03-cost-performance.png")


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,default=ROOT/"results/processed/p0-01")
    parser.add_argument("--output",type=Path,default=ROOT/"results/figures/p0-01")
    args=parser.parse_args()
    summary=json.loads((args.data/"summary.json").read_text())
    with (args.data/"run_metrics.csv").open() as stream:
        rows=list(csv.DictReader(stream))
    args.output.mkdir(parents=True,exist_ok=True)
    success(summary,args.output)
    case_map(rows,args.output)
    resources(summary,args.output)


if __name__=="__main__":
    main()

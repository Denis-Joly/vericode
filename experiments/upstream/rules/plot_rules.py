"""Plot behavior by rule, the response-format endpoint, and post-repair scanner findings."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"extension"))
from figures import ARM_COLORS, GREY, INK, ORANGE, TEAL, frame, save

ROOT = HERE.parents[2]
RECORDS = ROOT/"results/upstream-agent/review-03"
read = lambda p: json.loads(p.read_text())
summary = read(RECORDS/"summary.json")
rows = {(r["case"],r["arm"]):r for r in summary["rows"]}
ARMS = ["tests","raw","explained"]
LABELS = ["Tests only","Raw warning","Explained"]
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


def endpoints():
    fig,axes=plt.subplots(1,2,figsize=(8.3,3.28),gridspec_kw={"width_ratios":[1.20,1]})
    fig.subplots_adjust(left=.20,right=.99,top=.77,bottom=.18,wspace=.48)
    data=summary["all_cases"]
    for ax,(letter,title,keys,labels) in zip(axes,[
        ("a","Format and upstream tests",["format_ok","target_pass","group_pass"],
         ["Conforming reply","Reported target passes","Whole group passes"]),
        ("b","Complete repairs",["group_pass","strict_success"],["Code recovered","Strict format required"])]):
        header(ax,letter,title)
        for i,k in enumerate(keys):
            for j,arm in enumerate(ARMS):
                y=i+(j-1)*.22
                n=data[arm][k]
                ax.hlines(y,0,n,color=ARM_COLORS[j],alpha=.36,lw=1.4)
                ax.scatter(n,y,s=29,marker=["o","s","D"][j],color=ARM_COLORS[j],zorder=2)
                ax.annotate(str(n),(n,y),xytext=(6,0),textcoords="offset points",va="center",fontsize=8.3)
        ax.set_yticks(range(len(keys)),labels,fontsize=8.2)
        ax.set_xlim(0,7.9);ax.set_ylim(len(keys)-.48,-.46);ax.set_xticks([0,2,4,6,7])
        ax.set_xlabel("Projects (out of seven)",fontsize=8.5);frame(ax)
        ax.spines["left"].set_visible(False);ax.tick_params(axis="y",length=0)
    handles=[Line2D([],[],ls="",marker=m,color=c,label=l) for m,c,l in zip(["o","s","D"],ARM_COLORS,LABELS)]
    fig.legend(handles=handles,loc="upper center",bbox_to_anchor=(.55,.985),frameon=False,ncol=3,fontsize=8.5)
    save(fig,"05-format-and-behavior")


def rescans():
    ev=read(RECORDS/"evaluation.json")["cases"]
    scans=read(HERE/"scans.json")
    post=read(RECORDS/"post-scans.json")["scans_by_sha256"]
    fig,axes=plt.subplots(1,3,figsize=(8.25,3.1),sharey=True)
    fig.subplots_adjust(left=.11,right=.975,top=.71,bottom=.27,wspace=.30)
    for ax,case,letter in zip(axes,NEW,"abc"):
        spec=rows[case,"raw"]
        rule="python:"+spec["rule"]
        codes=[scans[case]["before"],post[ev[case]["raw"]["source_sha256"]],scans[case]["after"]]
        counts=[sum(f["rule"]==rule for f in item["findings"]) for item in codes]
        header(ax,letter,spec["project"]+" · "+spec["rule"])
        ax.bar(range(3),counts,width=.55,color=["#8b999e",ARM_COLORS[1],TEAL])
        for i,n in enumerate(counts):
            ax.text(i,n+.05,str(n),ha="center",fontsize=9,weight="bold")
        ax.set_ylim(0,2.45);ax.set_yticks([0,1,2]);ax.set_xlim(-.58,2.58)
        ax.set_xticks(range(3),["Parent","Raw","Fix"],fontsize=8.4);frame(ax)
        ax.text(.5,-.33,f"Raw patch: {spec['passed']}/{spec['total']} tests",transform=ax.transAxes,
                ha="center",fontsize=9,color=TEAL if spec["group_pass"] else ORANGE,weight="bold")
    axes[0].set_ylabel("Target-rule findings",fontsize=9)
    save(fig,"06-post-repair-findings")


if __name__ == "__main__":
    outcomes()
    endpoints()
    rescans()

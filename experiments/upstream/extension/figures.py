"""Draw the three upstream repair figures from archived machine-readable observations."""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "results/upstream-agent"
OUT = ROOT / "results/figures/upstream"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":9, "svg.fonttype":"path",
                     "svg.hashsalt":"vericode-upstream", "axes.linewidth":0.7,
                     "axes.edgecolor":"#78838b", "text.color":"#162b35",
                     "axes.labelcolor":"#162b35", "xtick.color":"#344b54", "ytick.color":"#344b54"})
INK, GREY, TEAL, ORANGE = "#162b35", "#526772", "#076758", "#994917"
ARMS = ["tests","raw","explained"]
LABELS = ["Tests only","Raw warning","+ explanation"]
ARM_COLORS = ["#627381","#2471a0","#864e85"]
NAMES = {"networkx":"NetworkX","cpython":"CPython","more-itertools":"more-itertools","pypdf":"PyPDF2"}
DIRS = [RESULTS / f"review-{i:02}" for i in (1,2)]
COHORTS = [json.loads((d/"evaluation.json").read_text())["cases"] for d in DIRS]
CASES = {k:v for c in COHORTS for k,v in c.items()}
SENS = json.loads((DIRS[1]/"sensitivity.json").read_text())


def clean(row):
    r = row.get("surrounding")
    return r is not None and r["passed"] == r["total"] and r["exit_code"] == 0


def group_counts(cohort):
    return [sum(clean(v[a]) for v in cohort.values()) for a in ARMS]


def save(fig, name):
    for ext in ("svg","png"):
        path = OUT / f"{name}.{ext}"
        fig.savefig(path,dpi=300,facecolor="white",
                    metadata={"Date":None} if ext == "svg" else None)
        if ext == "svg":
            path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")
    plt.close(fig)


def panel(ax, letter, title):
    ax.text(0,1.09,letter,transform=ax.transAxes,ha="left",va="bottom",weight="bold",fontsize=13)
    ax.text(.085,1.095,title,transform=ax.transAxes,ha="left",va="bottom",weight="bold",fontsize=10)


def frame(ax):
    ax.spines[["top","right"]].set_visible(False)
    ax.tick_params(length=3)


def figure1():
    fig = plt.figure(figsize=(8.1,3.55))
    grid = fig.add_gridspec(1,2,left=.04,right=.97,top=.77,bottom=.23,wspace=.22,width_ratios=[1.42,1])
    ax = fig.add_subplot(grid[0])
    panel(ax,"a","Upstream tests passed")
    ax.set_xlim(-1.52,3.0); ax.set_ylim(3.68,-.75); ax.axis("off")
    for j,label in enumerate(["Tests only","Raw","Explained"]):
        ax.text(j+.49,-.47,label,ha="center",fontsize=8.8)
    for i,(case,entries) in enumerate(CASES.items()):
        ax.text(-.1,i+.24,NAMES[case],ha="right",va="center",fontsize=9)
        for j,arm in enumerate(ARMS):
            val=entries[arm].get("surrounding")
            if val is None: label,color,fg="Invalid","#ebe5eb","#624668"
            elif clean(entries[arm]): label,color,fg=f"{val['passed']}/{val['total']}","#daeee7",TEAL
            else: label,color,fg=f"{val['passed']}/{val['total']}","#faeddb",ORANGE
            ax.add_patch(Rectangle((j+.02,i-.12),.94,.72,facecolor=color,edgecolor="none"))
            ax.text(j+.49,i+.24,label,ha="center",va="center",weight="bold",color=fg)
    ax.hlines(1.75,-1.40,2.98,color="#99a8ac",lw=.7)
    ax = fig.add_subplot(grid[1])
    panel(ax,"b","Projects passing every test")
    x = np.arange(2)
    ax.set_ylim(0,2.42); ax.set_xlim(-.49,1.49)
    ax.set_xticks(x,["Original pair","New pair"]);ax.set_yticks([0,1,2])
    ax.set_axisbelow(True);ax.yaxis.grid(color="#e1e6e8",lw=.7)
    for j,(label,color) in enumerate(zip(LABELS,ARM_COLORS)):
        counts = [group_counts(c)[j] for c in COHORTS]
        pos=x+(j-1)*.24
        ax.bar(pos,counts,width=.20,color=color,label=label)
        for k,v in zip(pos,counts):
            ax.text(k,v+.055,str(v),ha="center",va="bottom",fontsize=9,color=color,weight="bold")
    frame(ax)
    handles=[Line2D([],[],marker="s",ls="none",color=c,markersize=7,label=l)
             for l,c in zip(["Tests only","Raw warning","Warning + explanation"],ARM_COLORS)]
    fig.legend(handles=handles,ncol=3,loc="lower center",bbox_to_anchor=(.5,.0),frameon=False,fontsize=8.3,
               columnspacing=2.5,handletextpad=.3)
    save(fig,"01-paired-outcomes")


def figure2():
    fig=plt.figure(figsize=(8.1,3.45))
    grid=fig.add_gridspec(1,2,left=.04,right=.98,top=.80,bottom=.19,wspace=.12,width_ratios=[1.03,1])
    ax=fig.add_subplot(grid[0]);panel(ax,"a","more-itertools · four tests")
    ax.set_xlim(-1.75,3);ax.set_ylim(4,-1);ax.axis("off")
    checks=[("Even length","test_even"),("Odd length","test_odd"),("Generator input","test_generator"),
            ("Non-iterable input","test_intersperse_not_iterable")]
    for j,label in enumerate(["Tests","Raw","Explained"]):
        ax.text(j+.45,-.59,label,ha="center",fontsize=8.3)
    for i,(name,method) in enumerate(checks):
        ax.text(-.05,i+.3,name,ha="right",va="center",fontsize=8.5)
        for j,arm in enumerate(ARMS):
            actual=CASES["more-itertools"][arm]["surrounding"]["observations"]
            state=next(v for k,v in actual.items() if k.endswith("."+method))
            ok=state=="pass"
            ax.scatter(j+.45,i+.3,marker="o" if ok else "x",s=60 if ok else 48,c=TEAL if ok else ORANGE,lw=1.3)
    ax.legend(handles=[Line2D([],[],marker="o",color=TEAL,ls="",label="Passed"),
                       Line2D([],[],marker="x",color=ORANGE,ls="",label="Failed")],
              loc="lower center",bbox_to_anchor=(.52,-.20),ncol=2,frameon=False,fontsize=8.4)
    ax=fig.add_subplot(grid[1]);panel(ax,"b","PyPDF2 · one code block, two replies")
    ax.axis("off"); ax.set_xlim(0,1);ax.set_ylim(0,1)
    cols=[(.02,"Raw warning"),(.54,"Warning + explanation")]
    for x,title in cols:
        ax.text(x+.20,.92,title,ha="center",va="center",weight="bold",fontsize=8.3)
    for x,t,sub,color in [(.02,"Prose + code fence","Parser rejects reply",ORANGE),
                          (.54,"Code fence only","Parser accepts reply",TEAL)]:
        ax.add_patch(Rectangle((x,.50),.41,.28,fc="#f4f6f6",ec="#cdd8d8",lw=.7))
        ax.text(x+.205,.68,t,ha="center",va="center",fontsize=8.3)
        ax.text(x+.205,.58,sub,ha="center",va="center",fontsize=7.6,color=color)
        ax.annotate("",xy=(x+.205,.34),xytext=(x+.205,.49),arrowprops={"arrowstyle":"->","lw":.9,"color":GREY})
    ax.text(.225,.24,"No patch tested",ha="center",weight="bold",color=ORANGE,fontsize=8.6)
    native=CASES["pypdf"]["explained"]["surrounding"]
    ax.text(.745,.24,f"{native['passed']}/{native['total']} tests pass",ha="center",weight="bold",color=TEAL,fontsize=8.6)
    assert SENS["identical_to_explained_module"] and SENS["native"]["surrounding"]["clean"]
    ax.text(.48,-.13,"Extracting the raw fence also passes 3/3 (post hoc).",ha="center",fontsize=8.2)
    save(fig,"02-repair-mechanisms")


def figure3():
    fig,axes=plt.subplots(1,2,figsize=(8.1,3.25))
    fig.subplots_adjust(left=.085,right=.955,bottom=.22,top=.75,wspace=.30)
    for i,(ax,cohort,d) in enumerate(zip(axes,COHORTS,DIRS)):
        panel(ax,"ab"[i],["Original pair","New pair"][i])
        ax.set_xlim(315,690);ax.set_ylim(-.32,2.42);ax.set_yticks([0,1,2])
        ax.set_xticks([350,450,550,650]);ax.set_xlabel("Total tokens for two projects",fontsize=8.7)
        frame(ax);ax.set_axisbelow(True);ax.grid(color="#e1e6e8",lw=.6)
        if i==0:ax.set_ylabel("Projects passing every test",fontsize=8.7)
        for j,(arm,marker) in enumerate(zip(ARMS,["o","s","D"])):
            tokens=sum(json.loads((d/f"{case}-{arm}.json").read_text())["completion"]["usage"]["total_tokens"] for case in cohort)
            score=group_counts(cohort)[j]
            ax.scatter(tokens,score,s=55,c=ARM_COLORS[j],marker=marker,zorder=3)
            label=["Tests","Raw","Explained"][j]
            dx,dy = (0,-18) if i == 0 and j == 1 else (0,12)
            ax.annotate(f"{label} · {tokens}",(tokens,score),xytext=(dx,dy),textcoords="offset points",
                        ha="center",va="center",fontsize=8,color=ARM_COLORS[j])
    save(fig,"03-token-cost")

if __name__ == "__main__":
    figure1()
    figure2()
    figure3()

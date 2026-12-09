#import "style.typ": *
#show: stylesheet
#set document(title: "When does a Sonar warning help repair a Python bug?")
#show heading: set text(font: sans, fill: ink)
#show heading.where(level: 1): set text(size: 17pt)
#show heading.where(level: 2): set text(size: 12pt)
#set par(spacing: 1.12em)
#let archive = "https://github.com/Denis-Joly/vericode/blob/30e2bfa692a16d74299a3e21e35daeb2339d6f90/"

#title[When does a Sonar warning help repair a Python bug?]

= Introduction

A failing test can identify the behavior a patch must restore. A static-analysis warning can also point to the statement responsible or suggest an edit. We asked whether adding a SonarQube warning to a failing-test summary helped a language model produce a patch that passed both the reported regression and neighboring checks. We compared three prompts on the same seven historical Python defects, with one attempt per prompt and defect.

= Methods

*Case selection.* We selected one defect per project with a recorded warning at the fault and an upstream maintainer fix. For each, the target check failed on the buggy revision and passed on the fixed revision. The first two cohorts comprised NetworkX and CPython, then more-itertools and PyPDF2. The final cohort added TheAlgorithms/Python, boltons and SymPy, each with a rule absent from the first four cases. Together the seven defects covered five rules. We fixed the cases, prompts and scoring procedure for the final cohort before its nine model calls. #link("https://github.com/Denis-Joly/vericode/blob/c9bc79192176eff8f0f2f4d37b6d5f9b7aa70452/experiments/upstream/rules/PROTOCOL.md")[Protocol at c9bc791]

*Repair conditions.* Every prompt supplied the same localized block of buggy code and a summary of the failing test for that case. The figures label this baseline “Tests only.” The raw-warning condition added the Sonar rule, line and message. The explained-warning condition also supplied two sentences about the rule. Each prompt requested a replacement block in one call. The model received no feedback on its patch and saw neither the maintainer edit nor the neighboring test results. We used Qwen2.5-Coder-1.5B-Instruct (Q4_K_M), greedy decoding, seed 17, a 2,048-token context and a 384-token output limit.

*Behavioral evaluation.* We ran the target and its predefined group under Python 3.8.20. The main outcome was a pass on every check in the group. We also recorded whether the target alone passed. Each project contributed one paired comparison, regardless of the size of its group. Two groups used study adapters. For TheAlgorithms/Python we checked the output of the project's executable demonstration alongside three doctest groups. For boltons we exercised two published helper examples through a wildcard import alongside 14 existing tests.

*Response format.* The requested format allowed bare code or one enclosing fence, either unlabelled or marked as Python. If a reply included prose around a single such block, we extracted and tested the code unchanged. We report both a full-group pass after extraction and a strict pass that also requires the requested format. This distinction was prespecified for the final three cases and applied retrospectively to the twelve archived replies from the first four. The original scores for those cohorts remain in the archive.

#pagebreak()
= Results

All 21 replies yielded executable code. Across the seven projects, patches passed the entire selected group for 2/7 defects with the failing-test summary alone, 4/7 with a raw warning and 3/7 with an explained warning. On this outcome the raw warning gained two cases and tied on five. The explained warning gained one and tied on six. In the final three-project cohort, all nine replies met the format requirement and all three conditions passed the same one group, SymPy. Those nine calls used 3,005 tokens.

#chart("04-rule-outcomes")
#cap(1, [Checks passed in each project's predefined test group.], [The reported regression is included in each denominator. The asterisk marks the raw PyPDF2 reply whose code required extraction.])
#v(1.5mm)
Both additional passes with the raw warning occurred on S8493, the generator-termination rule. On NetworkX, replacing #raw("raise StopIteration") with #raw("return") reproduced the maintainer's module byte for byte and passed 16/16 tests. The explained patch fixed the empty-graph case but deleted setup needed by the other 15 tests. On more-itertools, both warning conditions improved from 0/4 to 3/4. One check still failed because the generator deferred the error for invalid input until iteration. #link(nx)[NetworkX fix] · #link(mi)[more-itertools fix]

#chart("05-format-and-behavior")
#cap(2, [Response format and behavioral outcomes across seven projects.], [Both warning conditions passed the target alone on 5/7 projects. The raw PyPDF2 reply contained prose before its code block. The recovered code matched the explained patch and passed all three tests. Requiring both a conforming reply and a full-group pass gave 2/7, 3/7 and 3/7 for the baseline, raw and explained conditions. #link(py)[PyPDF2 fix]])

#pagebreak()
== Post-repair findings

For the final three projects we rescanned the affected file after test scoring, once per distinct generated module (four in total). Figure 3 counts findings for the selected rule. The model received no feedback from these scans.

#chart("06-post-repair-findings")
#cap(3, [Findings before and after repair for the three additional rules.], [Bars show the buggy parent, the raw-warning patch and the maintainer fix. Annotations give checks passed by the raw-warning patch. The maintainer fixes passed 4/4, 16/16 and 3/3 checks, respectively.])
#v(1.5mm)
On TheAlgorithms/Python, all three patches changed the return annotation of #raw("__str__") but still returned a list. Printing the tree failed and S935 persisted. On boltons, both warning conditions deleted one stale export name. The S5807 count fell from two to one, but the remaining stale name still broke wildcard imports. On SymPy, the test summary specified the expected exception. All three conditions raised #raw("NotImplementedError"), cleared S5632 and passed 3/3. #link("https://github.com/TheAlgorithms/Python/commit/2595cf059d677c39513a9d75f1736bc5b84d6298")[TheAlgorithms fix] · #link("https://github.com/mahmoud/boltons/commit/469bb2679433b1229ba3978bdbc0e5bad5aac3ee")[boltons fix] · #link("https://github.com/sympy/sympy/commit/514a00afdd828ba48a7e3f0863ece80c8a401549")[SymPy fix]

= Discussion

The only raw warning that increased the number of full-group passes named a specific replacement statement. Even within that rule the outcome varied across projects. The NetworkX target alone would have credited the explained patch despite 15 regressions. On boltons, counting findings alone would have credited progress while both public examples still failed. In both cases the test group exposed behavior that the narrower measure missed.

== Threats to validity

Selection required a public fix and a warning at a known fault. The comparison therefore applies to repair after localization, in cases where a relevant warning is available. Three defects share S8493 and each remaining rule appears once. One model and one greedy attempt per condition limit generalization, and the historical fixes may have appeared in model training. Passing a finite group establishes only the behaviors exercised there. The raw PyPDF2 result also depends on a retrospective decision to evaluate a code block the original parser rejected.

#text(size: 10pt)[*Replication materials.* The archive contains the prompts, replies, patch diffs and individual test outcomes. #link(archive + "results/upstream-agent/review-03/summary.json")[All 21 outcomes] · #link(archive + "experiments/upstream/rules/README.md#reproduce")[Replay instructions]]

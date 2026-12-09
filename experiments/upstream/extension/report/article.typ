#import "workflow.typ": workflow

#let paper-title = [When Does a Sonar Warning Help Repair a Python Bug?]
#let artifact = "https://github.com/Denis-Joly/vericode"
#let archive = artifact + "/blob/321f16a777db47c6d7454980e9c28035b2ff967a/"
#let gutter = 18pt
#set document(title: paper-title, author: "VeriCode")
#set page(paper: "us-letter", margin: (x: 0.75in, top: 0.72in, bottom: 0.72in),
  numbering: "1", number-align: center, header: context {
    if counter(page).get().first() > 1 {
      set text(size: 8pt)
      [Sonar warnings in one-attempt Python repair #h(1fr) VeriCode, December 2026]
    }
  })
#set text(font: "Libertinus Serif", size: 10.25pt, lang: "en")
#set par(justify: true, leading: 0.50em, spacing: 0.80em)
#set heading(numbering: "1.1")
#show heading.where(level: 1): set text(size: 12pt)
#show heading.where(level: 2): set text(size: 10.6pt)
#show link: set text(fill: rgb("#25426a"))
#show cite: set text(fill: rgb("#51355b"))
#set figure(gap: 5pt)
#set figure.caption(separator: [. ])
#show figure.caption: it => {
  set text(size: 9pt)
  set par(justify: false)
  layout(size => align(if size.width > 4.5in { center } else { left }, [
    #context strong([#it.supplement #it.counter.display(it.numbering).]) #it.body
  ]))
}
#show figure.where(kind: table): set figure.caption(position: top)
#set raw(theme: none)
#show raw: set text(size: 0.88em)
#let summary = json("/results/upstream-agent/review-03/summary.json")
#let case-table() = {
  let rows = summary.rows.filter(r => r.arm == "tests")
  set text(size: 8.35pt)
  set table(stroke: none, inset: (x: 2.3pt, y: 2.6pt), align: (left, center, center, center, center))
  table(columns: (auto, auto, 1fr, 1fr, 1fr),
    table.hline(stroke: 0.8pt),
    table.header([*Project*], [*Rule*], [*Summary*], [*Raw*], [*Expl.*]),
    table.hline(stroke: 0.4pt),
    ..rows.map(base => {
      let group = summary.rows.filter(r => r.case == base.case)
      (base.project, base.rule, ..("tests", "raw", "explained").map(arm => {
        let r = group.find(r => r.arm == arm)
        let score = [#(r.passed)/#(r.total)#if not r.format_ok { super("*") }]
        if r.group_pass { strong(score) } else { score }
      }))
    }).flatten(),
    table.hline(stroke: 0.8pt))
}

#align(center)[
  #text(size: 20pt, weight: "bold", paper-title)
  #v(3pt)
  #text(size: 12pt)[VeriCode]
  #linebreak()
  #text(size: 9.5pt)[Research report · December 2026]
]
#v(4pt)

#columns(2, gutter: gutter)[
#heading(numbering: none)[Abstract]
A static warning can suggest a concrete repair for a failing program. We measured what that information added to a failing-test summary on seven historical Python bugs from seven projects. For each bug the same model made three independent attempts. One prompt contained the summary alone, one added a verbatim SonarQube warning, and one also explained the warning. All 21 replies yielded executable code. Patches passed the entire selected test group on 2/7, 4/7 and 3/7 bugs, respectively. Requiring the requested response format as well reduced the raw-warning result to 3/7. Both additional behavioral passes came from the same generator-termination rule. On one of those bugs, the explained patch fixed the reported failure but broke 15 previously passing tests.

*Keywords* #h(2pt) Automated program repair, static analysis, regression testing, language models.

= Introduction
A failing test and a static warning describe a defect from different directions. The test records what happened on one input. The warning can identify a language construct or suggest a replacement. Once the model has the faulty lines and the failing-test summary, how much does the warning add?

Patcas and Motogna evaluated six language models on SonarQube issues in Python and examined whether changes preserved behavior @patcas2026. CodeCureAgent combined warning classification, builds, rescanning and tests in Java projects @joos2026. Our comparison holds the localized input, model and generation budget fixed and varies only the diagnostic text. We ask two questions.

*RQ1.* On which bugs does a warning change whether the patch passes the full test group?\
*RQ2.* Does the answer change when we score the reported failure, the response format or the remaining warnings?

#colbreak()
= Methods
*Cases and controls.* We selected seven historical defects with a SonarQube finding at the fault, a failing target check on the parent revision and a passing maintainer fix. The first two cohorts comprised NetworkX and CPython, then more-itertools and PyPDF2. The final cohort added TheAlgorithms/Python, boltons and SymPy, each with a rule absent from the first four cases. We froze its nine prompts and scoring procedure before generation. #link(artifact + "/blob/c9bc79192176eff8f0f2f4d37b6d5f9b7aa70452/experiments/upstream/rules/PROTOCOL.md")[Frozen protocol]

*Model and budget.* We used Qwen2.5-Coder-1.5B-Instruct (Q4_K_M), greedy decoding, seed 17, a 2,048-token context and a 384-token output limit. Each condition received one independent call per defect.

*Prompts.* All conditions received the same localized source and failing-test summary for a given bug. The raw condition added the rule, line and message. The explained condition added two sentences about the rule as well. The model returned a replacement block. It had no access to the maintainer patch, neighboring results or feedback on its own edit.

*Test groups.* We ran each target with its predefined neighboring checks under Python 3.8.20. Two groups used study adapters. TheAlgorithms/Python combined the output of a published demonstration with three doctest groups. For boltons we ran two published examples through a wildcard import alongside 14 existing tests.

*Primary outcome.* We scored a behavioral pass when all checks in the predefined group passed after code extraction. We compared conditions within the same bug and weighted all seven bugs equally.

*Response format.* The required format allowed bare code or one enclosing fence (Python or unlabelled). For behavioral testing, we also extracted a single block surrounded by prose. A strict pass required both the requested format and a complete group pass.
]

#figure(workflow(), caption: [Experimental setup. Each bug is evaluated under three prompt conditions. Panel layout after Karakaya et al. @karakaya2025.])

#pagebreak()
#columns(2, gutter: gutter)[
= Results
== Behavioral outcomes
All 21 replies yielded code that compiled and ran. Each project counted once, whether its group contained three checks or 65. The raw-warning condition passed two groups that the summary alone failed and tied on the other five. The explained condition gained one and tied on six. Table 1 gives the counts within each group.

#figure(case-table(), kind: table, caption: [Checks passed per project. Bold indicates a complete group. The asterisk marks code recovered from a reply containing prose.])
Both raw-warning gains involved S8493. On NetworkX the warning suggested replacing #raw("raise StopIteration") with #raw("return"). The resulting module matched the maintainer's file byte for byte and passed 16/16. The explained patch also fixed the empty-graph case, but dropped initialization used by every other traversal test. That patch passed 1/16. #link("https://github.com/networkx/networkx/commit/7c016c49a8e5f9f5bf46406633ed27f5c74ae768")[Maintainer change]

On more-itertools, the third S8493 case, both warning conditions improved from 0/4 to 3/4. The revised generator still deferred the error for invalid input until iteration.

== Response format and target tests
Requiring only the reported target to pass gave identical totals for the raw and explained warnings. Requiring the surrounding checks to pass separated those conditions. Requiring the requested reply format as well brought them back to the same total (Figure 2).

Both warning conditions passed the target on 5/7 projects and produced identical passing modules on PyPDF2. Extra prose in the raw PyPDF2 reply accounted for the entire change under strict scoring. Raw alone passed strictly on NetworkX, and explained alone passed strictly on PyPDF2. The tie at 3/7 masks two disagreements. In CPython and SymPy, the summary already specified the expected exception and every condition passed the whole group.

#colbreak()
#figure(image("/results/figures/upstream/05-format-and-behavior.svg", width: 100%,
  alt: "Counts out of seven for summary, raw and explained conditions: format 7, 6, 7; target 2, 5, 5; group 2, 4, 3; strict 2, 3, 3."),
  caption: [Projects meeting each criterion, out of seven. Strict scoring requires the requested format and a complete group pass.])

== Changes in static findings
For the three additional rules we rescanned the affected file after test scoring, once per distinct generated module (four total). All nine replies conformed to the format. All three conditions passed the same one group, SymPy, and together consumed 3,005 tokens.

On boltons, both warning conditions deleted one stale export name. The target-rule count fell from two to one. The other stale name still broke wildcard imports, so both published examples failed while all 14 existing tests passed.

On TheAlgorithms/Python every patch changed the return annotation of #raw("__str__") but still returned a list. Printing the tree failed and S935 remained. On SymPy all three patches raised #raw("NotImplementedError"), cleared S5632 and passed 3/3.

All three maintainer fixes passed their complete groups. #link(archive + "results/upstream-agent/review-03/post-scans.json")[Archived rescans]

#figure(image("/results/figures/upstream/06-post-repair-findings.svg", width: 100%,
  alt: "Findings on the buggy parent, raw-warning patch and maintainer fix, followed by tests passed by the raw patch. TheAlgorithms: 1, 1, 0 and 3/4. boltons: 2, 1, 0 and 14/16. SymPy: 1, 0, 0 and 3/3."),
  caption: [Selected-rule findings per file. Fractions below each project give the tests passed by the raw-warning patch.])
]

#pagebreak()
#columns(2, gutter: gutter)[
= Discussion
== Summary
With the failing-test summary alone, the model passed the complete test group on 2/7 bugs. Adding a raw SonarQube warning raised that count to 4/7, and adding an explained warning yielded 3/7. Both gains with the raw warning came from the generator-termination rule S8493.

#heading(level: 3, numbering: none)[Interpretation in context]
Patcas and Motogna studied how often model edits resolved SonarQube issues in Python and examined whether those edits preserved behavior @patcas2026. CodeCureAgent evaluated a Java workflow that could inspect the repository, edit code and validate a patch @joos2026. Our paired comparison asks a narrower question. Given the same faulty lines and the same failing-test summary, what did the warning add to one repair attempt?

One plausible explanation is that a warning helps when it supplies an edit the test leaves open. On NetworkX, S8493 named the substitution that restored all 16 tests. On SymPy, the test summary already named the expected exception, and all three prompts passed. The more-itertools case shows the boundary of that explanation. The same generator rule helped restore ordinary iteration, but its suggested edit left the error for invalid input until the generator was consumed. The warning addressed only part of the contract.

Smith et al. used independent tests to show how a patch can satisfy the tests guiding a repair while breaking other behavior @smith2015. NetworkX illustrates that risk even when a static warning is available. The explained patch passed the named regression and broke the other 15 tests. On boltons the finding count fell, but wildcard imports still failed. PyPDF2 illustrates a different failure. The raw and explained replies yielded identical passing code, but only the explained reply met the requested format. For a repair tool, these outcomes call for distinct decisions about whether it can apply a reply automatically and whether the resulting edit preserves behavior.

== Limitations
All seven cases had public fixes and a warning at a known fault. Fault localization and warning prevalence therefore fall outside the comparison. Three bugs share one rule and each remaining rule appears once. One greedy attempt per condition on a single model provides no estimate of variation across generations or models. The fixes may have appeared in training. The groups exercise a finite set of behaviors, two use study-specific adapters, and the raw PyPDF2 result under extraction uses a retrospective scoring decision. The archive retains the original scores.

#colbreak()
== Next steps
*1. Separate rule effects from project effects.* Both additional full-group passes came from S8493. To test whether that pattern transfers, select defects from new projects before scanning, record how many qualify, and sample several projects per rule. Repeat the paired prompts on each eligible bug. Report gains and losses within each rule alongside the fraction of screened bugs with a relevant warning. This would distinguish the value of a warning when present from how often one is available.

*2. Isolate the information in the warning.* S8493 names a replacement statement, while the SymPy test summary already names the expected exception. On the same cases, independently vary whether the prompt supplies an edit hint and whether it explains the language rule. Match prompt lengths and hold code context, edit scope and output budget fixed. Record target passes, full-group passes and newly failing checks. Repeat on a second model to test whether the NetworkX regression recurs. Then widen the edit scope to a full function, a separate repair setting studied by Xia et al. @xia2023.

*3. Test behavior beyond the reported fault.* Before generating patches, reserve independent checks for unaffected traversal paths, eager error handling and the public import interface. Run those checks on the buggy and maintainer revisions first. Score every candidate against the same checks and report regressions even when the target passes. Freeze the extraction policy at the same time and report strict and recovered outcomes side by side. This extends the independent-test evaluation used by Smith et al. @smith2015.

#text(size: 9pt)[*Replication materials.* #link(archive + "results/upstream-agent/review-03/summary.json")[All 21 outcomes] · #link(artifact + "/blob/main/experiments/upstream/rules/README.md#reproduce")[Test and figure reproduction]]

#block[
#set text(size: 8.4pt)
#set par(justify: false, leading: 0.40em, spacing: 0.52em)
#bibliography("references.bib", title: [References], style: "association-for-computing-machinery")
]
]

#import "style.typ": *
#show: stylesheet
#kicker[Paired repair study · Seven projects / five rules]
#title[When does a Sonar warning help repair a Python bug?]
#text(size:14pt)[Raw warnings turned two failed repairs into full-group passes across seven projects. Both gains involved generator termination. Three newly tested rules produced no additional full-group passes, and all nine new replies were correctly formatted.]
#v(2mm)
#chart("04-rule-outcomes")
#cap(1,[Only the generator rule produced gains over tests alone.],[Cells give the number of passing checks in each project’s predefined group, including its reported target. Green marks a complete pass. Each project counts once regardless of group size. *a,* Nine prospective one-turn repairs covering three new rule types. *b,* Twelve archived repairs. The asterisk marks the earlier PyPDF2 response whose code was recovered and tested.])
#rule
#grid(columns:(1fr,1fr),gutter:6mm,
 [#section[Where the warning helped]
 On NetworkX, the raw message told the agent to replace an explicit #raw("raise StopIteration") with #raw("return"). The agent reproduced the maintainer’s module byte for byte, taking the group from 15/16 to 16/16. On PyPDF2, the same rule guided both diagnostic arms to working generator code. The raw response included prose and required extraction.

 On more-itertools, both diagnostic arms improved from 0/4 to 3/4. They repaired ordinary exhaustion but still deferred the error for non-iterable input. #link(nx)[NetworkX fix] · #link(mi)[more-itertools fix] · #link(py)[PyPDF2 fix]],
 [#section[How often the answer changed]
 Using recovered code, tests alone passed 2/7 complete groups, raw warnings 4/7 and explained warnings 3/7. Against the baseline, raw recorded two wins, five ties and zero losses on this binary endpoint. Explained warnings recorded one win and six ties.

 Ties can conceal damage. On NetworkX the explained response repaired the visible empty-graph case but deleted setup for other paths. It passed just 1/16 tests, down from 15/16 with tests alone. On CPython and SymPy, the test summary already specified which exception to raise. All three conditions passed both groups.])
#pagebreak()
#kicker[Evidence from three additional rules]
#title[Removing a finding and fixing a bug are separate outcomes]
#chart("06-post-repair-findings")
#cap(2,[Static findings on the parent, the raw-warning patch and the maintainer fix.],[Bars count only the selected rule on the entire affected file. All four distinct generated module digests in this cohort received fresh scans after test scoring. The annotations give passing checks for the raw patch. The three maintainer controls passed 4/4, 16/16 and 3/3.])
#rule
#grid(columns:(1fr,1fr),gutter:6mm,
 [#section[TheAlgorithms/Python · S935]
 Printing the segment tree raised #raw("TypeError") because #raw("__str__") returned a list. Each model response changed its annotation from #raw("None") to #raw("str") and left the returned list intact. All passed the three neighboring doctest groups and failed the printing demonstration. Sonar still flagged the return. The maintainer also wrapped the list in #raw("str(...)"). #link("https://github.com/TheAlgorithms/Python/commit/2595cf059d677c39513a9d75f1736bc5b84d6298")[Maintainer patch]

 #section[SymPy · S5632]
 Array–matrix subtraction tried to raise the singleton #raw("NotImplemented"). The upstream test expected #raw("NotImplementedError"). Every arm made that substitution, cleared the finding and passed 3/3. The maintainer’s version also describes the operand types in the exception message. #link("https://github.com/sympy/sympy/commit/514a00afdd828ba48a7e3f0863ece80c8a401549")[Maintainer patch and regression test]],
 [#section[boltons · S5807]
 Two stale strings in #raw("__all__") broke wildcard imports. Every arm received the two current public helper names as context. Both diagnostic arms received the finding for the first stale name. They deleted that entry, kept the second stale name and restored neither public export. The fresh scan fell from two findings to one. Both public-example checks still failed. The 14 existing strutils tests passed even on the buggy parent. The maintainer replaced both strings. #link("https://github.com/mahmoud/boltons/commit/469bb2679433b1229ba3978bdbc0e5bad5aac3ee")[Maintainer patch]

 #section[What the groups exercise]
 SymPy uses its unmodified fix-commit test file. The tree group combines the upstream’s executable main demonstration with its left, right and query doctests. The boltons group adds two published helper doctests to the native strutils tests, running them through the affected wildcard-import API. The output assertion and import setup are study adapters.])
#pagebreak()
#kicker[Measurement and interpretation]
#title[Separate response formatting from code behavior]
#chart("05-format-and-behavior")
#cap(3,[The scoring rule changes the comparison.],[*a,* The envelope check measures adherence to the requested response format. All 21 replies yielded compilable code and ran against their test groups. Passing the reported target is easier than passing the whole group. *b,* Requiring both format and behavior makes the raw and explained conditions tie at three complete repairs.])
#rule
#grid(columns:(1fr,1fr),gutter:6mm,
 [#section[Prospective protocol]
 Before the nine new calls, we froze the cases, warning messages, explanations, patch parser and scoring procedure at commit #raw("c9bc791"). Each case received the same localized parent block and failing-test summary in all arms. One arm added a recorded Sonar finding; the third also added two sentences about the language rule. The model saw neither the maintainer patch nor the neighboring results.

 Each condition received one fresh Qwen2.5-Coder-1.5B-Instruct Q4_K_M request with greedy decoding, seed 17 and a 384-token output cap. The nine calls consumed 3,005 tokens. Parent and fixed modules ran under Python 3.8.20. The same Sonar profile scanned each full file.],
 [#section[Recovery and scope]
 Bare code or a single enclosing Python fence passes the format check. A single Python fence surrounded by prose can supply a candidate while failing format. Ambiguous or uncompilable submissions have no behavioral observation. The seven-case table applies this distinction retrospectively to the first two cohorts. Their official scores are preserved.

 These are public historical defects selected for a warning at the fault. Three cases share S8493. The other four rules each have one observation. Localization, one model, one attempt per condition and possible training exposure limit generalization. The appropriate comparison is the change in outcomes for the same bug. The archive records prompts, replies, diffs, test identities, scans and source hashes in #raw("results/upstream-agent/review-03").])

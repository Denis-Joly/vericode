#import "style.typ": *
#show: stylesheet
#kicker[Original research · Paired replication]
#title[Do raw Sonar warnings improve Python repairs?]
#text(size:14pt)[The raw warning produced a clean repair on both projects in the first pair and neither project in the second. Across four projects, raw and explained warnings each produced two patches that passed every surrounding test.]
#v(2mm)
#chart("01-paired-outcomes")
#cap(1,[The raw-warning lead did not repeat in two new projects.],[*a,* Native tests passed out of tests in the predefined group. Green cells passed the complete group. “Invalid” records a response rejected before a patch could be tested. The horizontal line separates the two cohorts. *b,* Each project contributes one paired observation per condition, irrespective of its number of tests.])
#rule
#grid(columns:(1fr,1fr),gutter:6mm,
  [#section[The replication question]
  On NetworkX, the raw warning guided the model to the maintainer’s exact edit. Adding an explanation yielded an edit that passed the empty-graph test but broke all 15 neighboring tests. CPython passed in all three conditions. We kept the same model and repair budget and tested two additional libraries. #link(nx)[NetworkX fix] · #link(cp)[CPython fix]

  #section[Primary outcome]
  A project counts as repaired if every test in its selected group passes. Each group includes the reported regression. The model saw a factual summary of that regression. The rest of the group was withheld.],
  [#section[What changed]
  On more-itertools, both warnings improved the patch from zero to three passing tests out of four. On PyPDF2, only the explained reply produced an accepted patch that passed all three tests. The raw reply contained the same code inside a different response format.

  #section[Reading the totals]
  Across all four projects, tests alone passed one complete group, raw warnings passed two, and explained warnings passed two. The two diagnostic conditions succeeded on different project pairs. These counts describe twelve local model responses on four deliberately selected historical bugs.])
#pagebreak()
#kicker[Patch-level evidence]
#title[Two paths from a warning to a test result]
#text(size:13pt)[A correct instruction can fix the reported symptom and miss another requirement. A correct code block can also fail before execution.]
#chart("02-repair-mechanisms")
#cap(2,[Why the two new cases received different scores.],[*a,* Results for every test in the upstream intersperse class. Both warning conditions produced the same Python patch. *b,* The PyPDF2 raw and explained responses contained the same fenced code. Only the raw reply included introductory prose. The bottom annotation shows an additional replay performed after official scoring.])
#rule
#grid(columns:(1fr,1fr),gutter:6mm,
 [#section[Separators and iterator timing]
  In more-itertools, consuming the iterator for two items should yield the first item, a separator and the second item. The buggy generator then explicitly raised #raw("StopIteration"), which Python 3.8 converted to #raw("RuntimeError"). Tests alone left the function unchanged. Both diagnostic arms replaced the final raise with #raw("return").

  The fourth test calls the function with an integer and expects #raw("TypeError") immediately. The generated function still contains #raw("yield"), so its body starts only when iteration begins. The maintainer’s rewrite calls #raw("iter(iterable)") at construction and returns an iterator built with #raw("islice"). It passes all four tests. #link(mi)[Maintainer patch and tests]],
 [#section[Code versus response format]
  PyPDF2’s original iterator raised on an empty destination. Tests alone kept that raise. The explained patch changed the empty branch to #raw("return []") and used a bare return after the last child. The maintainer used bare returns on modern Python and retained explicit raises behind a legacy version guard. Both passed the three destination tests. Those tests do not inspect the generator’s final return value. #link(py)[Maintainer patch and tests]

  #section[A controlled sensitivity check]
  The frozen parser accepts bare code or a single enclosing fence. The raw response began “Here is the corrected block:”. Extracting its sole fence produced a candidate byte-identical to the explained one. A fresh run passed 3/3. With that extraction, both warnings would pass one of the two new groups. The official raw result remains 0/2.])
#pagebreak()
#kicker[Methods and interpretation]
#title[Cost, controls and scope]
#chart("03-token-cost")
#cap(3,[Token use and verified repairs by cohort.],[Both panels use the same axes. Each point combines the prompt and completion tokens of two requests in one condition. The vertical coordinate counts projects passing their entire selected group. All calls used local inference.])
#rule
#grid(columns:(1fr,1fr),gutter:6mm,
 [#section[Experimental design]
  One independent, one-turn request per project and condition used Qwen2.5-Coder-1.5B-Instruct Q4_K_M. Greedy decoding, seed 17, a 2,048-token context and a 384-token output cap matched the original protocol. Within each case, edit window, failing-test summary and system instruction were identical.

  The two diagnostic arms also received the recorded parent finding at the failing line. The third arm added the same two-sentence explanation of generator completion used for NetworkX. Each cohort used a seeded shuffle. The second protocol and test scopes were committed before generation at #raw("045fd21").

  #section[Positive and negative controls]
  On the new selected groups, the parents passed 0/4 and 2/3. Their respective maintainer controls passed 4/4 and 3/3. Each project’s test file came from the fix revision and was held identical across conditions. Each native process verified the imported module path.],
 [#section[What the evidence covers]
  Both new cases trigger S8493. The PyPDF2 input used the warning at the empty-tree failure. A second location had the same warning. The maintainer’s legacy fallback still triggers the scanner despite passing the native tests on Python 3.8.20. The original CPython case exercised a different rule, S3984.

  Historical, public fixes may be represented in model training. Localization, deterministic single attempts, one model and groups of 3 to 65 tests limit generalization. The new projects add evidence on a specific generator rule. A ranking across diagnostic types or models would require additional independent cases.

  #section[Reproduction]
  The archive contains the six exact new responses, pinned revisions and source hashes, full scans, candidate diffs and native test traces. Offline replay reconstructs candidates directly from the archived output. The post hoc extraction has its own replay script. See #raw("experiments/upstream/extension/README.md",block:false) in the study repository.])

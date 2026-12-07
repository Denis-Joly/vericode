#import "style.typ": *
#show: body => stylesheet(body,kind:"Research brief")
#kicker[Evidence brief · Four projects / twelve repairs]
#title[The raw-warning lead did not replicate]
#text(size:14pt)[On the two new Python projects, tests alone and raw warnings each produced zero patches that passed their whole test group. Adding a short explanation produced one. Across both cohorts, raw and explained warnings tied at two of four projects.]
#v(2mm)
#chart("01-paired-outcomes")
#cap(1,[Paired outcomes under the frozen response parser.],[Each row is one project. The fractions count passing upstream tests, including the named regression. “Invalid” denotes a raw reply the parser could not apply. Each project has equal weight in the chart on the right.])
#rule
#grid(columns:(1fr,1fr),gutter:6mm,
 [#section[The one-test difference]
  Both warning conditions on more-itertools fixed ordinary iteration. Neither made invalid input raise immediately on construction, as required by the fourth upstream test. The maintainer rewrite satisfied both behaviors. #link(mi)[Upstream fix]

  #section[Why raw scored zero on PyPDF2]
  The raw reply prefaced a valid Python fence with prose. The explained reply supplied the same code without the preface. An additional extraction and rerun produced 3/3 from the raw reply. Under this alternative both diagnostic conditions would tie on the new pair. #link(py)[Upstream fix]],
 [#section[How much this tells us]
  The model made one localized attempt per project and condition. Both new cases involve generator termination. The different outcomes illuminate two practical failure modes, incomplete behavior and rejected output, while leaving the broader ranking open.

  #section[Study record]
  Six new generations used 1,339 tokens in total and incurred zero API fees. Parent and maintainer controls ran against the same test files as the agent patches. The accompanying research report contains the full methods, test-level results and token figures.])

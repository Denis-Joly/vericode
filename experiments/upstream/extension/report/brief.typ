#import "style.typ": *
#show: body => stylesheet(body,kind:"Research brief")
#kicker[Evidence brief · Seven projects / twenty-one repairs]
#title[The raw warning helped on two generator bugs]
#text(size:14pt)[On three new Sonar rules, tests alone, raw warnings and explained warnings each repaired 1/3 bugs. All nine replies were formatted correctly. Across seven projects, raw warnings passed four complete groups after code extraction, explained warnings passed three, and tests alone passed two.]
#chart("04-rule-outcomes")
#cap(1,[What ran and what passed.],[Each fraction counts passing checks in the project’s selected group. The asterisk denotes a response with a valid code block preceded by prose. Its code passed all three PyPDF2 tests when extracted. Each project contributes one paired comparison.])
#rule
#grid(columns:(1fr,1fr),gutter:6mm,
 [#section[What the new rules added]
 In TheAlgorithms/Python (S935), the agent corrected a return annotation but still returned a list when printing required a string. In boltons (S5807), both diagnostic arms removed a reported stale export. Another stale name kept the wildcard import broken. In SymPy (S5632), the failing test alone sufficed to select the proper exception. Sonar added no further passing checks on these three bugs.

 #section[When the raw warning helped]
 Raw produced two full-group gains over tests alone, on NetworkX and PyPDF2. Both use S8493, whose message names the replacement statement. On more-itertools it also improved ordinary iteration, taking the group from 0/4 to 3/4.],
 [#section[How formatting affects the answer]
 Across all seven projects, the format check passed for 7/7 baseline, 6/7 raw and 7/7 explained replies. All 21 yielded runnable code. Requiring strict formatting *and* a full-group pass changes the raw count from 4/7 to 3/7, tying the explained condition.

 #section[Limits]
 This is one localized attempt per condition on seven warning-selected historical bugs. Each of the three new rules has one case. The results show where a diagnostic changed these patches and where a clean format or a reduced warning count concealed a behavioral failure.])

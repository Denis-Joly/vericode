# Does fresh static analysis improve test-guided repair?

**Frozen ten-case comparison · December 7, 2026**

Test-guided repair verified seven of ten cases. Adding SonarQube findings verified six. Six cases passed under both strategies, one passed only under test guidance, and three failed under both. On the one case where the strategies differed, the model kept a duplicated threshold after seeing the same warning about equivalent branch returns on all three turns. The static-guided run also took more time and used more tokens on every case. [Case outcomes](../results/figures/p0-01/02-case-outcomes.png) · [Run-level measurements](../results/processed/p0-01/run_metrics.csv)

## Experimental design

VeriCode gave each strategy the same defective source and task. Strategy A submitted one patch. B used visible-test results from each submitted patch to revise or finish within three model calls. C used the same loop with one addition. It received the rule, line and message from a fresh Sonar scan of the original and each accepted candidate, or an empty list when the scan returned no findings. The harness matched every analysis to the submitted source. A and B received final scans after independent scoring. The model was local Qwen2.5-Coder-1.5B-Instruct Q4_K_M with greedy decoding, a 2,048-token context and a 384-token output limit per call. [Frozen protocol](RESEARCH_PROTOCOL.md) · [Campaign manifest](../results/phase4/p0-01/manifest.json)

The schedule contained one run per strategy per case, with arm order shuffled within each case. The ten cases comprised two public QuixBugs algorithms and eight original tasks across four additional categories. Before generation, all ten originals failed their intended acceptance criteria and all ten references passed. Two excluded pilot cases qualified the harness. The model saw only public task data and its permitted feedback. The host scored the final candidate against visible and held-out behavior and any applicable privacy or maintainability check. Candidate execution used a resource-limited WASI worker. [Qualification](../results/phase3/p0-qualification.json) · [Preassigned diagnostic coverage](../benchmark/manifests/p0-relevance.json)

## Correctness and diagnostic coverage

| Outcome on the ten scheduled cases | A · One-shot | B · Tests | C · Tests + Sonar |
|---|---:|---:|---:|
| Verified / scheduled | 7/10 | 7/10 | 6/10 |
| Failed acceptance | 3 | 3 | 4 |
| Passed all visible tests but failed independent acceptance | 1 | 1 | 2 |
| Previously passing checks lost | 0/154 | 0/154 | 0/154 |
| Initial → final open findings | 3 → 0 | 3 → 0 | 3 → 1 |

All 30 runs finished and produced valid scored candidates, so the completed-run estimate equals the scheduled-run estimate. There were no infrastructure failures, invalid proposals, timeouts or missing scores. B and C produced byte-identical final source on seven cases. Their outcomes on every individual check agreed on nine. The primary paired difference, C minus B, was **−10 percentage points**. The prespecified descriptive 95% percentile interval was −30 to 0 points from 10,000 bootstrap resamples of whole cases (seed 1207). With just one discordant case, that interval depends strongly on how often the case is resampled. [Verified repair figure](../results/figures/p0-01/01-verified-repairs.png) · [Paired counts and intervals](../results/processed/p0-01/summary.json)

| Case subset | B verified | C verified |
|---|---:|---:|
| Relevant initial finding | 3/3 | 2/3 |
| Direct initial finding only | 2/2 | 2/2 |
| No initial finding | 4/7 | 4/7 |
| Public QuixBugs | 2/2 | 2/2 |
| Original tasks | 5/8 | 4/8 |

Within categories, both arms verified both public algorithms and both exception-handling cases. Each verified one of two original logic tasks and one of two privacy tasks. Maintainability accounted for the entire difference, with B at 1/2 and C at 0/2. The direct-finding subset is nested within the relevant-finding group. [All ten case outcomes](../results/figures/p0-01/02-case-outcomes.png)

## What happened on individual cases?

The protocol selected the first case in stable ID order within each observed paired outcome. The README shows the two single-cutoff patches side by side with the exact warning. [Patch comparison](../README.md#why-one-case-changed-the-result)

- **B only · single-cutoff.** B reduced the function to a single threshold comparison. C submitted the original two branches three times. On each turn S3516 flagged their equivalent returns, an indirect clue to the duplicated threshold. Both passed all 16 functional checks. Only B passed the independent check that requires one threshold literal and verifies that changing it updates both channels. [B trace](../results/phase4/p0-01/single-cutoff-B-17.json) · [C trace](../results/phase4/p0-01/single-cutoff-C-17.json)
- **Both passed · audit-label.** Both removed a print statement that emitted private details. Both passed the hidden behavior and independent privacy check. The baseline scan had no finding. [B trace](../results/phase4/p0-01/audit-label-B-17.json) · [C trace](../results/phase4/p0-01/audit-label-C-17.json)
- **Both failed · flat-classifier.** Both produced the same implementation, which passed all 14 functional checks. It retained a nested conditional and failed the predeclared maintainability check. Neither strategy repaired public-badge or rolling-peak either. The campaign yielded zero C-only repairs. [B trace](../results/phase4/p0-01/flat-classifier-B-17.json) · [C trace](../results/phase4/p0-01/flat-classifier-C-17.json)

## Computational cost

| Totals over ten cases unless indicated | A | B | C |
|---|---:|---:|---:|
| Model calls / patch proposals | 10 / 10 | 23 / 16 | 29 / 27 |
| Input / output tokens | 1,460 / 385 | 3,707 / 569 | 5,205 / 1,152 |
| Tokens per verified repair | 264 | 611 | 1,060 |
| Model inference, seconds | 8.5 | 17.2 | 26.7 |
| Scans / scanner seconds | 10 / 86.0 | 10 / 87.4 | 37 / 325.6 |
| Repair-loop seconds | 17.4 | 31.0 | 374.6 |
| Repair-loop seconds per verified repair | 2.5 | 4.4 | 62.4 |
| Total active seconds including final evaluation and scans | 123.5 | 138.1 | 393.1 |
| Final patch lines added / removed | 11 / 66 | 13 / 68 | 16 / 66 |

C used 48.7% more tokens than B. Its 37 in-loop scans consumed 325.6 seconds, about 87% of its repair time. The repair loop took 12.1 times as long. Including final scoring and post-hoc scans for the comparison arms, C took 2.85 times as long as B. Local API charges totaled $0 for every arm. Hardware, electricity, installation and service startup are outside these figures. [Cost figure](../results/figures/p0-01/03-cost-performance.png) · [Timing and token ledger](../results/processed/p0-01/run_metrics.csv)

## Interpretation and reproducibility

For this model, cohort and scanning policy, adding fresh diagnostics yielded no additional verified repair. The model repaired both cases with direct warnings using visible-test feedback alone. The only difference in verified outcomes occurred on the case with an indirect warning. The runtime overhead was more consistent than the correctness difference. Ten selected small functions, one greedy repetition and three relevant initial findings leave the effect on other models, repositories and diagnostic profiles open. Public cases may have appeared in training, and some original tasks were designed with knowledge of static-analysis patterns.

All 30 final candidates were re-executed offline and reproduced their archived suite scores. The analysis checks the frozen schedule, source hashes, per-turn diagnostics, token usage and scan identities. The resulting tables and figures can be regenerated locally. [Reproduction commands](../README.md#reproduce-the-phase-4-comparison) · [Raw records](../results/phase4/p0-01)

## Exploratory follow-up

A separate review experiment froze three fresh drafts and crossed two instructions (plain revision or explicit self-check) with two feedback conditions (visible tests alone or tests plus Sonar). Each condition had one review turn. With the self-check, adding findings changed one failed parcel-rate review into a verified repair. Plain revision verified all three cases with or without findings. On the parcel case, the self-check without findings kept a return in a finally block that overrode the correct missing-zone value. The other three conditions all produced the same passing patch. The follow-up supplies one example of a warning changing the result under matched review. An explicit self-check added zero verified repairs when findings were already available. [Frozen design and all twelve results](../experiments/self-check/RESULTS.md)

## Upstream follow-up

In the separate seven-project study each condition made one attempt from a source excerpt and a failing-test summary. Historical maintainer patches served as controls, and response format and native tests were scored separately. After code extraction, the complete test group passed in 2/7 cases with the failing-test summary alone and 4/7 with an added raw warning. Both gains arose on S8493. All three conditions passed 1/3 complete groups in the new rule-diversity cohort. [Full report, figures and limitations](../experiments/upstream/rules/README.md)

# VeriCode application materials

## Repository description

A reproducible Python benchmark measuring how fresh SonarQube findings affect an LLM repair agent’s correctness, token use, and runtime.

## Project summary

I built VeriCode to test whether a software repair agent benefits from fresh static analysis. I compared three strategies on ten Python defects using a local language model, matched budgets for the iterative strategies, and independent checks for behavior, privacy, and maintainability. Test guidance verified seven repairs. Adding SonarQube findings verified six. The strategies differed on one duplicated threshold, where the agent repeatedly returned unchanged code despite receiving a warning. Static guidance consumed 49% more model tokens and increased total active time from 138 to 393 seconds. I archived every prompt and patch and independently replayed all thirty final candidates.

## CV bullets

- Built a Python repair benchmark integrating local LLM inference, SonarScanner, the SonarQube Web API, and isolated WASI execution. Recorded 57 source-verified analyses across 30 scheduled runs. [Run manifest](../results/phase4/p0-01/manifest.json)
- Designed a paired evaluation across five defect categories, combining hidden functional tests with independent privacy and maintainability checks. Replayed all 30 final candidates and reproduced every score. [Protocol](RESEARCH_PROTOCOL.md) · [Evaluation code](../src/vericode/acceptance.py)
- Quantified a repair workflow’s accuracy and cost. Adding live diagnostics yielded six verified repairs versus seven for tests alone, used 49% more tokens, and increased end-to-end active time by a factor of 2.85. [Measured results](TECHNICAL_REPORT.md)

## Interview questions

### Did Sonar help? · 90-second answer

“On NetworkX, yes. The test said an empty traversal crashed. With tests alone the model kept the failing statement. The raw Sonar warning said to replace `raise StopIteration` with `return`. The agent made that edit, matched the maintainer’s module exactly, and passed all 16 traversal tests. When we added a short explanation, the agent also fixed the crash, but deleted setup that the other 15 tests needed. If we’d checked only the reported symptom, both patches would have looked equally good.

“Across seven warning-selected bugs, tests alone passed two complete test groups. The raw warning passed four after code extraction, and three when we also required correct formatting. Both gains after extraction came from the same rule. In a separate iterative pilot, adding live scans took verified repairs from seven of ten to six of ten. I’d trial the generator rule on unseen repositories, track regressions and time per verified repair, and use those results to decide when a scan earns its place in the loop.” [NetworkX comparison](../experiments/upstream/agent/RESULTS.md#networkx) · [Seven-project scores](../experiments/upstream/rules/README.md) · [Iterative pilot](TECHNICAL_REPORT.md)

### How would you scale this to thousands of repositories?

“I’d start by timing the scanner. In our ten-case pilot the Sonar arm spent 326 of its 375 repair-loop seconds on 37 scans. Before adding workers, I’d measure how often we rescan identical inputs.” [Timing data](../results/processed/p0-01/run_metrics.csv)

1. Pin each repository, parent revision, test environment and analyzer configuration. Keep forks, backports and near-duplicate fixes in one split. Give the agent the buggy source and allowed feedback. Keep the accepted patch and held-out checks in a separate evaluator. Public bugs can still have been seen in model training.
2. Make a queue item one case, condition and attempt. Persist its input digest and output before acknowledging it so a retry can reuse a completed result. Isolate test workers and use a dedicated scanner project per concurrent writer.
3. Key reusable scans on the analyzed tree, scanner and analyzer versions, active rule settings, and relevant build context. Verify analysis identity before reuse. Replay sampled cache hits with fresh scans to detect mismatches.
4. On a held-out sample compare cached and uncached verdicts, complete-test-group pass rates, end-to-end latency and compute per verified repair. Expand only after checking wrong or stale results as well as throughput.

### What did you own? · Five-minute code walkthrough

| Time | Show and explain |
|---|---|
| 0–1 min | Start with the decision to tie each finding to the exact candidate source. A successful scanner process submits work to the server. A later query could otherwise return an older result. |
| 1–2 min | Open `scan()`. It hashes the candidate, submits that digest as the Sonar project version and reads the compute task ID from the scanner’s report. [Scanner implementation](../src/vericode/sonar.py) |
| 2–3 min | Trace the wait for that task, then the two calls to `check_latest()` around the issue query. Both check the analysis ID and source digest. A mismatch aborts the read. Point out the pilot’s single-writer assumption. |
| 3–4 min | Open the duplicated-threshold transcript. Show the same source and warning recurring across attempts. All 16 functional checks passed, yet changing a single threshold could not update both branches. [Transcript](../results/phase4/p0-01/single-cutoff-C-17.json) · [Acceptance check](../src/vericode/acceptance.py) |
| 4–5 min | Explain which design choice you personally made, what you delegated to coding tools, and how you independently checked the result. Finish with the measured scan time and the cache experiment above. |

### After applying · One framework exercise

Port the existing test-guided review loop for `single-cutoff` to a modern agent framework. Replay its archived model replies offline and compare the selected patch and final verdict with the original. Interrupt once after a tool result and resume. Be ready to show which state the framework persisted, which work it retried, and how you traced a decision across the two runs. [Archived case](../results/phase4/p0-01/single-cutoff-B-17.json)

### Further questions on the iterative pilot

**1. What made this a controlled comparison?** B and C used the same model build, task, visible tests, output limit, worker and three-call budget. C received live diagnostic messages with each evaluated source. The case order and criterion for selecting a final patch were fixed before generation. Each case contributed one paired observation. [Frozen configuration](../configs/p0.json)

**2. How did you know a warning referred to the current patch?** I assigned a project to each C run, submitted the source hash as the project version, and waited for the scanner task. The harness checked the analysis ID and source version before and after it fetched unresolved issues. This let me connect each model prompt to the findings for its specific source revision. [Scanner adapter](../src/vericode/sonar.py)

**3. Why did a patch that passed the tests still fail?** On single-cutoff both strategies passed all 16 functional checks. The task also required one editable threshold. B consolidated the two branches. C kept both copies through three warnings. The evaluator counted the threshold literals, then changed a sole threshold and exercised both channels. [Acceptance code](../src/vericode/acceptance.py) · [C transcript](../results/phase4/p0-01/single-cutoff-C-17.json)

**4. Where did the time go?** C spent 326 of its 375 repair-loop seconds in 37 scans. The test-guided arm spent 31 seconds in its loop and still had to be scanned after scoring. Including evaluation and all scans, total active time was 393 versus 138 seconds. In a production experiment I would time reuse of identical source/profile analyses separately and verify freshness before using cached findings. [Timing data](../results/processed/p0-01/run_metrics.csv)

**5. What would you conclude about static analysis?** The primary experiment produced one discordant case and used one small model. Both direct-warning cases were already solved using tests. That limits the evidence for a general accuracy effect. A more targeted question is whether the agent acts on a specific diagnostic when the starting patch and review budget are held fixed. [Paired outcomes](../results/processed/p0-01/summary.json) · [Follow-up protocol](../experiments/self-check/PROTOCOL.md)

## Role alignment

The competency mapping distinguishes what a reviewer can check in the repository from qualifications supported by the candidate’s broader experience. [Sonar Research Engineer competency mapping](SONAR_JOB_ALIGNMENT.md)

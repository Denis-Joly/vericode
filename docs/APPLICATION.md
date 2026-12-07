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

**1. What made this a controlled comparison?** B and C used the same model build, task, visible tests, output limit, worker and three-call budget. C received live diagnostic messages with each evaluated source. The case order and criterion for selecting a final patch were fixed before generation. Each case contributed one paired observation. [Frozen configuration](../configs/p0.json)

**2. How did you know a warning referred to the current patch?** I assigned a project to each C run, submitted the source hash as the project version, and waited for the scanner task. The harness checked the analysis ID and source version before and after it fetched unresolved issues. This let me connect each model prompt to the findings for its specific source revision. [Scanner adapter](../src/vericode/sonar.py)

**3. Why did a patch that passed the tests still fail?** On single-cutoff both strategies passed all 16 functional checks. The task also required one editable threshold. B consolidated the two branches. C kept both copies through three warnings. The evaluator counted the threshold literals, then changed a sole threshold and exercised both channels. [Acceptance code](../src/vericode/acceptance.py) · [C transcript](../results/phase4/p0-01/single-cutoff-C-17.json)

**4. Where did the time go?** C spent 326 of its 375 repair-loop seconds in 37 scans. The test-guided arm spent 31 seconds in its loop and still had to be scanned after scoring. Including evaluation and all scans, total active time was 393 versus 138 seconds. In a production experiment I would time reuse of identical source/profile analyses separately and verify freshness before using cached findings. [Timing data](../results/processed/p0-01/run_metrics.csv)

**5. What would you conclude about static analysis?** The primary experiment produced one discordant case and used one small model. Both direct-warning cases were already solved using tests. That limits the evidence for a general accuracy effect. A more targeted question is whether the agent acts on a specific diagnostic when the starting patch and review budget are held fixed. [Paired outcomes](../results/processed/p0-01/summary.json) · [Follow-up protocol](../experiments/self-check/PROTOCOL.md)

## Role alignment

The competency mapping distinguishes what a reviewer can check in the repository from qualifications supported by the candidate’s broader experience. [Sonar Research Engineer competency mapping](SONAR_JOB_ALIGNMENT.md)

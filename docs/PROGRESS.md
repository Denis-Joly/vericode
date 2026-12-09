# Phase status

## December 7, 2026 · Phase 1

| Step | Delivered | Evidence |
|---|---|---|
| 1. Audit | Retrieved live role, compared related repair experiments and assessed free, deprecated and entitlement-dependent interfaces. | [Job alignment](SONAR_JOB_ALIGNMENT.md), [decision log](DECISION_LOG.md) |
| 2. Foundation | Used existing empty Git repository and initialized Python 3.12 environment and a standard-library package. Pinned downloadable dependencies separately. | [Packaging](../pyproject.toml), [local setup](../scripts/download-pilot.sh) |
| 3. Protocol | Defined case-level estimand, strategy controls, strata, selection rules, independent acceptance and cost accounting. | [Protocol](RESEARCH_PROTOCOL.md), [plan](PROJECT_PLAN.md), [risks](RISK_REGISTER.md) |
| 4. Diagnostics | Obtained three fresh Community Build analyses on original, generated and reference sources. Qualified active Python profile and checked live API schema. | [Adapter](../src/vericode/sonar.py), [original record](../results/pilot/attempt-01.json) |
| 5. End to end | Ran the actual local provider, qualified an independent hidden oracle and retained a failed repair. | [Fixture](../benchmark/cases/interval-contact), [pilot](../src/vericode/pilot.py), [report](TECHNICAL_REPORT.md) |

**Gate:** GO for engine development. General-purpose Python execution, a frozen benchmark and a full comparative A/B/C pilot are gates for the subsequent campaign. The expression worker is intentionally limited to this case.

**Cost and time.** The selected local path costs $0 in API fees, including a campaign on this same endpoint. Using the first pilot's approximately 9 seconds per warm scan and 1.8 seconds per short completion, ten cases with up to 60 scans and 70 completions imply roughly 11 minutes of serial scan and inference time. For 30 cases and two repetitions, 360 scans and 420 completions imply roughly 67 minutes. These are planning calculations based on a tiny file, including final A/B scans and up to four C scans; larger patches, token lengths, isolated execution, startup and queues may dominate. Reserve 30–60 minutes machine time for P0 and 2–4 hours for P1, then replace these allowances with comparative-pilot measurements. Budget 9–13 human hours for Phases 2–5. Allow 15–30 minutes now to review the gate and scope. Paid inference requires a fresh estimate and explicit authorization.

**Validation history.** The first credential-bootstrap invocation stopped before any scan or inference because of a duplicate Python keyword. Corrected the helper and validated it on the dedicated localhost instance. Eight offline tests pass, including a patch that passes every visible example and fails independent evaluation, rejection of stale analysis history, recomputation of both archived model outcomes, model payload isolation, symlink rejection, bounded input and the zero-spend guard. A replay on a new project reproduced the same patch, findings and scores in 27.66 seconds ([replay](../results/pilot/replay-01.json)). The offline CI workflow is configured; tests were executed locally.

## December 7, 2026 · Phase 2

**Decision: GO for Phase 3 integration and comparative pilot.** Steps 6–10 are complete. The current engineering cohort consists of one previously inspected case. The benchmark freeze and confirmatory campaign remain ahead.

| Step | Delivered and exercised |
|---|---|
| 6. Provider | A typed provider interface, shared llama.cpp integration, pinned model verification, preflight tokenization and a zero-fee guard. [Provider](../src/vericode/provider.py) |
| 7. One-shot | One full-module proposal, then independent scoring. The real model submitted one incorrect patch. [A record](../results/phase2/smoke-01/interval-contact-A-17.json) |
| 8. Test-guided | Up to three turns with bounded visible feedback. Qwen received one failing example and explicitly finished. A scripted integration test exercised revision to a verified repair. [Engine](../src/vericode/engine.py) · [B record](../results/phase2/smoke-01/interval-contact-B-17.json) |
| 9. Isolation | CPython in a WASI guest with read-only library, private stdin, bounded output, memory, fuel and elapsed time. Tests checked host canaries, evaluation files, environment isolation, socket denial, write denial and limits. [Worker](../src/vericode/wasi_worker.py) · [Host evaluator](../src/vericode/execution.py) |
| 10. Accounting and recovery | Atomic per-turn JSON, campaign lock, content hashes, known/unknown usage, terminal statuses and offline resume of completed records. [Campaign](../src/vericode/campaign.py) · [Tests](../tests/test_engine.py) · [Manifest](../results/phase2/smoke-01/manifest.json) |

**Observed.** A used 133 input and 36 output tokens in 7.61 seconds. B used 343 input and 38 output tokens in 8.08 seconds. Both passed 2/3 visible and 658/784 hidden inputs. Total API fees were $0. These runs used full-module prompts and an isolated Python worker; the earlier expression pilot used a different prompt and edit space. Compare B and C only after matching both. The test suite ran concurrently with this engineering check, so these timings are unsuitable for performance comparisons.

**Validation.** Seventeen tests passed locally with the actual WASI worker. Offline restart reproduced both terminal statuses and preserved every archived JSON file byte-for-byte. A fresh worker independently reproduced each candidate's hidden score. CI runs the worker setup before the suite. The local model service was stopped afterward.

**Remaining work and human time.** No credentials or spending approval are required for local Phase 3. Budget 3–4 hours of human review for the case roster, relevance labels, independent criteria and freeze decision. The immediate engineering task is to expose fresh Sonar findings to C using the same B loop, then test comparability on cases held outside the final cohort.

## December 7, 2026 · Phase 3

**Decision: GO for the 30-run P0 campaign. Hold expansion to 180 runs.** The model failed both engineering cases across all arms. The decision rests on working isolation, fair comparisons and qualified independent oracles. The confirmatory model, stopping rule and ten-case roster are fixed. Phase 4 outcomes are still pending.

| Step | Evidence |
|---|---|
| 11. Connect Sonar | Each C run submits original and accepted source snapshots to its own Community Build project; stale analysis IDs or source versions fail the run. [Adapter](../src/vericode/sonar.py) |
| 12. Normalize findings | Findings are sorted by location and rule and expose three fields. Active Python rules and settings, scanner and analyzer versions are pinned. [Pilot environment](../results/phase3/comparative-01/manifest.json) |
| 13. Implement C | C shares B's prompt builder, provider, worker, budgets and finish action. Only the static findings field differs for identical repair states. [Engine](../src/vericode/engine.py) · [Intervention tests](../tests/test_phase3.py) |
| 14. Qualify cohort | Roster committed at `8668a48` before scans. Ten defective/reference pairs and four alternative solutions evaluated; both disjoint pilot fixtures also qualified. No cases removed. [Qualification](../results/phase3/p0-qualification.json) · [Coverage](../benchmark/manifests/p0-relevance.json) |
| 15. Pilot and freeze | Six completed runs and eight distinct analyses. B/C both chose DONE on visible failure on both controls. Preserved all records and froze settings, labels, protocol, code and case data. [Traces](../results/phase3/comparative-01) · [Freeze record](../benchmark/manifests/p0-freeze.json) |

**Observed.** The six runs used 1,657 model tokens and $0 in API fees. Total recorded active time was 128.5 seconds. The eight analyses averaged 10.6 seconds. Baseline scans and qualification shared the machine during part of the pilot. At the same observed run mix the 30-run task would take roughly 11 minutes, excluding service startup. Reserve 15–40 minutes of machine time for additional iterations, policies and scan variability, and 2–3 human hours for paired analysis and example review. No external accounts or paid requests are needed for this configuration.

**Gate limitations.** Two direct diagnostic matches and one indirect match give sparse coverage strata. Hidden checks and model output establish behavior only on the declared inputs and policy criteria. Prompt or model changes require a separate configuration and fresh qualification before drawing a new comparison.

**Tests.** All 22 framework tests passed locally, including live-record source identity, per-turn B/C information boundaries, scanner failure retention and freeze-drift rejection. Both local services were stopped after the pilot.

## Phase 4 · December 7, 2026

| Step | Evidence |
|---|---|
| 16. Launch frozen campaign | All 30 scheduled runs completed in the frozen order. No replacements or exclusions. [Manifest and traces](../results/phase4/p0-01) |
| 17. Evaluate final candidates | Independent offline WASI replay reproduced every suite score across all 30 candidates. No missing results or infrastructure failures. [Audit and replay script](../scripts/analyze-p0.py) |
| 18. Compute paired metrics | B verified 7/10 and C verified 6/10. Six both passed, one passed only under B and three failed under both. The paired descriptive 95% interval for C minus B was −30 to 0 percentage points. [Summary](../results/processed/p0-01/summary.json) |
| 19. Review examples and strata | The duplicated threshold explained the entire difference. Both verified the two cases with a direct finding and four of seven with no finding. [Results and traces](TECHNICAL_REPORT.md) |
| 20. Render three figures and tables | Exported the success intervals, case outcomes and resource comparison alongside the full run-level table. [Figures](../results/figures/p0-01) · [Measurements](../results/processed/p0-01/run_metrics.csv) · [Plot script](../scripts/plot-p0.py) |

**Validation.** All 24 framework and archive tests passed locally. Replaying final patches reproduced the primary summary and CSV byte for byte. The campaign recorded 57 distinct analyses, 62 model calls, 12,478 tokens and 654.7 seconds of active time. API fees were $0.

**Decision.** GO for Phase 5 release preparation with the frozen ten-case results. Phase 4 has no outstanding technical blocker. The planned human allocation for reviewing the release and application materials is 2–3 hours. The larger 180-run configuration remains outside this campaign.

## Phase 5 · December 7, 2026

| Step | Deliverable and verification |
|---|---|
| 21. Validate reproduction | Used a separate clean Git clone, new Python 3.12 environment, checksum-verified cached WASI archive, and fresh installation of the pinned Wasmtime and Matplotlib packages. All 24 tests passed. Offline replay reproduced every P0 suite score. The CSV, JSON summary and all three PNGs matched the committed artifacts byte for byte. [Commands](../README.md#reproduce-the-phase-4-comparison) |
| 22. Finish report | Reviewed the Markdown report and all three rendered A4 pages. The README shows both single-cutoff patches with the exact diagnostic. [Pilot report](TECHNICAL_REPORT.md) · [Patch comparison](../README.md#why-one-case-changed-the-result) |
| 23. Prepare local candidate | Set package metadata to 0.1.0rc1. Checked the QuixBugs notice against the upstream copy and inspected tracked history for common credential patterns and personal home paths. Local credentials, runtimes and weights are ignored. The release record identifies the author metadata for applicant review. [Candidate review](RELEASE.md) |
| 24. Prepare application materials | Drafted the repository description, a 100-word summary, three CV bullets, five interview questions with evidence-linked answers and the competency mapping. [Application package](APPLICATION.md) · [Role mapping](SONAR_JOB_ALIGNMENT.md) |
| 25. Assess release | Internal review scored the candidate 86/100. GO for applicant review. Estimate 30–60 minutes for wording, author metadata and publication decisions. [Evidence for each score](RELEASE.md) |

**Follow-up.** Froze three new cases and four review conditions at commit `64b91a2`. All twelve one-turn calls finished with 2,835 tokens and zero API fees. Each final candidate reproduced its archived score in the clean clone. A correct diagnostic changed the parcel-rate outcome under explicit review. Plain review solved all three cases either way. Both local services were stopped. [Follow-up evidence](../experiments/self-check/RESULTS.md)

The clean-clone verification covered installation of the worker and plotting packages, deterministic replay and figure generation on macOS. The live P0 measurements come from Phase 4. Public release and application submission await the applicant’s explicit approval.

## Upstream qualification · December 7, 2026

NetworkX’s empty edge traversal and CPython’s conflicting SMTP options each reproduced a real upstream regression on the parent revision. The same upstream test passed on the maintainer revision using CPython 3.8.20. Full-module Sonar scans identified the changed statements, and the target warnings cleared with the fixes. The WASI inputs preserved the two behavioral failures and the corresponding diagnostics. These are historical, warning-selected qualification cases with separate provenance from P0. [Case cards and replay instructions](../experiments/upstream/README.md)

## Upstream agent comparison · December 7, 2026

Froze three feedback conditions before generation and collected six local model responses. The raw-warning patches passed both upstream test groups. The explained NetworkX patch passed the empty-graph regression and broke all 15 neighboring tests. All three CPython patches matched the maintainer module's syntax tree. Offline replay reproduced every result. [Comparison and native traces](../experiments/upstream/agent/RESULTS.md)

## Upstream replication · December 7, 2026

Six frozen-condition responses added more-itertools and PyPDF2. The raw condition passed neither complete group, while the explained condition passed PyPDF2. One rejected raw response contained code identical to the passing explained patch. A separate extraction replay passed all three tests. The two warning conditions each passed two of four projects cumulatively. [Research report, brief, figures and native evidence](../experiments/upstream/extension/README.md)

## Additional Sonar rules and independent formatting scores

Froze three new cases, then completed nine paired-condition requests on TheAlgorithms/Python, boltons and SymPy. Every reply met the format contract and ran. Each condition passed only the SymPy group. Four distinct candidate modules were rescanned. The cumulative report compares 21 replies across seven projects and five rules, including the earlier PyPDF2 code recovery. [Research report, scans and test traces](../experiments/upstream/rules/README.md)

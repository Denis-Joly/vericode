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

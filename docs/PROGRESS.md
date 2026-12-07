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

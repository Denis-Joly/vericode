# Risk register

| Risk and signal | Response / decision point |
|---|---|
| Stale or crossed analyses; a task ID or source version differs | Distinct project per run, serial snapshots, hash check around issue retrieval. Record an infrastructure failure on mismatch. Before concurrency verify isolation across two simultaneous runs. |
| Little diagnostic coverage on QuixBugs or too many trivial cases | Freeze a balanced, provenance-labeled roster and report coverage. Keep uncovered cases; exclude the purpose-built pilot. |
| Public tasks memorized; visible examples overfit | Independently construct cases and blind evaluation. Report public and original estimates separately and include discordant outcomes. |
| A weak local model emits invalid or uniformly correct patches | Retain all attempts. The model submitted a known visible failure in the Phase 2 smoke case. Test representative easy and hard cases before selecting and freezing the model. Seek approval only if switching to a metered service. |
| General candidate execution reaches private tests or host files | Phase 2 verified a WASI worker with read-only standard library, no network, bounded resources and host-owned expectations. Qualify reference behavior under WASI before admitting each new case. |
| API/edition drift, unavailable plugin or missing active rule | Pin scanner/server/analyzer and profile, inspect the server API schema and rerun positive and negative controls before freeze. Store failed checks. |
| Analysis startup overwhelms a four-day schedule | Track cold and warm times. Reuse the service and cache immutable baseline observations where allowed; execute P0 before P1. |
| Unintended spending or release | Local-only pilot. Require an approved dollar limit for paid requests and specific approval before public release or application submission. |
| Functional tests miss a policy or design defect | Predeclare evaluator-owned checks, validate each against both originals and references and test sensible alternative repairs. |
| Findings or repeated runs inflate apparent evidence | Pair and resample at case level; annotate sample sizes, maintain scheduled denominators and state limited external validity. |

**Phase 3 update.** All six pilot runs failed acceptance and all four iterative runs chose to finish on visible failure. Only three of ten confirmatory cases have a relevant initial finding, including one indirect match. Keep counts and paired discordances prominent. Hold any expansion decision until the ten-case cohort has been evaluated. Original functional and policy oracles passed qualification under WASI.

**Phase 4 evidence.** All 30 runs completed. The ten-case cohort yielded six or seven verified repairs per strategy, resolving the concern that every task might fail. Only one case separated B and C, and both direct-finding cases passed in both arms. The small, selected cohort, single greedy run and three relevant warnings limit inference about other systems. Timing reflects fresh local scans for each C candidate. [Paired evidence](../results/processed/p0-01/summary.json)

**Release review.** The two experimental samples answer different questions. Report P0 and the twelve one-turn reviews separately. The research archive includes generated Python source, so use the documented WASI replay for candidate execution. For publication, the applicant should confirm the intended visibility of Git author metadata and first-person application copy. [Candidate review](RELEASE.md)

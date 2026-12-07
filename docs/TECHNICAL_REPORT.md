# Can fresh static analysis guide a verifiable repair?

**Phase 1 feasibility report · December 7, 2026**

## Question and evidence

A repair tool should distinguish a warning that disappeared from a defect that was fixed. VeriCode will test whether SonarQube diagnostics improve a test-guided repair loop under matched model, iteration and token budgets. Phase 1 tested whether the diagnostic and behavioral evidence could be collected independently for a real model-generated patch.

The pilot used one original Python function that decides whether two closed intervals share an integer. It admits three visible examples. A separate evaluator enumerates every pair of ordered intervals whose endpoints lie from −3 through 3 and checks set intersection. One function, 28 possible intervals and 784 ordered pairs constitute **one experimental case**.

## System exercised

SonarScanner CLI 8.0.1.6346 submitted the defective file to SonarQube Community Build 26.12.0.136340. Each scan ran in a fresh directory. After the compute task succeeded, VeriCode verified its analysis ID and source digest against the project history and fetched unresolved issues. The Python analyzer was 5.33 (build 48743). The local llama.cpp server received the public task, source, examples and initial findings. Qwen2.5-Coder-1.5B-Instruct Q4_K_M produced a bounded expression patch. The service never received the reference, hidden inputs or their outcomes.

## Observations

| Source | Second comparison | Sonar findings | Visible | Hidden |
|---|---|---:|---:|---:|
| Defective | `c <= c` | 1 (S1764, line 2) | 2/3 | 658/784 |
| Model patch | `c <= d` | 0 | 2/3 | 658/784 |
| Reference | `c <= b` | 0 | 3/3 | 784/784 |

For intervals [2, 4] and [6, 9], the model's patch returns true. The comparison `c <= d` holds for every valid second interval. The repair removed the syntactic defect and left the same behavioral error as the original. The reference compares the start of the second interval with the end of the first. All three scans had distinct analysis IDs and source digests. The 126 failing inputs describe this predicate's behavior on a finite domain.

The first complete run took 32.07 seconds with both services already running. Initial analysis took 12.42 seconds, candidate analysis 8.95, reference analysis 8.88 and inference 1.76. The model used 237 prompt and 14 completion tokens. API charges were $0. Downloads, service startup, hardware and electricity are outside that figure. [Original run](../results/pilot/attempt-01.json)

A replay on a fresh Sonar project returned the same model expression, token counts, diagnostic transition and acceptance scores in 27.66 seconds. The running server reported a 2,048-token context; the active Python quality profile contained 235 rules. The model service and scanner cache were warm. The replay checks reproducibility on this machine and contributes no independent benchmark case. [Replay record](../results/pilot/replay-01.json)

## Interpretation and decision

**GO for the Phase 2 engine.** Community Build can supply fresh programmatic Python diagnostics, and an actual local LLM can consume them without a subscription. The comparison requires a hidden evaluator because the observed patch and the reference received the same clean scan. No strategy effect, repair success rate, statistical interval or cost per successful repair can be estimated from this qualification case. The deliberately diagnostic-positive task and small quantized model restrict what the observation supports.

Next, implement matched A/B workflows and a resource-limited worker for general patches. Then run all three strategies on separate pilot cases covering informative and uninformative diagnostics. Freeze a balanced ten-case cohort, manifests, acceptance rules, model and budgets before a confirmatory run. Maintain independent, defect-specific policy/quality checks and report all failures. [Protocol](RESEARCH_PROTOCOL.md) · [Execution plan](PROJECT_PLAN.md)

## Phase 2 engineering follow-up

A shared full-module repair harness exercised both A and B on the same labeled engineering case. A submitted `a <= d and c <= d` after one call. B submitted the same patch, received the counterexample [2, 4] versus [6, 9], then chose to finish. Both scored 2/3 visible and 658/784 hidden. A used 169 total tokens and B used 381. The hidden evaluator ran outside the generated code's WASI guest. A scripted test verified that the B loop can apply a subsequent successful revision. These observations qualify the engine and illustrate the importance of recording stopping actions. The primary B/C comparison awaits Phase 3. [A trace](../results/phase2/smoke-01/interval-contact-A-17.json) · [B trace](../results/phase2/smoke-01/interval-contact-B-17.json)

## Phase 3 comparative pilot and freeze

The qualified P0 cohort covers five categories with two cases each. All ten defective implementations fail a stated criterion; all ten reference implementations pass. The audit-label defect emits private fields to logs, and both maintainability defects preserve the original functional outputs. Their separate policy checks reject them. On original sources, the pinned analyzer supplied two direct findings and one indirect finding. Seven cases had no finding. The two QuixBugs cases came from a single pinned upstream revision and retain the upstream license notice. [Source and oracle hashes](../benchmark/manifests/p0-freeze.json) · [Baseline findings](../results/phase3/p0-coverage.json)

On the two excluded controls, the one-shot, test-guided and static-guided strategies each verified 0/2 repairs. For interval overlap all returned a redundant second condition and passed 658/784 hidden inputs. For box counting all returned floor division and passed 38/90 hidden inputs. B and C each stopped after a concrete visible failure on both cases. The pilot consumed 1,657 tokens across ten calls and incurred $0 in API fees. Concurrent qualification scans shared the machine, limiting timing interpretation. Zero success on two small cases signals a possible floor effect. The ten-case comparison is frozen and its outcomes remain unmeasured. [Pilot traces](../results/phase3/comparative-01) · [Configuration](../configs/p0.json)

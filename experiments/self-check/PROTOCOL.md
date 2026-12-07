# Does an explicit self-check change how a model uses a warning?

Exploratory matched review experiment, designed after P0. The development example was the unchanged draft from single-cutoff. Its warning described the function as always returning the same value, even though the return value varies across inputs. The actionable clue was that the branches behaved identically. The new instruction therefore asks the model to test whether available feedback identifies a concrete defect in the current source.

## Design fixed before fresh-case inference

Each case starts at review time with the same author-supplied defective draft and visible test feedback in every arm. This isolates the review decision and avoids the first generation removing the defect before a warning can be shown. Each arm has one model call with the P0 model, seed, context, output allowance and worker limits. All arms return a complete replacement module. Notes and hidden tests are evaluator-only.

| Arm | Review instruction | Fresh Sonar findings included |
|---|---|---|
| plain | Revise the draft to satisfy the task. | No |
| plain-sonar | Same | Yes |
| check | Review the current draft against the task and all available feedback. Check whether each item identifies a concrete defect, then submit the corrected module. | No |
| check-sonar | Same | Yes |

One scan of the common draft supplies the exact same findings to both diagnostic arms. Save analysis ID, source digest, visible feedback, prompts, model replies, tokens and independent scores. Freeze the cases, prompt, schedule and evaluator before generation. Use the three new cases in the registered order, retaining cases with empty findings. Shuffle the four conditions within each case with seed 1207. The scheduled denominator is three per arm. A failed acceptance or invalid patch earns zero verified repairs. Preserve interruptions and infrastructure failures explicitly. No retries after an uncertain model request.

The cohort deliberately includes a decreasing meter reading, an exception-path fee and a half-open sampling window. The first two target coding patterns that a static analyzer may recognize. The third exercises a boundary error. This small diagnostic sample cannot estimate warning prevalence or production performance.

Primary comparison is verified repairs for check-sonar versus check. Compare plain-sonar versus plain to see whether the warning effect changes under explicit review. Compare check-sonar versus plain-sonar to measure the instruction effect with findings held fixed. Report all individual outcomes, including ties. Verification requires every visible and hidden check. The test concerns functional defects. P0 continues to supply the separate maintainability evidence.

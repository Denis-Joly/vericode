# When did a warning change the reviewed patch?

The explicit self-check yielded three verified repairs with Sonar feedback and two without it. A plain request to revise the same drafts verified all three either way. Only one of the twelve reviews failed. The observed difference arose because the self-check without findings left one defect intact. The plain instruction already repaired it. [Frozen design](PROTOCOL.md) · [Twelve review transcripts](../../results/self-check/review-01)

| Fresh draft | Finding shown to diagnostic arms | Plain | Plain + Sonar | Self-check | Self-check + Sonar |
|---|---|---|---|---|---|
| meter-delta | S1764 · self-comparison | Pass | Pass | Pass | Pass |
| parcel-rate | S1143 · return in finally | Pass | Pass | Fail | Pass |
| sample-window | No finding | Pass | Pass | Pass | Pass |

On parcel-rate the draft returns 0 for a missing zone, overriding the specified −1 from its exception handler. The self-check without diagnostics reproduced that draft, passing one of two visible examples and five of sixteen hidden ones. The diagnostic identified the return in the finally block. The other three conditions moved that return outside the block and produced identical patches. They passed both visible and all sixteen hidden checks. [Self-check alone](../../results/self-check/review-01/parcel-rate-check.json) · [Self-check with findings](../../results/self-check/review-01/parcel-rate-check-sonar.json) · [Plain review](../../results/self-check/review-01/parcel-rate-plain.json)

All four conditions produced byte-identical patches within each of the other two cases. With warnings held fixed, adding the self-check produced zero additional verified repairs. The primary warning comparison under explicit review was one additional repair in three cases. These are selected functional defects, a single model and one generated response per condition. The experiment used common author-supplied drafts and one review turn. The ten-case P0 experiment used a full repair loop and included independent policy checks. Each experiment has its own denominator.

The prompts, cases and evaluator were frozen at local commit `64b91a2` before inference. With the local worker installed, replay the saved candidates. To regenerate responses, start the two pinned services as described in the main README and use a new output directory.

```sh
.venv/bin/python scripts/audit-selfcheck.py --replay
.venv/bin/python scripts/with-sonar.py selfcheck --output .local/reproduction/self-check
```

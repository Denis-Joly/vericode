# Seven-project repair study

**Across the three newly tested rules, all three conditions passed the same one of three complete groups.** All nine replies met the format contract, compiled and ran. Across seven projects and five Sonar rules, the raw condition gained two complete repairs over tests alone after code extraction. Both gains occurred on S8493, in NetworkX and PyPDF2. The same warning improved more-itertools from 0/4 to 3/4. Its remaining failure concerned when invalid input raises. [Illustrated report](../../../output/pdf/upstream-repair-study.pdf) · [One-page brief](../../../output/pdf/upstream-repair-brief.pdf)

| New project and rule | Buggy parent | Tests alone | With raw finding | With explained finding | Maintainer |
|---|---:|---:|---:|---:|---:|
| TheAlgorithms/Python · S935 · string return type | 3/4 | 3/4 | 3/4 | 3/4 | 4/4 |
| boltons · S5807 · undefined public exports | 14/16 | 14/16 | 14/16 | 14/16 | 16/16 |
| SymPy · S5632 · invalid exception | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 |

The tree target executes the original range-update demonstration and checks its complete output. The three remaining group items are unmodified doctest groups. The boltons target runs the published complement helper doctests using the wildcard-import API. Its group also includes the published range helper examples under the same import and the 14 unchanged native strutils tests. The output assertion and wildcard import are study adapters. SymPy uses all three original fix-commit tests in its N-dimensional array test module. Every target failed on its parent and passed on the corresponding maintainer revision. [Case definitions and source revisions](design.json) · [Exact native test identities, outputs and patch diffs](../../../results/upstream-agent/review-03/evaluation.json)

## Behavior versus formatting

| Endpoint across seven projects | Tests alone | With raw finding | With explained finding |
|---|---:|---:|---:|
| Conforming response envelope | 7/7 | 6/7 | 7/7 |
| Compiled and tested after extraction | 7/7 | 7/7 | 7/7 |
| Reported target passed | 2/7 | 5/7 | 5/7 |
| Entire group passed after extraction | 2/7 | 4/7 | 3/7 |
| Both format and entire group passed | 2/7 | 3/7 | 3/7 |

The three new arms consumed 894, 1,015 and 1,096 tokens respectively across three runs each. A fresh rescan of each distinct new candidate module confirmed that the tree warning persisted, boltons went from two target-rule findings to one in both warning arms, and the SymPy finding cleared in all arms. The SymPy maintainer also included an informative exception message. All three agent patches omitted that detail. [Joined per-patch scores and paired wins/ties/losses](../../../results/upstream-agent/review-03/summary.json) · [Parent and maintainer scans](scans.json) · [Post-repair scans by candidate hash](../../../results/upstream-agent/review-03/post-scans.json)

The prospective freeze was commit `c9bc791`. Each condition saw the same parent excerpt and failing-test summary. The diagnostic arms received one finding for the observed fault; boltons had a second stale name on the same line. All boltons arms received the two current helper names as parent-module context. The post-repair scans occurred after generation and supplied no additional agent feedback. The seven-case summary uses the archived earlier responses, including the independently tested recovery for PyPDF2. The earlier official scores remain available. The three new projects have one observation per rule, so the table describes paired cases rather than estimating rule-wide effectiveness. [Frozen protocol](PROTOCOL.md) · [Nine-request schedule and input checksums](../../../results/upstream-agent/review-03/manifest.json) · [Earlier recovery evidence](../../../results/upstream-agent/review-02/sensitivity.json)

Fresh Git exports reproduced all six controls and nine candidate outcomes, including the individual test identities, source digests and diffs. All 24 VeriCode tests passed.

## Reproduce

From the VeriCode checkout, use Python 3.12 for orchestration and the original Python 3.8.20 test environment with pytest 8.3.5 and mpmath 1.3.0. Once the mirrors and environment are present, all native evaluation and figure generation work offline. The examples below use the runtime path from the original upstream setup. Use a fresh export directory. [Runtime setup](../README.md#replay)

```sh
mkdir -p .local/rule-mirrors
git clone --bare --single-branch https://github.com/TheAlgorithms/Python.git .local/rule-mirrors/algorithms.git
git clone --bare --single-branch https://github.com/mahmoud/boltons.git .local/rule-mirrors/boltons.git
git clone --bare --single-branch https://github.com/sympy/sympy.git .local/rule-mirrors/sympy.git
.local/upstream-runtime/bin/python -m pip install pytest==8.3.5 mpmath==1.3.0
.venv/bin/python experiments/upstream/rules/prepare.py --mirrors .local/rule-mirrors --trees .local/rules-inputs
.venv/bin/python experiments/upstream/rules/run.py evaluate --trees .local/rules-inputs --python .local/upstream-runtime/bin/python --output .local/rules-replay.json
.venv/bin/python experiments/upstream/rules/summarize.py
```

To collect a separate set of responses, start the pinned model and run `run.py generate --trees .local/rules-inputs --records .local/new-rule-run` from the appropriate script path. To replicate the supplementary static check, start the local Sonar service with JDK 21 and run `experiments/upstream/rules/post_scan.py` under the orchestration interpreter with `--trees .local/rules-inputs --output .local/rule-rescan.json`. Fresh analysis IDs and timings will differ. [Local model and scanner setup](../../../README.md#reproduce-the-phase-4-comparison)

Rebuild the artwork with Matplotlib 3.10.8, then compile both PDFs with Typst 0.15. The figure directory includes SVG and 300 dpi PNG versions. [Per-case results](../../../results/figures/upstream/04-rule-outcomes.svg) · [Format and behavioral endpoints](../../../results/figures/upstream/05-format-and-behavior.svg) · [Post-repair warning counts](../../../results/figures/upstream/06-post-repair-findings.svg)

```sh
python experiments/upstream/rules/plot_rules.py
typst compile --root . experiments/upstream/extension/report/article.typ output/pdf/upstream-repair-study.pdf
typst compile --root . experiments/upstream/extension/report/brief.typ output/pdf/upstream-repair-brief.pdf
```

The accepted upstream changes and their licenses provide provenance for the historical code excerpts. [TheAlgorithms fix](https://github.com/TheAlgorithms/Python/commit/2595cf059d677c39513a9d75f1736bc5b84d6298) · [License](licenses/tree.txt) · [boltons fix](https://github.com/mahmoud/boltons/commit/469bb2679433b1229ba3978bdbc0e5bad5aac3ee) · [License](licenses/exports.txt) · [SymPy fix](https://github.com/sympy/sympy/commit/514a00afdd828ba48a7e3f0863ece80c8a401549) · [License](licenses/subtract.txt)

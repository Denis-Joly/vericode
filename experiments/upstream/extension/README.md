# Raw Sonar warnings across four upstream projects

**The lead did not replicate.** In the new pair, tests alone passed 0/2 complete upstream test groups, raw warnings passed 0/2, and explained warnings passed 1/2. Across both cohorts the corresponding results were 1/4, 2/4 and 2/4. Each project carries equal weight. [Updated seven-project report and brief](../rules/README.md)

| New project | Parent | Tests alone | Tests + raw | Tests + explained | Maintainer |
|---|---:|---:|---:|---:|---:|
| more-itertools, all intersperse tests | 0/4 | 0/4 | 3/4 | 3/4 | 4/4 |
| PyPDF2, all destination tests | 2/3 | 2/3 | Invalid reply | 3/3 | 3/3 |

The raw PyPDF2 response contained one fenced code block preceded by prose. The previously frozen parser rejected the reply. In a separately logged extraction check, that code produced the exact same module as the explained answer and passed 3/3. This explains the one-project difference in this cohort. The more-itertools diagnostic arms made the same one-line repair. The fourth test requires invalid input to raise immediately and both generated generators defer validation until iteration. [All new native traces and patch diffs](../../../results/upstream-agent/review-02/evaluation.json) · [Post hoc extraction and native rerun](../../../results/upstream-agent/review-02/sensitivity.json) · [First cohort](../agent/RESULTS.md)

Both projects have public historical fixes for generator termination on Python 3.8.20. S8493 was the observed rule in each case. PyPDF2 kept explicit raises inside an older-version branch and the fixed module still receives two findings. The new cases are conveniences selected for warning and test availability. Project diversity increased while rule diversity stayed the same. Scoring includes both repair content and response applicability. [more-itertools fix and tests](https://github.com/more-itertools/more-itertools/commit/ada89cfa1318bb3438afab05a38b867f2e8c0106) · [PyPDF2 fix and tests](https://github.com/py-pdf/pypdf/commit/fcd1aed0f762d5c26eba9bcdff4eb8e0eb39ca8f) · [Parent and maintainer scans](scans.json) · [Protocol](PROTOCOL.md)

## Figures

All plots use archived responses and test outcomes directly. Each SVG has a corresponding 300 dpi PNG in the same directory. Colors, labels, and marker shapes allow the pass counts and case-level mechanisms to be read without using color alone. [Paired project outcomes](../../../results/figures/upstream/01-paired-outcomes.svg) · [Test and parser mechanisms](../../../results/figures/upstream/02-repair-mechanisms.svg) · [Token use and verified repairs](../../../results/figures/upstream/03-token-cost.svg)

## Offline replay

Use Python 3.12 for the orchestration scripts and Python 3.8.20 with pytest 8.3.5, nose 1.3.7 and six 1.17.0 for the upstream tests. The example uses the conda environment path in the original qualification instructions. Export unmodified upstream trees into a fresh directory. The evaluator checks production and test hashes, overlays the fix-commit test file inside a temporary evaluation copy and checks the imported module path. The two Git clones and runtime setup are one-time downloads. [Runtime setup](../README.md#replay) · [Design and exact test selectors](design.json)

```sh
mkdir -p .local/upstream-mirrors
git clone --mirror https://github.com/more-itertools/more-itertools.git .local/upstream-mirrors/more-itertools.git
git clone --mirror https://github.com/py-pdf/pypdf.git .local/upstream-mirrors/pypdf.git
.local/upstream-runtime/bin/python -m pip install six==1.17.0 pytest==8.3.5
.venv/bin/python experiments/upstream/extension/prepare.py --mirrors .local/upstream-mirrors --trees .local/extension-inputs
.venv/bin/python experiments/upstream/extension/run.py evaluate --trees .local/extension-inputs --python .local/upstream-runtime/bin/python --output .local/extension-scores.json
.venv/bin/python experiments/upstream/extension/sensitivity.py --trees .local/extension-inputs --python .local/upstream-runtime/bin/python --output .local/extension-sensitivity.json
```

To generate new responses, start the project's pinned loopback model and use `run.py generate --trees .local/extension-inputs --records .local/new-upstream-run`. The recorded campaign has six model calls at seed 17. It was run after the protocol freeze at commit `045fd21`. The archived official responses are immutable inputs to the offline replay. [Actual prompts, replies and schedule](../../../results/upstream-agent/review-02/manifest.json) · [Project model setup](../../../README.md#reproduce-the-phase-4-comparison)

## Rebuild the reports

The figures use Matplotlib 3.10.8. The current reports incorporate the third cohort. Build the current charts using the instructions in the [seven-project study](../rules/README.md#reproduce) before compiling the report sources. The reports use Typst 0.15, STIX Two Text and Helvetica Neue. Run from the repository root, with Matplotlib available to the selected Python interpreter. The generated vector artwork and printed documents are included. Source excerpts in the response archives retain their upstream licenses. [more-itertools license](licenses/more-itertools.txt) · [PyPDF2 license](licenses/pypdf.txt)

```sh
python experiments/upstream/extension/figures.py
typst compile --root . experiments/upstream/extension/report/article.typ output/pdf/upstream-repair-study.pdf
typst compile --root . experiments/upstream/extension/report/brief.typ output/pdf/upstream-repair-brief.pdf
```

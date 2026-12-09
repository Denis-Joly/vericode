# VeriCode

**When does a SonarQube warning help an LLM repair Python code?**

**[Read the one-page research brief](output/pdf/upstream-repair-brief.pdf)** · [Full seven-project study (PDF)](output/pdf/upstream-repair-study.pdf) · [Inspect a NetworkX patch](results/upstream-agent/review-01/networkx-raw.json) · [See its upstream test results](experiments/upstream/agent/RESULTS.md#networkx)

| Experiment | What counted as a repair? | Result |
|---|---|---|
| **Single attempt** on seven historical bugs from seven projects, selected for a relevant warning. Each model prompt included a source excerpt and a failing-test summary. | Extracted code passed the entire selected upstream test group | Failing-test summary alone **2/7**, with a raw warning **4/7**, with an explained warning **3/7**. Both raw-warning gains came from the same generator-termination rule. Requiring a correctly formatted response as well gave **2/7, 3/7, 3/7**. [Case results](experiments/upstream/rules/README.md) |
| **Iterative repair** on ten benchmark cases. The model received the task and source, then visible-test results after each patch to guide revisions, with up to three calls. | The patch met the case’s independent acceptance checks, including privacy or maintainability where applicable | Visible-test feedback alone **7/10**, with fresh Sonar findings **6/10**. One case accounted for the difference. [Pilot report](docs/TECHNICAL_REPORT.md) |

On NetworkX, the raw warning identified a one-line fix that matched the maintainer’s module and passed all 16 traversal tests. Adding an explanation also fixed the empty-graph symptom, but the patch deleted setup used by every other test. Only 1/16 passed. [Maintainer’s change](https://github.com/networkx/networkx/commit/7c016c49a8e5f9f5bf46406633ed27f5c74ae768) · [Patch diffs and native test traces](results/upstream-agent/review-01/evaluation.json)

## Iterative repair pilot

**Test-guided repair (B) verified 7 of 10 cases. Adding fresh SonarQube findings (C) verified 6 of 10.** Both repaired six cases and both failed three. On the remaining case, B consolidated a duplicated threshold. C kept the duplication after seeing the same warning on all three turns. All 30 scheduled runs completed, including the one-shot baseline (A), which verified 7/10. Independent replay reproduced every final score.

| Across the same ten cases | B · Tests | C · Tests + Sonar |
|---|---:|---:|
| Verified repairs | 7 | 6 |
| Model tokens | 4,276 | 6,357 |
| Time inside the repair loop | 31.0 s | 374.6 s |
| Total active time, including evaluation and scans | 138.1 s | 393.1 s |

The observed difference was one repair in a ten-case cohort with one local model. Both strategies repaired both cases that had a direct initial warning. API fees were $0. [Results and limitations](docs/TECHNICAL_REPORT.md) · [Case outcomes](results/figures/p0-01/02-case-outcomes.png) · [Run-level table](results/processed/p0-01/run_metrics.csv) · [Reproduce the comparison](#reproduce-the-phase-4-comparison)

## Why one case changed the result

Both final patches for `single-cutoff` passed all 16 functional checks. The task also required a single editable threshold for both channels.

| B · Tests | C · Tests + Sonar |
|---|---|
| `def is_large(channel, units):`<br>　`return units >= 12` | `def is_large(channel, units):`<br>　`if channel == "desk":`<br>　　　`return units >= 12`<br>　`return units >= 12` |
| One threshold. Changing 12 to 15 updates both channels. | Two thresholds. C submitted the same source on all three turns. |

Sonar reported `python:S3516` on line 1 each time. Its message was “Refactor this method to not always return the same value.” S3516 flagged equivalent branch returns, an indirect clue to the duplicated threshold. The boolean result still varies with the input. The independent evaluator required one integer literal for the cutoff, changed it from 12 to 15 and checked both channels. Both strategies verified the two cases with direct warnings, `band-count` and `receipt-status`. [B transcript](results/phase4/p0-01/single-cutoff-B-17.json) · [C transcript](results/phase4/p0-01/single-cutoff-C-17.json) · [Acceptance code](src/vericode/acceptance.py)

## Reproduce the Phase 4 comparison

**Audit the archive.** From the checkout root, Python 3.11+ can regenerate the case table and summary using its standard library. The audit checks the frozen schedule, source hashes, diagnostic identities and token totals.

```sh
python3 scripts/analyze-p0.py --output .local/reproduction/tables
diff -ru results/processed/p0-01 .local/reproduction/tables
```

**Replay the candidates and figures.** Python 3.12 was used for the release check. The setup script verifies the CPython WASI archive and installs the pinned Wasmtime wheel. No model or Sonar service is needed for this replay.

```sh
python3.12 -m venv .venv
./scripts/setup-worker.sh
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/analyze-p0.py --replay --output .local/reproduction/replay
diff -ru results/processed/p0-01 .local/reproduction/replay
.venv/bin/python -m pip install matplotlib==3.10.8
.venv/bin/python scripts/plot-p0.py --data .local/reproduction/replay --output .local/reproduction/figures
```

**Generate new model responses.** The live campaign requires JDK 21 and `llama-server` from llama.cpp build `b7400-0759b09c9` on PATH. Set `JAVA_HOME` to the JDK in the scanner and Sonar terminals. On macOS use `export JAVA_HOME="$(/usr/libexec/java_home -v 21)"`. With the worker installed, run the commands below from the repository root. Allow several GB for downloads and local services.

```sh
./scripts/download-pilot.sh
./scripts/start-sonar.sh
# In a second terminal
./scripts/start-model.sh
# In a third terminal once both services report ready
.venv/bin/python scripts/with-sonar.py campaign --config configs/p0.json --output .local/reproduction/p0
.venv/bin/python scripts/analyze-p0.py --runs .local/reproduction/p0 --output .local/reproduction/new-tables
```

The wrapper issues a temporary token for the dedicated local SonarQube instance and revokes it on exit. Both services listen on loopback. Reusing an output directory resumes the same campaign. Stop both services when finished. New generations receive new scan IDs and timings. [Frozen settings](configs/p0.json) · [Original campaign](results/phase4/p0-01)

## Evidence and provenance

- [Technical report](docs/TECHNICAL_REPORT.md) and [printable report](output/pdf/vericode-report.pdf)
- [Success intervals](results/figures/p0-01/01-verified-repairs.png), [ten-case breakdown](results/figures/p0-01/02-case-outcomes.png), and [computational cost](results/figures/p0-01/03-cost-performance.png)
- [Research protocol](docs/RESEARCH_PROTOCOL.md), [architecture decisions](docs/DECISION_LOG.md), and [engineering pilots](docs/PROGRESS.md)
- [Exploratory follow-up on the review instruction](experiments/self-check/RESULTS.md)
- [Two upstream bug qualifications with maintainer fixes, original tests, and Sonar findings](experiments/upstream/README.md)

Original project code and fixtures use the [MIT license](LICENSE). The two adapted QuixBugs cases retain their [upstream notice](benchmark/licenses/QuixBugs-MIT.txt) and identify their source revision in the case metadata. Model weights, third-party runtimes and Sonar distributions are downloaded separately.

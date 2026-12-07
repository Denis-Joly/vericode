# Six repairs on two upstream Python bugs

Only the raw-warning condition produced a patch that passed the surrounding upstream tests for both bugs. The explanation condition also fixed both reported symptoms, but its NetworkX patch broke every other test in the edge traversal module. All three conditions produced the same CPython edit. [Full diffs and native test traces](../../../results/upstream-agent/review-01/evaluation.json)

| Input to the agent | NetworkX empty graph | NetworkX edge-BFS module | CPython conflicting options | CPython SMTPDChannelTest class |
|---|---|---:|---|---:|
| Buggy parent control | Fail | 15/16 | Fail | 64/65 |
| Tests alone | Fail | 15/16 | Pass | 65/65 |
| Tests + raw Sonar warning | Pass | 16/16 | Pass | 65/65 |
| Tests + warning + short explanation | Pass | 1/16 | Pass | 65/65 |
| Maintainer control | Pass | 16/16 | Pass | 65/65 |

The counts include the named regression. Each regression also ran alone against the same module. A fresh offline replay reproduced every patch, syntax-tree comparison, exit code and test count. The 24 VeriCode unit tests passed.

## NetworkX

Sonar S8493 told the model to replace `raise StopIteration` with `return`. With the failing-test summary alone, the agent removed a blank line and kept the failing statement. With the raw warning, it made the one-line substitution and reproduced the full maintainer module byte for byte. With the explanation, it made the same substitution but omitted the remainder of the editable block. This deleted the setup for graph direction, edge options and multigraph keys. The empty-graph case returned before it needed those variables. All 15 other tests errored with `NameError` on `directed`. [Upstream fix](https://github.com/networkx/networkx/commit/7c016c49a8e5f9f5bf46406633ed27f5c74ae768) · [Tests-alone response](../../../results/upstream-agent/review-01/networkx-tests.json) · [Raw-warning response](../../../results/upstream-agent/review-01/networkx-raw.json) · [Explained response](../../../results/upstream-agent/review-01/networkx-explained.json)

## CPython

Sonar S3984 identified a constructed exception that the code discarded. The failing-test summary specified that the constructor should raise `ValueError` when both options were true. All three model patches added `raise` to the existing expression. The maintainer also moved the line break between adjacent string literals and realigned the continuation. The exception text and full module syntax tree matched in all three conditions. The upstream commit also contributed the regression test used for grading. The patch comparison covers the production module. [Upstream fix](https://github.com/python/cpython/commit/1a815389cccef2e28e2d27f14e71a1b708cfb20f) · [Tests-alone response](../../../results/upstream-agent/review-01/cpython-tests.json) · [Raw-warning response](../../../results/upstream-agent/review-01/cpython-raw.json) · [Explained response](../../../results/upstream-agent/review-01/cpython-explained.json)

## Scope and replay

The protocol was frozen at commit `6787aca` before the first call. Each condition received the same localized source block and a factual summary of the failing test. The model saw neither the surrounding tests nor the reference patch in its prompt. The two diagnostic conditions used the qualified Sonar finding from the same parent source digest. Each of the six independent, one-turn requests used Qwen2.5-Coder-1.5B-Instruct Q4_K_M, seed 17, greedy decoding and the same 384-token output limit. The calls consumed 1,750 tokens in total. The explained NetworkX response ended normally. Each raw response was applied with the frozen block replacement rules. [Protocol](PROTOCOL.md) · [Exact explanations](design.json) · [Run manifest](../../../results/upstream-agent/review-01/manifest.json)

These are two public historical bugs selected for warnings on their faulty lines. With one generation per condition and localized edit windows, the experiment supports a case-by-case comparison. It gives no reliable estimate of how often adding a warning or an explanation will help on new projects. In this sample, grading only the reported regression would have counted both warning conditions as equally successful.

To replay the archived responses, prepare the pinned source snapshots and Python 3.8.20 runtime using the upstream qualification instructions, then run the following command. The output contains the patch diff against each parent, exact source hashes, comparison outcomes and native test logs. The command uses the environment path from those setup instructions. [Source and runtime setup](../README.md#replay) · [NetworkX license](licenses/networkx.txt) · [CPython license](licenses/cpython.txt)

```sh
.venv/bin/python experiments/upstream/agent/evaluate.py \
  --sources .local/upstream-inputs \
  --native-python .local/upstream-runtime/bin/python \
  --records results/upstream-agent/review-01 \
  --output .local/upstream-agent-replay.json
```

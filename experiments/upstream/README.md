# Two verified upstream Python repairs

Each case pairs the parent revision with an accepted upstream commit. We ran the same upstream test on both sides, verified the path of the imported module inside the test process, and scanned the complete affected file with VeriCode’s pinned SonarQube profile. A separate WASI check isolates the changed behavior. The tests exercise maintainer-written patches. These two cases contribute no model runs to the frozen ten-case campaign. [Revisions and source/test hashes](cases.json) · [Native traces, worker outcomes and scan IDs](qualification.json)

## NetworkX — empty edge traversal

Iterating over the edges of an empty graph should produce an empty list. The original generator explicitly raised `StopIteration`. Under the Python 3.7+ generator semantics, this escapes as a `RuntimeError`. The July 2018 fix returns from the generator when the starting node list is empty. [Parent source, line 99](https://github.com/networkx/networkx/blob/fbce5c9a6fcc473d27240fd218db1378c6b38d34/networkx/algorithms/traversal/edgebfs.py#L99) · [Maintainer’s fix](https://github.com/networkx/networkx/commit/7c016c49a8e5f9f5bf46406633ed27f5c74ae768)

| Observation | Parent | Fixed |
|---|---|---|
| Sonar on the complete module | S8493, line 99. “Replace this \"raise StopIteration\" with a \"return\" statement.” | Zero findings |
| Existing upstream test, `TestEdgeBFS.test_empty` | `RuntimeError: generator raised StopIteration` | Passed. The traversal returned `[]`. |
| Isolated worker, empty graph | Raised `RuntimeError` | Returned `[]` |

The native test executes `list(edge_bfs(nx.Graph()))` against the actual upstream package. The test file is identical at both commits. For the WASI check, the entire traversal module is present and an empty-graph stand-in supplies its node iterator. This check covers the empty-input path. [Upstream test](https://github.com/networkx/networkx/blob/7c016c49a8e5f9f5bf46406633ed27f5c74ae768/networkx/algorithms/traversal/tests/test_edgebfs.py#L16-L19) · [NetworkX BSD license](https://github.com/networkx/networkx/blob/7c016c49a8e5f9f5bf46406633ed27f5c74ae768/LICENSE.txt)

## CPython — incompatible SMTP channel options

The historical `smtpd.SMTPChannel` constructor should reject `enable_SMTPUTF8=True` together with `decode_data=True`. It constructed a `ValueError`, discarded it and continued. The October 2015 maintainer fix added `raise` and a regression test for that precise option pair. [Parent source, line 140](https://github.com/python/cpython/blob/5ae56919ab46e07e9bd6e5530cddac75e0276505/Lib/smtpd.py#L140-L141) · [Maintainer’s fix](https://github.com/python/cpython/commit/1a815389cccef2e28e2d27f14e71a1b708cfb20f)

| Observation | Parent | Fixed |
|---|---|---|
| Sonar on the complete module | S3984, line 140. “Raise this exception or remove this useless statement.” | S3984 cleared. Two unrelated findings remained on both revisions. |
| Upstream test, `SMTPDChannelTest.test_decode_data_and_enable_SMTPUTF8_raises` | `AssertionError: ValueError not raised by SMTPChannel` | Passed. The constructor raised `ValueError`. |
| Isolated worker, all four boolean combinations | 3/4 passed. The invalid pair silently selected `False`. | 4/4 passed. All three valid pairs retained their results. |

The native run uses the test and mock-socket fixture from the fix commit for both revisions, swapping only the module under test. The WASI check extracts the original flag-validation branch by syntax-tree location and exercises it without sockets. In this case Sonar offers two remedies. Deleting the expression would clear the warning while leaving the upstream test failing. [Upstream test](https://github.com/python/cpython/blob/1a815389cccef2e28e2d27f14e71a1b708cfb20f/Lib/test/test_smtpd.py#L316-L320) · [CPython license](https://github.com/python/cpython/blob/1a815389cccef2e28e2d27f14e71a1b708cfb20f/LICENSE)

## Replay

Run these commands from the VeriCode checkout. The native runner uses CPython 3.8.20, nose 1.3.7 and decorator 4.4.2 for compatibility with the historical tests. The main checkout uses its documented WASI environment. The fetch script downloads the pinned public sources and the original CPython test helpers into a fresh directory under `.local`.

```sh
experiments/upstream/fetch.sh .local/upstream-inputs
conda create -y -p .local/upstream-runtime --override-channels -c conda-forge python=3.8.20 nose=1.3.7 decorator=4.4.2
.venv/bin/python experiments/upstream/qualify.py --sources .local/upstream-inputs --native-python .local/upstream-runtime/bin/python
```

The default replay executes the native tests and WASI checks, verifies the source/test hashes and checks the target findings against archived scan records. For live scanner verification, start the local Sonar service with JDK 21, then add `--live-output .local/upstream-fresh.json` to the final command. This repeats all eight scans (full file and worker input, before and after, for both projects). Each scan is tied to its submitted source digest. [Main setup](../../README.md#reproduce-the-phase-4-comparison)

These cases were deliberately screened for a warning on the changed behavior. For example, the parent of Click’s `fab5356` fix for dash paths had no findings in the affected module under this profile, so it could not supply a warning-positive case. The two selected cases establish positive controls for studying diagnostic feedback. Their public histories and selection method limit claims about production warning prevalence or model generalization.

The subsequent six-run agent comparison used these same two cases. Only the raw-warning condition passed both surrounding test groups. [Agent patches, maintainer comparisons and replay](agent/RESULTS.md)

The replication added more-itertools and PyPDF2. Raw and explained warnings each passed two of the four complete test groups across cohorts. [Four-project study, figures and replay](extension/README.md)

The third cohort added rules for return types, public exports and exceptions. Across seven projects, raw warnings passed four complete groups after code extraction and three under strict formatting. [Updated report, figures and independent format scores](rules/README.md)

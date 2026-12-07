# VeriCode v0.1.0 release candidate

**Candidate 1 · December 7, 2026.** This local candidate packages the frozen ten-case comparison, three figures, complete model transcripts, a separate exploratory review experiment, and the applicant’s supporting materials. The project reached the ten-case P0 scope. The 30-case, two-repetition P1 campaign remains a possible extension. [README and reproduction](../README.md) · [Technical report](TECHNICAL_REPORT.md) · [Application package](APPLICATION.md)

## Research and engineering review

| Criterion | Score | Evidence and limit |
|---|---:|---|
| Alignment with Sonar research engineering | 22/25 | Real scanner/API integration, benchmark design, and a measured product trade-off. Industrial-scale operation and cross-team delivery require evidence from other work. [Role mapping](SONAR_JOB_ALIGNMENT.md) |
| Scientific and experimental rigor | 16/20 | Precommitted P0 cohort, matched arms, all paired outcomes retained, independent oracles. One repetition with one model and just three relevant P0 warnings limit generalization. [Protocol](RESEARCH_PROTOCOL.md) |
| Software engineering quality | 17/20 | Isolated execution, durable provider records, resource limits, regression tests and CI configuration. The repair harness supports small Python functions with JSON inputs and outputs. [Engine](../src/vericode/engine.py) · [Tests](../tests) |
| Agentic AI implementation | 13/15 | Three executable strategies share the provider and agent loop. Fresh feedback, finish actions and failed attempts are observable. Transfer to another model remains open. [Model transcripts](../results/phase4/p0-01) |
| Reproducibility | 9/10 | Checked source identities and token ledgers, pinned artifacts, and offline replay of all final candidates. A live regeneration also depends on external runtime distributions. [Audit commands](../README.md#reproduce-the-phase-4-comparison) |
| Documentation and communication | 9/10 | Case-level visualizations, a paired code example, a three-page report, and concise application copy. Applicant review of first-person claims remains pending. [Printable report](../output/pdf/vericode-report.pdf) · [Application materials](APPLICATION.md) |
| **Total** | **86/100** | Internal assessment of the local candidate. |

The highest-value research extension is an independently selected set of harder warning-bearing cases on which the tests-only model has room to improve. Fix the selection rule before observing model outcomes and report clean-scan controls alongside those cases. A second model would then test whether warning use depends on model capability. Repetitions of the existing greedy run would mainly test implementation stability.

## Release decision

GO for applicant review. Before a public release, the applicant should review the first-person application wording and the author name and email in Git history. The current package includes the project’s MIT license and the pinned QuixBugs attribution. Runtime downloads, local service credentials and model weights are outside the tracked tree. Public release and application submission are separate decisions for the applicant.

**Clean-clone verification.** All 24 framework tests passed. The P0 replay reproduced all 30 final scores, both result tables and the three PNGs byte for byte on the validation machine. The separately frozen follow-up reproduced all twelve review scores. The checks used a fresh Python environment and the checksum-verified cached WASI download. [Phase record](PROGRESS.md)

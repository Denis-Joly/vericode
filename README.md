# VeriCode

**Static Analysis-Guided Agentic Code Repair**

Can a repair agent use SonarQube findings to produce more correct patches at a reasonable cost? VeriCode measures correctness with evaluator-owned checks. The experiment compares test-guided repair with the same workflow plus fresh static diagnostics. A one-shot repair is the secondary baseline.

### Phase 3 status

All three strategies ran on two engineering cases excluded from the final cohort. Each arm verified **0 of 2 repairs**. On interval overlap, Sonar correctly flagged a self-comparison and then accepted an incorrect revision without findings. On box counting, it reported no findings on either snapshot. Both iterative arms finished after the first patch despite a failing visible example. This pilot supports a matched experiment and exposes a risk that the small model may solve too few tasks to distinguish the strategies. [Six pilot records](results/phase3/comparative-01) · [Protocol](docs/RESEARCH_PROTOCOL.md)

The frozen cohort contains ten qualified cases, including two public QuixBugs algorithms and eight original tasks. Three originals pass their functional examples while failing an independent privacy or maintainability criterion. Three cases have a relevant initial finding; seven have none. The local 30-run confirmatory campaign is ready for Phase 4. [Qualification](results/phase3/p0-qualification.json) · [Coverage labels](benchmark/manifests/p0-relevance.json) · [Freeze](benchmark/manifests/p0-freeze.json)

### What the first pilot found

A local Qwen model used a Sonar finding to revise an interval-overlap predicate. SonarQube reported zero findings on the patch. The patch still failed 126 of 784 held-out input pairs, exactly as many as the original. The hand-written reference passed all 784. The model changed a self-comparison to a condition guaranteed by the input contract. This one positive-control case establishes a working measurement loop. The ten-case confirmatory comparison is frozen. [Run record](results/pilot/attempt-01.json) · [Feasibility report](docs/TECHNICAL_REPORT.md)

| Source | Visible examples passed | Hidden input pairs passed | Open findings |
|---|---:|---:|---:|
| Defective | 2/3 | 658/784 | 1 |
| Model patch | 2/3 | 658/784 | 0 |
| Reference | 3/3 | 784/784 | 0 |

### Phase 2 repair engine

The one-shot and test-guided strategies now accept full Python modules. On the same engineering fixture, both submitted an incorrect first patch. Strategy B received the failing disjoint-interval example and chose to finish. Both passed 658 of 784 hidden inputs. One case cannot establish which strategy works better. [One-shot trace](results/phase2/smoke-01/interval-contact-A-17.json) · [Test-guided trace](results/phase2/smoke-01/interval-contact-B-17.json)

To reproduce the A/B run, create the checkout virtual environment, download the pinned model and runtime, and start the model in one terminal. The shared download script also caches Sonar for the Phase 1 pilot.

```sh
python3.12 -m venv .venv
./scripts/download-pilot.sh
./scripts/setup-worker.sh
./scripts/start-model.sh
```

In a second terminal, run the full test suite and start a campaign in a new directory. Reusing the directory resumes it. The generated module runs inside a separate Wasmtime process. Only the Python standard library is mounted read-only. The host scores returned values against visible and hidden expectations. The worker supports synchronous functions with JSON inputs and outputs.

```sh
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
PYTHONPATH=src .venv/bin/python -m vericode.campaign --output results/phase2/my-run
```

The campaign checks the model weights and build, hashes the code and benchmark, and writes each provider response before executing its patch. A completed campaign can be reopened with the model server stopped. The archived manifest records the measured environment. [Configuration](configs/phase2.json) · [Smoke manifest](results/phase2/smoke-01/manifest.json)

### Reproduce the Phase 1 pilot

From the checkout root, Python 3.11+ can run the Phase 1 tests with its standard library. Phase 2 worker tests also require the setup step above. These tests also recompute the behavioral scores and verify source hashes for both archived runs. The live pilot was validated with Python 3.12.

```sh
python3 -m venv .venv
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```

For the live run, provide JDK 21 and a CPU-capable llama.cpp build with the HTTP server (validated with b7400, commit 0759b09c9). The scripts use curl, shasum and unzip. Allow about 4 GB for the initial model, ZIPs and extracted tools, plus space for indexes and caches. The download script verifies all three SHA-256 digests. On macOS, select Java with the command below. On Linux, set JAVA_HOME to the installed JDK 21.

```sh
export JAVA_HOME="$(/usr/libexec/java_home -v 21)"
./scripts/download-pilot.sh
./scripts/start-sonar.sh
```

Leave that terminal open. In a second terminal in the checkout, start the local inference service.

```sh
./scripts/start-model.sh
```

Once the model reports readiness, use a third terminal with the same JAVA_HOME setting. The runner waits for SonarQube readiness, initializes a random password in the ignored local directory for this dedicated instance, issues a temporary token and revokes it after the run. Both services listen on loopback. Start a fresh dedicated Community Build on port 19876 and the model on port 19877.

```sh
.venv/bin/python scripts/run-pilot.py
```

Each invocation creates a unique local Sonar project and a new JSON result under `results/pilot/`. The record includes prompts, raw model output, token counts, timings, independent scores and per-snapshot analysis IDs and source hashes. Stop both services with Ctrl-C in their terminals when finished. Replays may have different IDs and timings. The weights and server binaries stay in the ignored `.local/` directory. No API credits are needed. [Model distribution](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF) · [Community Build](https://docs.sonarsource.com/sonarqube-community-build/try-out-sonarqube)

### Design and status

In the Phase 1 diagnostic pilot, the provider receives the task, defective function, visible examples and normalized findings. Its only edit is a bounded return expression. SonarScanner submits each source revision to Community Build; the harness waits for completion and checks source identity before consuming findings. A separate evaluator uses a set-intersection oracle. The official MCP server was reviewed; the implemented integration uses SonarScanner CLI and the Web API. [Protocol](docs/RESEARCH_PROTOCOL.md) · [Architecture decisions](docs/DECISION_LOG.md) · [Five-day plan](docs/PROJECT_PLAN.md) · [Progress](docs/PROGRESS.md) · [Job alignment](docs/SONAR_JOB_ALIGNMENT.md)

### Reproduce Phase 3

After downloading the model, scanner and WASI worker as above, start the model and private SonarQube in their respective terminals. In a third terminal with `JAVA_HOME` set to JDK 21, run the pilot in a new directory. The credential wrapper issues and revokes a temporary token. Source code submitted to Sonar stays on loopback.

```sh
mkdir -p .local/reproduction
PYTHONPATH=src .venv/bin/python -m vericode.benchmark qualify --config configs/p0.json --output .local/reproduction/qualification.json
.venv/bin/python scripts/with-sonar.py campaign --config configs/phase3-pilot.json --output .local/reproduction/comparative
```

Use `configs/p0.json` for the separate confirmatory campaign. Its startup checks the frozen cases, engine, runtime, model, Sonar profile, protocol and qualification evidence. Historical result manifests describe the code used at the time. Use commit `da73e9e` for the original Phase 3 pilot engine and `49174d5` for Phase 2.

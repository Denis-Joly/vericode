"""Run or resume a configured repair campaign from the checkout root."""
import argparse
import datetime as dt
import fcntl
import hashlib
import importlib.metadata
import itertools
import json
import os
import platform
import re
import random
import uuid
import time
from pathlib import Path

from . import sonar
from .acceptance import assess
from .engine import account, repair
from .execution import ROOT, RUNTIME, evaluate
from .fixture import public_context
from .provider import LocalProvider, model_environment


def write_record(path: Path, data: dict) -> None:
    temporary = path.with_suffix(".tmp")
    with temporary.open("w") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    temporary.replace(path)


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def manifest(config: dict) -> dict:
    if not config["cases"] or any(not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name)
                                  for name in config["cases"]):
        raise ValueError("Expected case IDs made of letters, digits and hyphens")
    if not all(name.isidentifier() for name in config["cases"].values()):
        raise ValueError("Invalid case entrypoint")
    for key in ("strategies", "seeds"):
        if not config[key] or len(set(config[key])) != len(config[key]):
            raise ValueError(f"Empty or duplicate {key}")
    if set(config["strategies"]) - {"A", "B", "C"} or any(type(s) != int for s in config["seeds"]):
        raise ValueError("Expected A/B/C strategies and integer seeds")
    if not (0 < config["max_tokens"] < config["context_tokens"]):
        raise ValueError("Invalid generation budget")
    if any(type(config["worker"].get(k)) != int or config["worker"][k] <= 0 for k in
           ("memory_bytes", "wall_seconds", "fuel", "output_bytes")):
        raise ValueError("Worker limits must be positive integers")

    files = list(Path(__file__).parent.glob("*.py"))
    for case in config["cases"]:
        base = ROOT / "benchmark/cases" / case
        files.extend(base / relative for relative in ("public/task.txt", "public/solution.py",
                     "public/visible.json", "evaluation/hidden.py", "evaluation/reference.py",
                     "evaluation/metadata.json"))
        alternate = base / "evaluation/alternative.py"
        if alternate.exists():
            files.append(alternate)
    if config.get("freeze"):
        runtime_modules = {"campaign", "engine", "execution", "wasi_worker", "provider", "fixture", "acceptance", "sonar", "__init__"}
        files = [p for p in files if p.parent != Path(__file__).parent or p.stem in runtime_modules]
    lib = RUNTIME / "lib"
    library_hash = hashlib.sha256()
    for module in sorted(p for p in lib.rglob("*") if p.is_file()):
        library_hash.update(str(module.relative_to(lib)).encode() + b"\0" + digest(module).encode())
    return {"stdlib_sha256": library_hash.hexdigest(), "kind": config.get("kind", "engine_smoke"), "config": config, "python": platform.python_version(),
            "platform": [platform.system(), platform.machine()],
            "wasmtime": importlib.metadata.version("wasmtime"), "guest": "CPython 3.15.2 WASI",
            "guest_sha256": digest(RUNTIME / "python.wasm"),
            "files": {str(path.relative_to(ROOT)): digest(path) for path in sorted(files)}}


def run_case(path: Path, case: str, strategy: str, seed: int, config: dict,
             provider: LocalProvider) -> str:
    if path.exists():
        run = json.loads(path.read_text())
    else:
        run = {"case": case, "strategy": strategy, "seed": seed, "status": "running",
               "started_utc": dt.datetime.now(dt.UTC).isoformat(), "active_seconds": 0, "turns": []}
    if run["status"] not in ("running", "awaiting_evaluation"):
        return run["status"]
    clock = time.monotonic()

    def save() -> None:
        nonlocal clock
        now = time.monotonic()
        run["active_seconds"] += now - clock
        clock = now
        account(run)
        write_record(path, run)

    if run["status"] == "awaiting_evaluation":
        run.setdefault("repair_seconds", run["active_seconds"])
    base = ROOT / "benchmark/cases" / case
    context = public_context(base / "public")
    entrypoint = config["cases"][case]
    limits = config["worker"]

    def analyze(source: str) -> dict:
        if "sonar_project" not in run:
            run["sonar_project"] = "vericode-run-" + uuid.uuid4().hex
        try:
            return sonar.scan(source, run["sonar_project"])
        except Exception as error:
            raise sonar.ScanError(f"{type(error).__name__}: {error}") from error

    try:
        if run["status"] == "running":
            repair(run, context, entrypoint, provider, limits, save, analyze)
            run["repair_seconds"] = run["active_seconds"]
        if run["status"] == "awaiting_evaluation":
            scores = assess(base, run["candidate"], entrypoint, limits)
            run["scores"] = scores
            run["status"] = ("verified" if all(s["status"] == "passed" for s in scores.values())
                             else "failed_acceptance")
            if "C" in config["strategies"]:
                if strategy == "C":
                    run["final_scan"] = next(t["scan"] for t in reversed(run["turns"]) if t["action"] == "patch")
                else:
                    try:
                        run["final_scan"] = analyze(run["candidate"])
                    except sonar.ScanError as error:
                        run["posthoc_scan_error"] = str(error)
    except sonar.ScanError as error:
        run.update(status="scanner_error", error=str(error))
    except Exception as error:
        run.update(status="infrastructure_error", error=f"{type(error).__name__}: {error}")
    save()
    return run["status"]


def frozen_settings(inputs: dict) -> dict:
    # Record the host OS and Python patch version per run; pin the guest and evaluated code.
    return {k: v for k, v in inputs.items() if k not in ("python", "platform")}


def check_freeze(inputs: dict) -> None:
    path = inputs["config"].get("freeze")
    if inputs["config"].get("kind") == "confirmatory" and not path:
        raise ValueError("Confirmatory campaigns require a freeze record")
    if path:
        lock = json.loads((ROOT / path).read_text())
        if frozen_settings(inputs) != lock["settings"]:
            raise ValueError("Inputs differ from the frozen benchmark")
        if any(digest(ROOT / name) != expected for name, expected in lock["evidence"].items()):
            raise ValueError("Protocol or qualification evidence differs from the freeze record")


def campaign(config: dict, directory: Path) -> dict[str, str]:
    provider = LocalProvider(config)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        frozen = manifest(config)
        check_freeze(frozen)
        path = directory / "manifest.json"
        existing = json.loads(path.read_text()) if path.exists() else None
        if existing and existing["inputs"] != frozen:
            raise ValueError("Configuration, runtime or code differs from the saved manifest")
        rng = random.Random(config.get("schedule_seed", 0))
        rows = []
        for case, seed in itertools.product(config["cases"], config["seeds"]):
            arms = list(config["strategies"])
            if "schedule_seed" in config:
                rng.shuffle(arms)
            rows.extend((case, arm, seed) for arm in arms)
        outcomes = {}
        live_checked = False
        for case, strategy, seed in rows:
            key = f"{case}-{strategy}-{seed}"
            record_path = directory / (key + ".json")
            if record_path.exists() and not existing:
                raise ValueError("Found a run without its manifest")
            saved = json.loads(record_path.read_text()) if record_path.exists() else {}
            turns = saved.get("turns", [])
            uncertain_request = turns and turns[-1]["state"] == "requesting"
            needs_model = saved.get("status", "running") == "running" and not uncertain_request
            if needs_model and not live_checked:
                observed = model_environment(config)
                if config.get("model_environment", observed) != observed:
                    raise ValueError("Model environment differs from the frozen configuration")
                if observed["context"] < config["context_tokens"]:
                    raise ValueError("Configured context exceeds server capacity")
                if existing and existing["model_environment"] != observed:
                    raise ValueError("Model server differs from the saved manifest")
                sonar_env = sonar.environment() if "C" in config["strategies"] else None
                if existing and existing.get("sonar_environment") != sonar_env:
                    raise ValueError("Sonar environment differs from the saved manifest")
                if config.get("sonar_environment", sonar_env) != sonar_env:
                    raise ValueError("Live Sonar environment differs from the frozen configuration")
                if not existing:
                    existing = {"inputs": frozen, "model_environment": observed, "schedule": rows}
                    if sonar_env:
                        existing["sonar_environment"] = sonar_env
                    write_record(path, existing)
                live_checked = True
            outcomes[key] = run_case(record_path, case, strategy, seed, config, provider)
        return outcomes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/phase2.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    outcomes = campaign(json.loads(args.config.read_text()), args.output)
    print(json.dumps(outcomes, indent=2))
    if any(s in ("provider_error", "infrastructure_error", "interrupted_request", "scanner_error") for s in outcomes.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

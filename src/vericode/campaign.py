"""Run or resume the Phase 2 engineering smoke campaign from the checkout root."""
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
import runpy
import time
from pathlib import Path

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
    if set(config["strategies"]) - {"A", "B"} or any(type(s) != int for s in config["seeds"]):
        raise ValueError("Phase 2 supports A/B strategies and integer seeds")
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
    lib = RUNTIME / "lib"
    library_hash = hashlib.sha256()
    for module in sorted(p for p in lib.rglob("*") if p.is_file()):
        library_hash.update(str(module.relative_to(lib)).encode() + b"\0" + digest(module).encode())
    return {"stdlib_sha256": library_hash.hexdigest(), "kind": "engine_smoke", "config": config, "python": platform.python_version(),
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

    base = ROOT / "benchmark/cases" / case
    context = public_context(base / "public")
    entrypoint = config["cases"][case]
    limits = config["worker"]
    try:
        if run["status"] == "running":
            repair(run, context, entrypoint, provider, limits, save)
        if run["status"] == "awaiting_evaluation":
            # Only the trusted host loads expectations, after the agent has finished.
            hidden = runpy.run_path(str(base / "evaluation/hidden.py"))["cases"]
            suites = {"visible": json.loads(context["visible.json"]),
                      "hidden": [{"args": list(args), "expected": expected} for args, expected in hidden()]}
            scores = {}
            for name, examples in suites.items():
                outcome = evaluate(run["candidate"], entrypoint, examples, limits)
                scores[name] = {k: outcome[k] for k in ("passed", "total", "status")}
            run["scores"] = scores
            run["status"] = ("verified" if all(s["status"] == "passed" for s in scores.values())
                             else "failed_acceptance")
    except Exception as error:
        run.update(status="infrastructure_error", error=f"{type(error).__name__}: {error}")
    save()
    return run["status"]


def campaign(config: dict, directory: Path) -> dict[str, str]:
    provider = LocalProvider(config)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        frozen = manifest(config)
        path = directory / "manifest.json"
        existing = json.loads(path.read_text()) if path.exists() else None
        if existing and existing["inputs"] != frozen:
            raise ValueError("Configuration, runtime or code differs from the saved manifest")
        rows = list(itertools.product(config["cases"], config["strategies"], config["seeds"]))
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
                if observed["context"] < config["context_tokens"]:
                    raise ValueError("Configured context exceeds server capacity")
                if existing and existing["model_environment"] != observed:
                    raise ValueError("Model server differs from the saved manifest")
                if not existing:
                    existing = {"inputs": frozen, "model_environment": observed}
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
    if any(s in ("provider_error", "infrastructure_error", "interrupted_request") for s in outcomes.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

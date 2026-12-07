"""Record prospective coverage and qualify independent benchmark acceptance."""
import argparse
import json
import uuid
from pathlib import Path

from .campaign import write_record
from .execution import ROOT
from .sonar import get, scan


def coverage(config: dict, output: Path) -> None:
    if output.exists():
        raise FileExistsError(output)
    record = {"server": get("/api/system/status")["version"], "cases": {}}
    plugins = get("/api/plugins/installed")["plugins"]
    record["python_analyzer"] = next(p["version"] for p in plugins if p["key"] == "python")
    for case in config["cases"]:
        source = (ROOT / "benchmark/cases" / case / "public/solution.py").read_text()
        project = "vericode-coverage-" + uuid.uuid4().hex
        snapshot = scan(source, project)
        profile, = get("/api/qualityprofiles/search", project=project, language="py")["profiles"]
        snapshot["profile"] = {k: profile[k] for k in ("name", "activeRuleCount", "rulesUpdatedAt")}
        snapshot["project"] = project
        record["cases"][case] = snapshot
        write_record(output, record)
        print(case, len(snapshot["findings"]), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["coverage", "qualify"])
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if args.mode == "coverage":
        coverage(config, args.output)
    else:
        from .acceptance import qualify
        qualify(config, args.output)


if __name__ == "__main__":
    main()

"""Export immutable Git inputs for the three additional rules."""
import argparse
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--mirrors", type=Path, action="append", required=True)
p.add_argument("--trees", type=Path, required=True)
args = p.parse_args()
specs = json.loads(Path(__file__).with_name("design.json").read_text())
args.trees.mkdir(parents=True, exist_ok=True)
for case, spec in specs.items():
    name = spec["mirror"] + ".git"
    db = next(d / name for d in args.mirrors if (d / name).is_dir())
    git = ["git", "--git-dir", str(db)]
    assert subprocess.check_output(git + ["rev-parse", spec["after"] + "^"], text=True).strip() == spec["before"]
    paths = {"tree": [spec["path"]], "exports": ["boltons",spec["test_path"]], "subtract": ["sympy"]}[case]
    for side in ("before", "after"):
        dest = args.trees / f"{case}-{side}"
        if dest.exists():
            raise FileExistsError(dest)
        with tempfile.TemporaryDirectory(dir=args.trees) as temporary:
            stage = Path(temporary) / "stage"
            stage.mkdir()
            with tempfile.TemporaryFile() as buf:
                subprocess.run([*git, "archive", spec[side], *paths], stdout=buf, check=True)
                buf.seek(0)
                with tarfile.open(fileobj=buf) as data:
                    data.extractall(stage, filter="data")
            stage.rename(dest)

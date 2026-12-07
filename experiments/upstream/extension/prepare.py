"""Export pinned source trees from local upstream Git mirrors for offline evaluation."""
import argparse
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--mirrors", required=True, type=Path)
p.add_argument("--trees", required=True, type=Path)
args = p.parse_args()
specs = json.loads(Path(__file__).with_name("design.json").read_text())
args.trees.mkdir(parents=True, exist_ok=True)
for case, s in specs.items():
    git = ["git", "--git-dir", str(args.mirrors / f"{case}.git")]
    parent = subprocess.check_output([*git, "rev-parse", s["after"]+"^"], text=True).strip()
    if parent != s["before"]:
        raise ValueError("Upstream parent differs")
    for side in ("before", "after"):
        dest = args.trees / f"{case}-{side}"
        if dest.exists():
            raise FileExistsError(f"Choose a fresh tree directory: {dest}")
        with tempfile.TemporaryDirectory(dir=args.trees) as temporary:
            tree = Path(temporary) / "tree"
            tree.mkdir()
            with tempfile.TemporaryFile() as archive:
                subprocess.run([*git, "archive", s[side]], stdout=archive, check=True)
                archive.seek(0)
                with tarfile.open(fileobj=archive) as data:
                    data.extractall(tree, filter="data")
            tree.rename(dest)

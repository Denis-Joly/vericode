#!/usr/bin/env bash
# Fetch only the pinned upstream inputs needed by the native tests.
set -euo pipefail
dest=${1:-.local/upstream-inputs}
mkdir -p "$dest"
stage=$(mktemp -d "$dest/staging.XXXXXX")
trap 'rm -rf "$stage"' EXIT
nx_before=fbce5c9a6fcc473d27240fd218db1378c6b38d34
nx_after=7c016c49a8e5f9f5bf46406633ed27f5c74ae768
cp_before=5ae56919ab46e07e9bd6e5530cddac75e0276505
cp_after=1a815389cccef2e28e2d27f14e71a1b708cfb20f
for side in before after; do
    rev=$nx_before
    if [ "$side" = after ]; then rev=$nx_after; fi
    mkdir "$stage/networkx-$side"
    curl -fLsS --retry 2 "https://codeload.github.com/networkx/networkx/tar.gz/$rev" -o "$stage/nx.tar.gz"
    tar -xzf "$stage/nx.tar.gz" --strip-components 1 -C "$stage/networkx-$side"
done
curl -fLsS --retry 2 "https://codeload.github.com/python/cpython/tar.gz/$cp_after" -o "$stage/cp.tar.gz"
mkdir "$stage/cpython-before" "$stage/cpython-after" "$stage/cpython-support"
curl -fLsS --retry 2 "https://raw.githubusercontent.com/python/cpython/$cp_before/Lib/smtpd.py" -o "$stage/cpython-before/smtpd.py"
tar -xOzf "$stage/cp.tar.gz" "cpython-$cp_after/Lib/smtpd.py" > "$stage/cpython-after/smtpd.py"
tar -xzf "$stage/cp.tar.gz" --strip-components 2 -C "$stage/cpython-support" "cpython-$cp_after/Lib/test"
for dir in networkx-before networkx-after cpython-before cpython-after cpython-support; do
    if [ -e "$dest/$dir" ]; then
        echo "Input directory already exists: $dest/$dir. Use a fresh destination." >&2
        exit 1
    fi
done
for dir in networkx-before networkx-after cpython-before cpython-after cpython-support; do
    mv "$stage/$dir" "$dest/$dir"
done

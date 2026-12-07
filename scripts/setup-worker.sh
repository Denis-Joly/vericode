#!/usr/bin/env bash
# Install the isolated interpreter in the current checkout.
set -eu
mkdir -p .local/downloads
archive=.local/downloads/python-wasi.zip
url=https://github.com/brettcannon/cpython-wasi-build/releases/download/v3.15.2/python-3.15.2-wasi_sdk-33.zip
if [ ! -f "$archive" ]; then
    curl -fLsS --retry 2 "$url" -o "$archive.part"
    mv "$archive.part" "$archive"
fi
printf '%s  %s\n' b8a63559c56760bbdc310dedb74fd69d10bcbafae26b705bea0ad353ad256888 "$archive" | shasum -a 256 -c -
unzip -oq "$archive" -d .local/wasi
.venv/bin/python -m pip install --only-binary=:all: wasmtime==51.0.0

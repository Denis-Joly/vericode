#!/usr/bin/env bash
set -eu
exec llama-server -m .local/qwen.gguf --alias qwen2.5-coder-1.5b-q4km \
    --host 127.0.0.1 --port 19877 -c 2048 -np 1 -t 4 -ngl 0

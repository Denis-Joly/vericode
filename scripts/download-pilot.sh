#!/usr/bin/env bash
# Run from the checkout root. The model and tool archives remain untracked.
set -eu
mkdir -p .local/downloads
fetch() {
    url=$1
    target=$2
    checksum=$3
    if [ ! -f "$target" ]; then
        curl --fail --location --retry 2 "$url" -o "$target.part"
        printf '%s  %s\n' "$checksum" "$target.part" | shasum -a 256 -c -
        mv "$target.part" "$target"
    else
        printf '%s  %s\n' "$checksum" "$target" | shasum -a 256 -c -
    fi
}
server=sonarqube-26.12.0.136340
scanner=sonar-scanner-cli-8.0.1.6346
fetch "https://binaries.sonarsource.com/Distribution/sonarqube/$server.zip" ".local/downloads/$server.zip" a434efb0be39926f8a50d0c06180e9746eb532f48a3e1077434ed0564b8a92ce
fetch "https://binaries.sonarsource.com/Distribution/sonar-scanner-cli/$scanner.zip" ".local/downloads/$scanner.zip" 8fbfb1eb546b734a60fc3e537108f06e389a8ca124fbab3a16236a8a51edcc15
fetch "https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/resolve/f86cb2c1fa58255f8052cc32aeede1b7482d4361/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf" .local/qwen.gguf cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046
unzip -nq ".local/downloads/$server.zip" -d .local
unzip -nq ".local/downloads/$scanner.zip" -d .local

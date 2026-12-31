#!/usr/bin/env bash
# Requires the original large graph files, via ../prepare.py.
set -euo pipefail
cd "$(dirname "$0")"
work=${1:?provide absolute prepared R6 directory}
out=${2:?provide a new absolute result directory}
[[ "$work" == /* && "$out" == /* ]] || exit 2
mkdir "$out"
python ../verify.py
for b in x z; do
    graph="$work/qos-nexus-qec-r6/certificate/optimized-graph-${b}51.json"
    # Run committed sources in isolation. Never load a pre-existing shared object.
    if [[ "$b" == x ]]; then
        mkdir "$out/src"
        cp -R ../qos-nexus-qec* "$out/src/"
        rm -f "$out/src/qos-nexus-qec-r6/certificate/block_transfer.so"
    fi
    root="$out/src"
    export PYTHONPATH="$root/qos-nexus-qec-r5/extraction:$root/qos-nexus-qec-r2/circuit"
    python "$root/qos-nexus-qec-r6/certificate/native_bound.py" --distance 51 --steps 160 \
        --basis "$b" --prior "$graph" --graph-out "$out/$b-graph.json" --optimized --out "$out/$b.json"
    cmp "$graph" "$out/$b-graph.json"
done
python risk.py "$out"

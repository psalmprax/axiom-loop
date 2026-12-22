#!/usr/bin/env bash
# Replay the experimental suite from the two retired archives. Use a fresh output directory.
set -euo pipefail
if [[ $# != 3 ]]; then
    echo "usage: bash scripts/discovery.sh SCALE50 MILLION NEW_DIRECTORY" >&2
    exit 2
fi
parent=$1
previous=$2
out=$3
workers=${WORKERS:-4}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
test -f "$parent/data/seals.json"
test -f "$previous/weighted.json"
test -f "$previous/mag/summary.json"
mkdir "$out"
python -m axiom_loop.discovery.train "$previous/model.json" "$out" --workers "$workers"
python -m axiom_loop.synthesis.scale "$parent" "$out/nnps" nnps --shards 500 --size 10000 \
    --seed 31896647 --workers "$workers" --model "$out/compact.json"
python -m axiom_loop.discovery.grid "$out/mag" --workers "$workers"
python -m axiom_loop.discovery.audit "$out" --million "$previous" --retired "$parent" \
    --workers "$workers" > "$out/audit.json"
python -m axiom_loop.discovery.parallel "$out" "$previous/weighted.json" "$out/paired.json" --workers "$workers"
python -m axiom_loop.discovery.campaign "$out/campaign"
python -m axiom_loop.discovery.controls "$out" "$out/controls.json" --workers "$workers"
python -m axiom_loop.synthesis.challenge "$parent" "$previous/model.json" "$out/base.json" \
    --seed 8540917 --workers "$workers"
python -m axiom_loop.discovery.hard "$out/base.json" "$out/campaign/library.json" "$out/hard.json" --workers "$workers"
python -m axiom_loop.discovery.equations "$out/base.json" "$out/equations.json" --workers "$workers"
python -m axiom_loop.discovery.replay "$out" --campaign-folder "$out/campaign"
python -m axiom_loop.discovery.adversary "$out" "$out/adversary.json"
python -m axiom_loop.discovery.transfer "$parent" "$out/transfer.json" --workers "$workers"
python -m axiom_loop.discovery.neural "$out/campaign" "$out/neural"

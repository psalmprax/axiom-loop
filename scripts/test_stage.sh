#!/usr/bin/env bash
# Resolve the three remote stage heads once and test the current LOOP checkout.
# Use an isolated directory and print immutable commit IDs for reproducibility.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf 'axiom-loop %s\n' "$(git rev-parse HEAD)"
for project in non-neural-program-search mag-grav axiom-gtc; do
    dest="$tmp/$project"
    git init -q "$dest"
    git -C "$dest" fetch --quiet --depth=1 "https://github.com/psalmprax/$project.git" refs/heads/stage
    git -C "$dest" checkout -q --detach FETCH_HEAD
    printf '%s %s\n' "$project" "$(git -C "$dest" rev-parse HEAD)"
done
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$PWD:$tmp/non-neural-program-search/src:$tmp/mag-grav:$tmp/axiom-gtc/src"
python scripts/verify_stage.py
python "$tmp/axiom-gtc/benchmarks/cross_project.py" --full --plan cpu \
    --nnps "$tmp/non-neural-program-search" --loop "$PWD" --mag "$tmp/mag-grav"
python -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_hierarchical.py
python -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_guarded_projection.py
python -m unittest discover -s "$tmp/axiom-gtc/tests" -p 'test_interval*.py'
python -m unittest discover -s "$tmp/non-neural-program-search/src" -p test_validated_archive.py
python -m unittest omega.test_joint_calibration metrology.test_blind_pairs
python -m unittest discover -s tests -p test_bridge_requery.py
python -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_half_decode.py
python -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_resolution.py
python -m unittest discover -s "$tmp/non-neural-program-search/src" -p test_row_memory.py
python -m unittest omega.test_continuous_energy omega.test_trace_enclosure
python -m unittest discover -s tests -p test_sequential_probe.py
python -m unittest discover -s tests -p test_splice.py
python -m unittest discover -s tests -p test_pool_selection.py
python -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_optimal_resolution.py
python -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_packed_network.py
python -m unittest discover -s "$tmp/non-neural-program-search/src" -p test_overlap_memory.py
python -m unittest omega.test_validated_diamond
python -m omega.validated_design
python -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_byte_decoder.py
python -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_continuous_design.py
python -m unittest discover -s "$tmp/non-neural-program-search/src" -p test_transfer_memory.py
python -m unittest discover -s tests -p test_segments.py
python -m unittest discover -s tests -p test_query_value.py
python -m unittest omega.test_joint_diamond
python scripts/verify_joint_stage.py

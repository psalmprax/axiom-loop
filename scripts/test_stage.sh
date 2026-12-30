#!/usr/bin/env bash
# Resolve the three remote stage heads once and test the current LOOP checkout.
# Use an isolated directory and print immutable commit IDs for reproducibility.
set -euo pipefail
PYTHON="${PYTHON:-$(command -v python3 || command -v python)}"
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
export BLIS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONHASHSEED=0
"$PYTHON" -c 'import sys, numpy as np; print(sys.version); print("NumPy", np.__version__); np.show_config()'
export PYTHONPATH="$PWD:$tmp/non-neural-program-search/src:$tmp/mag-grav:$tmp/axiom-gtc/src"
"$PYTHON" scripts/verify_stage.py
"$PYTHON" "$tmp/axiom-gtc/benchmarks/cross_project.py" --full --plan cpu \
    --nnps "$tmp/non-neural-program-search" --loop "$PWD" --mag "$tmp/mag-grav"
"$PYTHON" -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_hierarchical.py
"$PYTHON" -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_guarded_projection.py
"$PYTHON" -m unittest discover -s "$tmp/axiom-gtc/tests" -p 'test_interval*.py'
"$PYTHON" -m unittest discover -s "$tmp/non-neural-program-search/src" -p test_validated_archive.py
"$PYTHON" -m unittest omega.test_joint_calibration metrology.test_blind_pairs
"$PYTHON" -m unittest discover -s tests -p test_bridge_requery.py
"$PYTHON" -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_half_decode.py
"$PYTHON" -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_resolution.py
"$PYTHON" -m unittest discover -s "$tmp/non-neural-program-search/src" -p test_row_memory.py
"$PYTHON" -m unittest omega.test_continuous_energy omega.test_trace_enclosure
"$PYTHON" -m unittest discover -s tests -p test_sequential_probe.py
"$PYTHON" -m unittest discover -s tests -p test_splice.py
"$PYTHON" -m unittest discover -s tests -p test_pool_selection.py
"$PYTHON" -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_optimal_resolution.py
"$PYTHON" -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_packed_network.py
"$PYTHON" -m unittest discover -s "$tmp/non-neural-program-search/src" -p test_overlap_memory.py
"$PYTHON" -m unittest omega.test_validated_diamond
"$PYTHON" -m omega.validated_design
"$PYTHON" -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_byte_decoder.py
"$PYTHON" -m unittest discover -s "$tmp/axiom-gtc/tests" -p test_continuous_design.py
"$PYTHON" -m unittest discover -s "$tmp/non-neural-program-search/src" -p test_transfer_memory.py
"$PYTHON" -m unittest discover -s "$tmp/non-neural-program-search/src" -p test_modular_algebra.py
"$PYTHON" -m unittest discover -s "$tmp/non-neural-program-search/src" -p test_witness_audit.py
"$PYTHON" -m unittest discover -s tests -p test_segments.py
"$PYTHON" -m unittest discover -s tests -p test_query_value.py
"$PYTHON" -m unittest discover -s tests -p test_library_search.py
"$PYTHON" -m unittest discover -s tests -p test_hard_query_policy.py
"$PYTHON" -m unittest omega.test_joint_diamond
"$PYTHON" scripts/verify_joint_stage.py

#!/usr/bin/env bash
# Current research validation; never use the historical replay checkouts here.
# Run from axiom-loop, with sibling companion checkouts.
set -euo pipefail
root="$(cd .. && pwd)"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
while read -r project revision; do
    [[ -n "$project" && -n "$revision" ]] || continue
    dir="$root/$project"
    if [[ ! -d "$dir/.git" ]]; then
        git init -q "$dir"
        git -C "$dir" fetch --quiet --depth=1 "https://github.com/psalmprax/$project.git" "$revision"
        git -C "$dir" checkout -q --detach FETCH_HEAD
    fi
    if [[ "${AXIOM_RESEARCH_WORKTREE:-0}" != 1 ]]; then
        [[ "$(git -C "$dir" rev-parse HEAD)" == "$revision" ]]
        [[ -z "$(git -C "$dir" status --porcelain --untracked-files=no)" ]]
    fi
    printf '%s %s\n' "$project" "$(git -C "$dir" rev-parse HEAD)"
done < scripts/research-project-pins.txt
export PYTHONPATH="$PWD:$root/axiom-gtc/src:$root/non-neural-program-search/src:$root/science:$root/mag-grav"
python -m pytest -q tests/test_omega*.py tests/test_artcog*.py tests/test_cross_verified*.py \
    tests/test_axiom_q.py tests/test_phase_research.py tests/test_proof_phase.py "$@"

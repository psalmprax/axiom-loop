#!/usr/bin/env bash
# Current research validation; never use the historical replay checkouts here.
# Run from axiom-loop, with sibling companion checkouts.
set -euo pipefail
root="$(cd .. && pwd)"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
while read -r project revision; do
    [[ -n "$project" && -n "$revision" ]] || continue
    dir="$root/$project"
    if [[ ! -e "$dir/.git" ]]; then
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
    tests/test_axiom_ir*.py tests/test_reversible_designer*.py tests/test_virtual_portfolio*.py tests/test_axiom_q.py tests/test_axiom_quantum_resume_integrity.py tests/test_training_resume.py tests/test_ranker_resume.py tests/test_guided_checkpoint.py \
    tests/test_phase_research.py tests/test_proof_phase.py "$@"

# Isolate companion tests to avoid sharing import caches and pytest settings.
# Explicit pytest arguments are reserved for focused LOOP investigations.
if [[ $# -eq 0 ]]; then
    python research/nexus-qec/verify.py --companions
    (cd "$root/axiom-gtc" && python -m pytest -q tests/test_axiom_ir*.py)
    (cd "$root/non-neural-program-search" && python -m pytest -q tests/test_omega_ir*.py)
    (cd "$root/science" && python -m pytest -q tests/test_axiom_ir*.py)
    (cd "$root/mag-grav" && python -m pytest -q omega/test_artcog_physics.py omega/test_omega*.py tests/test_omega*.py)
fi

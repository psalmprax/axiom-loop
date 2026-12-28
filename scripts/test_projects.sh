#!/usr/bin/env bash
# Run from the repository root. Reuse explicitly supplied project checkouts
# or fetch isolated, pinned copies under AXIOM_TEST_ROOT.
set -euo pipefail
root="${AXIOM_TEST_ROOT:-$PWD/.test-projects}"
mkdir -p "$root"

checkout_project() {
    local project=$1 revision=$2 dir="$root/$1"
    if [[ ! -d "$dir" ]]; then
        git init -q "$dir"
        git -C "$dir" fetch --quiet --depth=1 "https://github.com/psalmprax/$project.git" "$revision"
        git -C "$dir" checkout -q --detach FETCH_HEAD
    fi
    if [[ "$(git -C "$dir" rev-parse HEAD)" != "$revision" ]]; then
        echo "Unexpected revision in $dir. Choose another AXIOM_TEST_ROOT." >&2
        exit 1
    fi
}

if [[ -z "${AXIOM_LOOP_NNPS:-}" ]]; then
    checkout_project non-neural-program-search d20f8c8bcba2c65c2f7dceb7d9c636a78b75caf4
    export AXIOM_LOOP_NNPS="$root/non-neural-program-search"
fi
if [[ -z "${AXIOM_LOOP_MAGGRAV:-}" ]]; then
    checkout_project mag-grav b1b6cd877390f53f95b438b810139f47ee56f1c1
    export AXIOM_LOOP_MAGGRAV="$root/mag-grav"
fi
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
if [[ "${1:-}" == "--memory" ]]; then
    python -m pytest -q tests/test_{budget,memory,core,cert,engine_rules,solve,experiment,research,deep,synthesis,discovery,adviser,landmarks}.py -k 'not growth_changes'
    exit
fi
if [[ -z "${AXIOM_LOOP_APEDP:-}" ]]; then
    checkout_project science 393cbf5a5c29a33b642e386286bbbdee47cc2ef7
    export AXIOM_LOOP_APEDP="$root/science"
fi
if [[ -z "${AXIOM_GTC_SRC:-}" && -z "${AXIOM_GTC_LIB:-}" ]]; then
    checkout_project axiom-gtc f7335357b61a80d74629677d79a3abc11eb0ad80
    cmake -S "$root/axiom-gtc/native" -B "$root/build" -DCMAKE_BUILD_TYPE=Release
    cmake --build "$root/build" --target axiom_gtc_native -j 2
    export AXIOM_GTC_SRC="$root/axiom-gtc/src" AXIOM_GTC_LIB="$root/build/libaxiom_gtc_native.so"
fi
# Recent cross-project tests require a different, explicitly pinned checkout.
# Keep the frozen historical dependency paths and do not import new modules here.
export PYTHONPATH="$PWD:$AXIOM_LOOP_NNPS/src:$AXIOM_LOOP_MAGGRAV:$AXIOM_LOOP_APEDP:${AXIOM_GTC_SRC:-}"
if [[ $# -eq 0 ]]; then
    ignored=()
    for path in tests/test_omega*.py tests/test_artcog*.py tests/test_cross_verified*.py \
        tests/test_axiom_ir*.py tests/test_reversible_designer*.py tests/test_virtual_portfolio*.py tests/test_axiom_q.py tests/test_axiom_quantum_resume_integrity.py tests/test_training_resume.py tests/test_ranker_resume.py \
        tests/test_phase_research.py tests/test_proof_phase.py; do
        ignored+=(--ignore="$path")
    done
    python -m pytest -q tests "${ignored[@]}"
else
    python -m pytest -q "$@"
fi

# Preserve the pinned regression above. Additionally recheck live stage heads
# on stage CI, or when explicitly requested by a local maintainer.
if [[ "${AXIOM_TEST_STAGE:-}" == 1 || ( "${GITHUB_ACTIONS:-}" == true && "${GITHUB_REF:-}" == refs/heads/stage ) ]]; then
    bash scripts/test_stage.sh
fi

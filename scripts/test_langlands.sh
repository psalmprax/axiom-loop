#!/usr/bin/env bash
# Requires Python with pytest and SymPy, and Lean 4.19.0 with Std.
set -euo pipefail
cd "$(dirname "$0")/.."
bridge=research/partial-shtuka-bridge
python -m pytest -v tests/test_omega_{arithmetic_models,extension_fields,langlands_foundations,representation_models,linear_discovery,langlands_integrated,langlands_higher_rank,langlands_descent}.py
python "$bridge/langlands_audit.py"
python "$bridge/higher_rank_audit.py"
python "$bridge/descent_audit.py"

check_lean_proofs() {
    local module=$1 proofs name
    shift
    proofs=$(lean -DwarningAsError=true "$bridge/$module.lean") || { echo "$proofs"; exit 1; }
    echo "$proofs"
    for name in "$@"; do
        grep -Eq "^'Axiom$module[.]$name' (depends on axioms|does not depend on any axioms)" <<<"$proofs"
    done
    if grep -Fq sorryAx <<<"$proofs"; then
        exit 1
    fi
}
check_lean_proofs Hecke quadratic eigenPlus eigenMinus recover
check_lean_proofs Transfer tensorTrace localCharacter scaledInverse
check_lean_proofs Descent projectedFrame equalize powerSupport

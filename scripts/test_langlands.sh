#!/usr/bin/env bash
# Requires Python with pytest and SymPy, and Lean 4.19.0 with Std.
set -euo pipefail
cd "$(dirname "$0")/.."
bridge=research/partial-shtuka-bridge
python -m pytest -v tests/test_omega_{arithmetic_models,extension_fields,langlands_foundations,representation_models,linear_discovery,langlands_integrated}.py
python "$bridge/langlands_audit.py"
proofs=$(lean -DwarningAsError=true "$bridge/Hecke.lean") || { echo "$proofs"; exit 1; }
echo "$proofs"
for name in quadratic eigenPlus eigenMinus recover; do
    grep -Fq "'AxiomHecke.$name' depends on axioms" <<<"$proofs"
done
if grep -Fq sorryAx <<<"$proofs"; then
    exit 1
fi

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=${1:?provide an absolute campaign directory}
[[ "$work" == /* ]] || exit 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
run=(python campaign.py "$work")
"${run[@]}"
before=$(sha256sum "$work/receipt.json")
"${run[@]}"
test "$before" = "$(sha256sum "$work/receipt.json")"
python report.py "$work/receipt.json"

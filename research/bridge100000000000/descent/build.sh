#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -std=c++17 -O3 -Wno-deprecated-declarations descent.cpp -lcrypto -o descent
./descent "${1:-1000000}" | tee summary.json
python3 controls.py > controls.json

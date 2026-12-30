#!/bin/sh
set -eu
cd "$(dirname "$0")"
g++ -O3 -std=c++17 -fopenmp -Wno-deprecated-declarations dual_descent.cpp -lcrypto -o dual_descent
g++ -O3 -std=c++17 -fopenmp -Wno-deprecated-declarations inspect.cpp -lcrypto -o inspect
# Run in a new directory to preserve verified receipts:
# mkdir -p replay && (cd replay && ../dual_descent 100 3 0 16)
# python3 -B verify_artifacts.py  # validates original evidence in this directory

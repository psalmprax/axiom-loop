# NEXUS-QOS OMEGA-HW R12 — complete finite orbit cover and physical-model improvements

## Exact scope and results

The R11 10,000,000,000,000 virtual owners partition 281,509,353,259,008 labeled systematic CSS ranks for n=7,9,11,13. R12 closes the **structural search objective** over this entire finite domain, not ten trillion literal processes or independent physical simulations. All 222 disjoint representative-prefix tasks finished, covering 404,369,016 leaves, 312,473,340 valid leaves, 437,988,012 recursive nodes and approximately 1,794 summed CPU seconds. These are double-lex representatives, not guaranteed distinct isomorphism classes. 76,392 deterministic resource-bin witness records are retained in the raw checkpoint. Per-prefix identity, counters, hashes and independent minimum-edge witnesses are in evidence/orbit-summary.json. The raw checkpoint is archived separately.

Proof of cover: put Hx=[I|A] and Hz=[BA^T|B], B=[I|b], r=(n-1)/2. Row permutation coupled to left physical-coordinate permutation preserves the code up to relabeling; simultaneous first-r right coordinate and Hz row permutation places b into canonical low-bit form with weight K. Its residual column-permutation group acts within the two b classes (the final free coordinate is fixed). A lexicographically minimal sequence of numerical A rows over the finite orbit has nondecreasing rows. Within any column block agreeing in b and all earlier A rows, the current row must have ones at lower bit positions than zeros, or a column swap strictly lowers the first changed row. The traversal enumerates every such sequence by splitting the blocks after each row. This is coverage, not unique canonicalization. For X, the projected free-word target is t=(b,1); any column or pair of columns mapping to t witnesses weight <=2. K<=1 alone gives such a witness. For Z, the signature includes Hx syndrome and right-word parity against t; the target is (0,1). A labeled free column with syndrome Hamming weight below two necessarily collides with zero or a left column, so partial monotone pruning is sound. Exact shortest-XOR-path distance and minimum-total-weight check bases are computed at positive leaves. These invariants survive the relabelings. Numeric tie-breaking for degree, routed placement, and physical schedules does not, so no complete physical-design optimum is claimed. Independent exhaustive n7 replay yields 18 valid labeled ranks with one canonical representative; each saved minimum-edge witness is independently verified by APEDP.

| n | Largest min(dx,dz) in this domain | Min basis edges at that distance |
|---|---:|---:|
| 7 | 3 | 24 |
| 9 | 3 | 24 |
| 11 | 3 | 26 |
| 13 | 4 | 45 |

4,277 positive representative leaves have (dx,dz)=(4,4). None has both distances >=5. The discovered 13-data-qubit distance-4 witness was compiled and ideal replay passed, but the tested route uses 699 ECR and 25 sites and a 12-detector projected decoder is essentially at chance on the historical calibration. No claim of better hardware performance for that code. The n9 candidate also failed to improve R11. Both are retained as reproducible research binaries.

## Physical optimization and separate model improvement

Historical 127-site Sherbrooke snapshot; no connected QPU. Three route objectives, 18 x 60,000 placement proposals, explicit bridge verification, exact Clifford compression after barrier relaxation; newer candidate uses 228 ECR vs 237, 17 sites, ASAP 58.148 vs 68.174 microseconds. The X basis is worse on holdout, so do not replace the common X/Z R11 architecture. A separately frozen **Z-terminal-memory** candidate is admitted in the offline model only: all four profiles separate at simultaneous 95% confidence on a fresh 4 x 65,536 shots per arm. All four independently verified projected integer risk bounds improve. Overlap stress is a hypothetical added ZZ error on each executed ECR proportional to the fraction of ECR time overlapping disjoint adjacent couplers, under 1.25x drift; no real crosstalk fitting, no cross-gate correlated joint channel claim. Resource and model outcomes are in physical.json and confirm.json. Baseline and candidate posterior decoders are recalculated from their respective nominal channels; their decisions are frozen for stress.

MAG-GRAV's separate synthetic two-transmon exchange pulse search tested 1,722 proposals, 20 training/64 coherent holdout and 20 independent dissipative holdout scenarios, with full 16 matrix-unit trace-preserving channel simulation, 384-step matched-resolution comparison and 192-step convergence test. It improves all four coherent and all four dissipative holdout metrics against the R11 pulse. The pulse is an alternative exchange gate, not a physical ECR implementation, and is not included in the routed circuit error figures. No measured leakage, fabrication or cryogenic improvement.

Ten compressed QPY programs and native/decoded receipts are retained; QPY raw bytes and compressed bytes are separately hashed. R11 incumbent and all competition submissions are unchanged. Stage publication admits the research implementations and the bounded Z-memory and pulse candidates, not an actual device or universal logical architecture.

## Reproduce

Use the R11 pinned companions (MAG-GRAV R12 commit in the current repository pins) and r9 requirements; run from a scratch checkout with PYTHONPATH including r12, r11, and the companion import roots.

    g++ -std=c++20 -O3 -march=native css_orbits.cpp -o /tmp/css_orbits
    python run_orbits.py /tmp/r12-orbits /tmp/css_orbits 6
    R12_ORBITS=/tmp/r12-orbits python -m unittest -v test_r12
    python physical_search.py --out /tmp/physical.json --budget 60000
    python confirm.py
    python geometry_panel.py /tmp/r12-orbits/summary.json

The full raw checkpoint can be restored to /tmp/r12-orbits; rerun skips complete identity-matching prefixes. The compact CI test builds and runs the n7 prefixes, verifies all saved distance/edge witnesses and binary identities, and runs the control limit test. It does not rerun hundreds of millions of leaves or all physical Monte Carlo shots in hosted CI.

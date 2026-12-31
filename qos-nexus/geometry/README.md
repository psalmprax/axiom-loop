# AXIOM-NEXUS-QOS: finite Frobenius orbit indexed exact tensor chart

This workstream preserves the R4 saved R2 rank-two MPS tensor state, not the separate SCIENTIA phase-chain or GTC arithmetic. It replaces stored per-site template IDs and right transfer IDs with an exact recurring finite chart, while independently checking every physical site and producing identical full output bytes.

## Mathematics and actual cross-repository calls

The R2 state has a period-three repeated rank-two tensor block, with distinct first and final scalar boundary tensors. The position-address orbit of three classes is naturally realized by GF(8) Frobenius. GTC's real pinned omega_adelic normal-basis generator performs actual search over both degree-three irreducible binary polynomials and all 14 nonzero elements, admitting six normal bases. LOOP's actual NEXUS semantic normal-form adapter independently compares polynomial-coordinate Frobenius matrices and normal-coordinate cyclic rotations for all six, refusing all six reversed rotations. It verifies 384 exact dual-mask/action comparisons with the existing geometry helpers. Selected field modulus 13 (x^3+x^2+1), generator7, normal basis columns [7,2,4]. Address orbit in normal coordinates is (1,2,4); multiplication/amplitude coefficients remain in the original exact characteristic-zero cyclotomic ring. This is a genuine metadata chart transfer, not a claim that quantum amplitudes become GF(8).

The actual scoped partial-shtuka semilinear equations also verify a diagonal gauge B=diag(generator,1): C=B^-1 sigma(B), identity Frobenius monodromy after three steps, all64 coordinate pairs independently checked using GTC exact multiplication. This is finite metadata covariance, not a construction of absolute shtukas. GTC's separate exact modular phase certificate verifies local phase c XOR ab +4(ab+bc+pa) = c+5ab+6abc+4bc+4pa mod8, with a falsification control and independent truth evaluation of all16 Boolean local assignments.

The normal-basis address advances by actual cyclic rotation per physical site. The suffix right-environment label is 2 on class2, 1 on other interior classes, 0 at terminal boundaries. Native contraction checks every local right transition against that formula, accumulating exact scalar factors and checking global norm precisely. The same template chart and exact phase-state cut/conditional/amplitude transitions are reused. The output has no per-site state/right array, but every site is instantiated virtually and visited in actual chart dimension checks, norm, cut, amplitude and conditional measurement passes. Export generates complete raw state IDs in original physical order with a fixed 64KiB buffer. No extrapolation from small sample counts.

## Actual 10M matched result

| Metric | Frozen R2 | Frobenius orbit chart |
|---|---:|---:|
| Source logical gates |29,999,998|29,999,998|
| Max bond |2|2|
| Site-ID array bytes |10,000,000|0|
| Right-ID array bytes |10,000,001|0|
| Peak process RSS |31,719,424|2,490,368|
| Matched timed execution stages |1.1248409s|0.4651274s|
| Exact amplitudes site visits |30,000,000|30,000,000|
| Entangled contiguous cuts |9,999,999|9,999,999|
| Conditional measurement visits |10,000,000|10,000,000|
| Nonuniform conditionals |3,333,333|3,333,333|

Measured matched-stage speedup about2.42×, peak RSS reduction about92.15%. State compression uses constant-size finite charts and dense local transition lookups; exact global amplitude, norm and output checks all still run. The RSS figure is observed native process peak, not a universal bound; matched timing excludes source table compilation and independent replay, and excludes the separately recorded export stage on both sides. Logical uninterned tensor bytes remain2,559,999,744; no claim of reduced source Toffoli-like gates or improved minimum bond.

All 10M measurement bytes and 10M state-ID bytes are identical to the frozen R2 arrays. Three native 100k cases including fresh interference seed9 also exactly match. Independent analytic phase-conditional oracle regenerates all10,300,000 actual measurement bytes, compares all10,300,000 exact state-ID bytes to frozen known-good arrays, and rejects four native corruptions (wrong orbit, wrong width/mode, bad suffix recurrence).

## Reproduce

From this directory, with sibling pinned repos in qos-repo and qos-nexus/repos/axiom-gtc and frozen qos-r2 tensor artifacts:

    PYTHONDONTWRITEBYTECODE=1 python bridge.py
    g++ -O3 -std=c++17 orbit_stream.cpp -o orbit_stream
    ./orbit_stream ../../qos-r2/tensor/tables.txt 10000000 20261231155123 sample10m.bin all ../../qos-r2/tensor/layout.txt chart.txt >run10m.log
    ./orbit_stream ../../qos-r2/tensor/tables.txt 100000 20261231155123 sample100k.bin none ../../qos-r2/tensor/layout.txt chart.txt >run100k.log
    ./orbit_stream ../../qos-r2/tensor/tables.txt 100000 20261231155123 sample100k-single.bin single ../../qos-r2/tensor/layout.txt chart.txt >run100k-single.log
    ./orbit_stream ../../qos-r2/tensor/tables.txt 100000 9 sample100k-fresh.bin single ../../qos-r2/tensor/layout.txt chart.txt >run100k-fresh.log
    python verify.py
    python receipt.py

Use the exact source table hashes bound by the receipts. Source control only needs compact source/receipts/logs; raw data files and compiled binary are validation artifacts. Unstructured circuits, arbitrary physical noise and universal 10M simulation are not admitted.

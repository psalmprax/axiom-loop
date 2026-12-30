# R11: full native decoder integration, experimental
The finite, shtuka-inspired arithmetic geometry bridge was compiled into an actual whole decoder, not just a word-level demonstration. The original complete R39+ benchmark and R9 model are unchanged. Lower competition score is better.

## Complete native evidence (local simulator-core, not leaderboard)
| Candidate | Qubits | Static T-like | Literal instructions | 4,096 value/restoration errors | Exclusive phase errors | Score |
|---|---:|---:|---:|---:|---:|---:|
| R39+ | 900 |317207|163877475|0|0|762519716997.3185|
| R13 |889|334768|57372776|0|0|788449095741.254|
| R11 fixed b=1 |889|334768|58002356|27|0|1635304219039.1875|
| R11 retained selector |890|339697|60564604|27|0|1663317172645.7046|
| R11 literal parity-walk + retention |889|334742|56051850|0|0|788387763539.5077|

The separate bit-identically regenerated source R13 candidate integrates parity-walk across all 2,850 calls, 55,987,698 instructions and 334,742 T-like gates. Its matched 2,048-run and 192-case stress tests passed; the fresh run remains ~3.38% worse in score than R39+. The 4,096 standard test on the literal variant had zero value/exclusive phase errors, with identical known R13 stress failures. No universal correctness claim.

Fixed chart: every one of the 27 standard failures had forbidden root x=1 support. Complete native circuit reproduced the host conjugation on two fresh 290-lane panels, including errors. Retained-selector: the actual circuit compiled with a first-pivot nonzero flag and all 207 phase/inverse handoff assertions passed. Independent fresh 408-case panels each had 57 failing inputs vs R13 60, correcting 36 old failures and introducing 33 new ones. Expanded independent 546-case panels each had 345 union failures vs 153, 192 new, no old failures fixed; 105 forbidden selected inputs all failed, and 240/441 valid-domain inputs failed. Thus the selector is insufficient and the native branch is not equivalent to host even within the sampled valid domain. The 889 parked flag route was rejected: the pivot condition is not invariant under weighted shift (40 legal counterexamples). Width allocations at 889 also exceeded capacity in the actual nested arithmetic.

## Next architectural evidence
* Actual word-model: 408 legal views, 198 Hankel/cofactor identities, 48 terminal defect reconstructions. A conservative terminal guard uses 18 live bits.
* New U* amplitude geometry: 144 shift trials, including 50 zero roots; 120 regular recoveries exact, 24 earlier refusals, no last-only failure. Not yet a complete native realization.
* Actual scan mask: 7,343,424 exact checks; 3,072 signed component trials; classical loading 1,422,416 to 628,831 operations. Direct-delta optimization is not integrated in the full selector.
* Model: 22 actual archive records, 19,360 predictions reproduced; fresh 24 tasks R9=R10 3,696/5,280, but posterior NLL worsened. R9 remains incumbent. No new QEC or physical-quantum advantage claim.

## Reproducibility
The directories contain source, negative controls and receipts. See scope proofs. Reconstruct the raw artifacts named by external-artifacts.json (large circuits are delivered separately); run application/representation gates using the policy digest and the included test suites. Raw KMBs are deliberately not included in this archive. The gates verify evidence integrity and release policy; independent raw-run receipts establish the bounded results, not universal mathematical equivalence. R11 is a research release only. No competition submission altered.

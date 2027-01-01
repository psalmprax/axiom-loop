# R3 geometry: exact tree contraction and commuting dependency scheduling

R2's actual two SCIENTIA-X/GTC/LOOP/APEDP GF(4096) components used moving-row parity frames. Each rank-one term was realized by accumulating all required rows into a single pivot. R3 replaces this restricted star with a tree of row additions, retains intermediate parities, and uses an exact terminal-frame factorization. A tree with k contributors needs exactly k-1 CX operations to produce the requested parity. Internal rows can now change, providing useful intermediate parities for later terms. The compiler updates all subsequent parity-coordinate masks after every row addition and propagates the output bank with the inverse-dual orientation. The final row frames are restored to identity exactly.

Terminal restoration improves the previous Gaussian pivot handling: adding a row into an empty diagonal pivot is sufficient, rather than a full three-gate swap. The bounded solver also compares right-side (column) and left-side (row) elimination. If L A R = I, the physical restoration is left operations followed by reversed, transposed column gates (because R L A = I). A separate Python emitter independently reconstructs all frame walks and asserts every active parity and final restoration.

After candidate selection by locally measured gates/depth, a commuting scheduler removes identical CX pairs only if every intervening gate commutes, and computes a conservative noncommuting precedence DAG. The 96-schedule portfolio per candidate can change order only while respecting all these edges. For these positive-control XOR gates, gate A commutes with gate B when neither target appears among the other gate's controls. The exact Boolean ANF and independent APEDP verifier are run after this scheduling pass.

| Chart | R2 CX/depth | R3 terminal-only best | R3 tree best before scheduling | R3 final CX/depth | Q/CCX/scratch |
|---|---:|---:|---:|---:|---:|
| Frobenius 1 |365 / 139|365 / 139|341 / 113|**341 / 101**|36 / 42 / 0|
| Frobenius 11 |388 / 147|386 / 138|346 / 112|**346 / 90**|36 / 42 / 0|

Relative CX reduction against R2 6.58% / 10.82%; wire dependency depth 27.34% / 38.78%. Against R1 517/524 CX, 34.04% / 33.97% fewer CX. CCX and width remain unchanged. No commuting CX pair cancellations were needed for the final candidates; the second pass improves depth through scheduling. The first chart's terminal-only search did not improve R2. The second chart's alternative tree seed had 348 CX and depth 110, but the strict count-priority policy selected 346 CX and subsequent scheduling improved depth to90. There is no claim of global optimality.

## Validation

- Original R2 geometry study hash 3dda11180f00e3cb98a1772221a5c42a2a506da6f42a85bbce61ff6b3a27758e; evidence ID b64c4eb2747afe70abdf95a399f7ad871585578cee068fec119a430950d259e4. The small public fixture (SHA256 d220a5717ee7e76a9c67a76a005e3df3e5fcc58ca22766f045314aa9ff16c15a) contains both actual best payloads, not synthesized replacement tensors. The runner regenerates both actual SCIENTIA stage proposals, checks their term and tensor commitments, replays the baseline and validates every candidate through pinned independent APEDP FF verification.
- 2x120,000 terminal trial evaluations and 4x220,000 tree trial evaluations; total 1,120,000 actual candidate executions. No guarantee that individual proposals across seeds are disjoint or unique. Independent schedule search adds 192 evaluated permutations. No fictional trillion-agent count.
- Fresh random dirty-target/basis holdout: 2,192 triples per component (4,384 total), no mismatches. The panel generation seed differs from R2 and is not an input to optimization.
- All 771 individual gate deletions rejected by a literal Boolean ANF comparison, wrong output-dual orientation and phase-tamper controls rejected. Exact ANF characterizes each complete 36-bit basis permutation (2^36 computational basis assignments per circuit analytically, not individually sampled); linearity of the phase-free reversible gates gives corresponding coherent action.
- Native build and search cost roughly 125 seconds in four-worker local execution, not a measured runtime speedup. This bounded component experiment does not reduce Toffoli-like gates, create a complete 887Q decoder, establish competition-score improvement, or prove an absolute shtuka.

## Entry point

The existing R2 `geometry_upgrade.py` adapter remains required. Copy `geometry_r3.py`, `geometry_r3.cpp`, `tree_search.cpp`, and `geometry-r2-baseline.json` into `axiom_loop/nexus/`. Pass the same pinned companion repository mapping to `geometry_r3.run_study(repos)` as R2. This compiles both C++ sources into a temporary directory, runs the actual 6 search processes, and returns JSON results with pinned provenance and independent proof receipts. The optional CLI `--existing-plans` validates previously executed concrete plan and log files; those logs are not proof that the optimizer executed unless the caller has their actual execution provenance. The default CLI runs the complete portfolio. Smaller smoke budgets are allowed as diagnostics, not substitutes for the full result.

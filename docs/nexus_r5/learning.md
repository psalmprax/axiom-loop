# R5: actual frozen hybrid arithmetic inference, bounded memoization

R5 reuses the actual R40/R46 archived weights (22 arm records, 20 unique NPZ
files) and R4's exact inference / frozen R12b selector. Current AXIOM-GTC
eed94a2 executes the historical c56849f byte-identical source modules.
Each run independently reconstructs all 22 checkpoint kernels and replays
1,056 original heldout route/word identities, with numerical NLL tolerance;
archived kernel byte hashes can differ in local BLAS rounding and are always
reported separately. No retraining, physical-qubit or natural-language claim.

**Primary session-memo study**: 48 fresh tasks from two fixed new seeds, no
full-route signatures shared with prior R4 or older panels. Caches are
strictly scoped to kernel content identity, expression/style, evaluator mode,
original batch size and the expression's free input coordinates. They are
bounded to 32,768 retained posterior rows per model (2 MiB raw posterior
payload, not process-resident memory), with LRU eviction and quarantine if
overlapping recomputed rows differ. Partial batch misses preserve the original
arithmetic shape; exact R4 dependency and fallback semantics remain unchanged.
Independent tests check cache namespace isolation, duplicate-context conflicts,
model mutation refusal, eviction and explicit joint enumeration.

**Post-primary dense confirmation**: 24 more locked unseen tasks, not used
to fit or select any weights. Vectorized per-expression coordinate slot arrays
and original-batch einsum contraction paths allow computing only missing
unique fallback-tree rows, retaining the exact original independent-marginal
fallback semantics. Bounded allocated slot payload 2 MiB; validity arrays,
temporary recursion and Python metadata add memory. Both candidates preserve
original R4 route selection, entropy decisions and posterior values; neither is
promoted solely on structural work counts.

## Actual results

| Metric | Primary R4 comparator | R5 row memo |
|---|---:|---:|
| Fresh words | 10,560 | 10,560 |
| Correct words | 7,352 | 7,352 |
| Fallback tree node applications | 258,229 | 232,649 |
| Actual root invocations | 9,854 | 9,846 |
| Measured evaluation wall time (s) | 21.338 | 35.648 |

| Metric | Dense confirmation R4 comparator | R5 dense memo |
|---|---:|---:|
| Fresh words | 5,280 | 5,280 |
| Correct words | 3,759 | 3,759 |
| Actual fallback row evaluations | 812,316 | 702,724 |
| Actual root invocations | 4,659 | 4,621 |
| Measured evaluation wall time (s) | 11.208 | 19.808 |

Both experiments pass exact numerical checks: **zero route, gate, argmax and
posterior-byte discrepancies**; all 15,840 predictions preserved. Primary
fallback tree node applications decreased 9.91%; dense fallback row
evaluations decreased 13.49%. **Both are slower**, so no runtime promotion;
R4 remains the runtime default. The dense comparator includes row-count
instrumentation and a separate 44-case original R4 entrypoint consistency
check, so its timing is descriptive too. The full primary and dense receipts
contain actual matched R40/R46 coherent, classical, product and dephased group
outcomes. Product controls remain stronger than coherent controls in accuracy
across the reported arithmetic panels; no quantum superiority claim.

## Reproduction

Run each with the immutable GTC stage eed94a2 or historical c56849f,
and an AXIOM-LOOP checkout containing the exact R7–R12 archived evidence
(e.g. ef619728 or the current branch). The archive restoration paths are
separate sibling directories outside output deliverables.

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -m axiom_loop.nexus.learning_r5 --loop . --gtc /path/to/axiom-gtc --out /external/result
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -m axiom_loop.nexus.learning_r5_dense --loop . --gtc /path/to/axiom-gtc --out /external/dense-result
```

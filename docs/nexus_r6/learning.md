# R6 pure structural compilation for actual frozen hybrid inference

R5's row and dense posterior memoization reduced fallback work but increased
runtime. R6 intentionally retains **no cross-task posterior values**. It
caches only pure AST multiplication presence / expression-style keys and
NumPy's original shape-selected contraction path for the fallback tree's
two-latent contraction. The same operands, einsum operation, operand ordering
and contraction path are used; fixed-input and exact joint elimination are
unchanged. Existing within-case R4 caches remain. The pure metadata caches
are explicitly bounded and cleared before each benchmark session.

The model and route policies remain frozen: 22 actual R40/R46 archived arm
records (20 unique weights), exact weight identities, historical source
checks, original R9 route planner and R12b early gate; no new model training.
As in R4 and R5, local kernel byte hashes can differ in low bits with the
machine's BLAS implementation, so all 1,056 original heldout route/word
identities and original NLL are independently replayed. Each comparator and
candidate uses the same locally reproduced actual checkpoint.

## Matched performance protocol

- 48 fresh GL/SU tasks from two fixed seeds, excluding every complete prior
  AST route signature from R4, R5, dense confirmation, and earlier panels.
  The panel digest is locked before benchmarking. No prior outcome enters
  the new engine or policy selection.
- Full-grid symbolic checks verify each of the 12 candidate ASTs.
  Symbolic labels enter evaluation only, never inference.
- Two cold rounds per actual arm; baseline-first and candidate-first orders
  are reversed per arm on the second round. Both policies clear the shared
  graph compiler and all new structural metadata caches before execution.
  Each timed run includes class/method setup, actual arithmetic-kernel
  compilation, all proposal and heldout route work, and result aggregation.
- Common actual model/kernel reconstruction time is measured once per arm
  and charged to both policies in each round. The common archive setup is
  additionally charged to both full end-to-end totals. No posterior-cache
  priming or model weights altered.
- Baseline wrappers checked against the original R4 public entrypoint on
  two independent tasks per arm. Numerical predictions, selected route,
  gate, exact posteriors, and workload counts must match. Both rounds must
  produce identical prediction digests. Actual classical/product/dephased
  comparators are reported with the coherent model arms.
- A scoped runtime candidate requires a reproducible **at least 5% full
  end-to-end improvement in both cold rounds** (including common setup)
  and at least 16 of 22 arm records faster in each. Failing that criterion
  preserves the R4 runtime default. Even a passing local candidate is not
  automatically promoted to production.

Run:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -m axiom_loop.nexus.learning_r6 --loop . --gtc /path/to/axiom-gtc --out /external/result
```

Archive restores are separate sibling work directories, not deliverable
artifacts. Scope: bounded three-bit mathematical inference using actual frozen
hybrid checkpoints, not a general language model, quantum hardware advantage
or universal speed claim.

## Measured R6 result

The local predeclared runtime gate passed. All 10,560 intended fresh word
predictions (21,120 including the repeated round) preserved the original R4
route, gate, anchor and final posterior **byte-for-byte**, including identical
actual root calls, fallback tree operations and exact elimination step counts.
Each round had 7,782 correct words. This is a runtime-only improvement in
the same numerical computation.

| Metric | Round 0 R4 | Round 0 R6 | Round 1 R4 | Round 1 R6 |
|---|---:|---:|---:|---:|
| Full end-to-end including common archive/model setup (s) | 43.737 | 40.786 | 43.200 | 40.166 |
| Inference-only interval (s) | 27.549 | 24.642 | 26.993 | 23.987 |
| Root calls | 9,507 | 9,507 | 9,507 | 9,507 |
| Fallback tree node applications | 241,603 | 241,603 | 241,603 | 241,603 |

The full local end-to-end time decreased **6.75%** and **7.02%** in the two
cold order-balanced rounds, with 19/22 and 18/22 individual model arm records
faster. Six focused tests pass. No automatic production promotion: retain
the prior backend for hardware/workload configurations which do not repeat
this improvement. Candidate changes no model weights, confidence thresholds
or mathematical-answer accuracy. Matched classical/product/dephased
comparators are retained; product controls still have higher exact-word hits
than coherent controls on this bounded arithmetic panel.

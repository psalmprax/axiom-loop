# R4 actual hybrid arithmetic inference: exact dependency cuts

R4 evaluates the actual 22 frozen R40/R46 archived hybrid model arm records,
not newly trained surrogate models. The 20 unique NPZ-weight files match their
historical SHA-256 commitments byte-for-byte; the current AXIOM-GTC stage
revision eed94a2 carries all 82 historical imported Python source files
byte-for-byte as recorded in learning-r4-gtc-pins.json. Historical source and
archive identities, including the original R9 route planner and R12b frozen
amplitude-moment early gate, are independently verified. On this CPU the
locally computed kernels differ in low bits from the archived kernel hashes;
numerical replay checks all 1,056 original heldout cases for route-index,
word-argmax and NLL consistency. Both new policies use exactly the same local
reconstructed kernel. No model weight, planner weight, threshold or source
arithmetic semantics are changed.

The dependency-cut evaluator preserves stochastic marginals:
- disjoint latent ancestors permit ordinary independent contraction;
- an identical latent child consumed twice requires a diagonal copy contraction;
- shared ancestors otherwise require the original joint variable elimination;
- existing overflow fallback behavior is preserved rather than silently replaced.

A predeclared fresh panel of 24 GL/SU tasks (10 exact words per task) with a
locked digest and distinct AST route signatures from all prior panels is
constructed before scoring. Every 12-route exact polynomial identity is
independently checked over the corresponding full finite domain. The symbolic
truth is used only for evaluation. The archive regression combines 16 earlier
stress tasks with the 24 fresh tasks per model arm.

An initial trial demonstrated why floating-point equivalence alone is not
sufficient to promote an inference optimizer: one old stress route selection
changed at a numerical tie, even though final word outputs and aggregate NLLs
were unchanged. The corrective design therefore retains the original evaluator
for proposal-route scoring and its selected anchor/entropy gate, and permits
structural optimizations only on supplemental posterior routes. Reusing the
selected anchor cache also eliminates duplicate inference without altering
the gate. The original failed trial receipt is retained, no fresh panel
regenerated and no labels used to choose routes.

The measured scope-entry count is a descriptive structural workload diagnostic,
not CPU instruction count. Elimination steps and actual route invocations are
reported separately; timings use alternating evaluation order but are not a
general speed claim. This is bounded mathematical-word inference on archived
hybrid models, not new Transformer training, natural-language superiority,
physical qubits or demonstrated quantum computational advantage.

Reproduce with:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -m axiom_loop.nexus.learning_r4 --loop . --gtc /path/to/axiom-gtc --out /external/result
```
where the GTC checkout is exact stage eed94a2 or historical c56849f and all
immutable sources/checkpoints match. Artifact paths are outside the protected
module directory.

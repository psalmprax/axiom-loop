# R13 — scoped proof-gated algorithm challengers

R12 is immutable at benchmark commit `200e90e43196603f658963a3c506bfc2fd177baf`, source tree `dccdeee37c00ba9e27716017de5a1f65be326ef3`. Seven challengers run alongside seven original algorithms. Six disjoint implementation tracks (QFT and QPE share Fourier specialization), independent root holdout, native target replay. No original algorithm replaced and no physical quantum advantage claim.

## Native usage

`algo qft ...` and other original names retain R12 program behavior. `algo opt-qft ...`, `opt-qpe`, `opt-grover`, `opt-shor`, `opt-vqe`, `opt-qaoa`, `opt-hhl` select the new alternatives explicitly. `algo-example opt-qft /example.nqa`, then `run /example.nqa`, evaluates actual saved source. `algo-result PAGE` shows results; all fields on serial. Native source syntax `algorithm opt-qft 2 1 0 1` etc. The original 144-byte result ABI is preserved, kind 1–7 incumbents, kind 8–14 challengers. Optimized outputs preserve original field semantics; QFT/QPE gate counts still refer to the unchanged logical circuit, not the faster classical probe/FFT. VQE is approximate and can lose to R12: never treat every challenger as universally preferred. Any runtime refusal invalidates the last result.

| Algorithm | Main improvement | Matched specialist host evidence |
|---|---|---|
| QFT | Basis-input tensor character probe, no redundant full state | 27.05× warm; exhaustive 174,760 supported receipts exact. Cold process-inclusive advantage not established |
| QPE | Eigenstate counting-register factorization, inverse FFT and exact dyadic orthogonality | 4.03× nondyadic, 313.66× exact dyadic warm; 768 full distributions and 510 ties validated. Cold process startup dominates |
| Grover | Exact marked/unmarked permutation quotient and probability arithmetic | 5.35× median across105 matched timing panels; 3,473 exact cases; 64→2 active amplitudes; ideal oracle query count unchanged |
| Shor | Lossless modular residue-class grouping and shared coherent interference | 96,768→39,360 Fourier terms, warm1.777×; all54 admitted receipts retained, including order failures |
| VQE | Precompiled Pauli operator, coordinate harmonic interpolation, replayed proposals | 1q 218 wins/374 ties/0 losses; 2q 532 wins/139 ties/193 losses; 1q warm9.75×, 2q4.83×. R12 remains for losing cases |
| QAOA | Complement quotient and exact angle orbit coverage | 129→34 grid distribution evaluations, six-qubit mixer pair updates24,768→3,264, warm10.205×; all33,861 distinct graphs bit-identical |
| HHL | Exact coherent eigenphase XOR encoder/uncompute on initialized-clock subspace | 519→219 specified gate primitives across27 matrix families (57.80%), 162 receipts exact, 1.248× host acceleration, four wires unchanged |

HHL alone has a verified scoped logical circuit-model reduction. The counts are conservative unit-weight abstract primitives including equal reciprocal controls, not Toffoli/T-count, FT resource counts or hardware depth. HHL counterexample for nonzero-clock input documents why this is not full operator equivalence on arbitrary states. Other optimizations reduce classical simulator computation/storage (not physical quantum gate count). Real runtime measured at host Rust level, no acceleration promised for process startup, hardware, arbitrary inputs or compiled NQL on real QPU. VQE's solver budget and finite grid approximate the eigenproblem; retained regressions are deliberate. The complete specialist raw timings, prior VQE attempts, proofs and negative evidence are in the incremental Library backup; concise source/test receipts and reproducible scripts are versioned here. Existing GEOMETRY/quotient mathematics inspired the implementations; do not infer direct companion-repository invocations when not performed.

## Actual AXIOM-LOOP recursive campaign

`axiom_loop.nexusq.algorithm_portfolio` imports and directly uses existing `scientific_portfolio.dominates`, `lockdir`, `source_identity`, `sha` and `scientific_dispatch.atomic_json`, `digest`, `read_json`. It does not mutate code, change default runtime routes or claim unbounded recursive invention. Seven nonoverlapping fixed tracks, deterministic seeded fresh input panel, source/binary hash identity, sealed checkpoint, lock, bounded per-call budget; write each completed track atomically, resume only uncompleted tracks. A changed binary or stale/tampered checkpoint is refused. Exact receipt match is required for six challengers; independent reconstructed-state energy, normalization, eigvalsh comparison and bounded objective evaluations for VQE. Per-domain deterministic cost dimensions (not cross-domain ranking), empirical full ABI timing diagnostic only. If every measured dimension is at least as good and one strictly better, mark challenger preferred for that case; otherwise retain R12. Refused or semantically different challenger cannot promote. No automatic replacement of baseline source or native default.

Root holdouts: 1,271 cases (QFT219/QPE249/Grover256/Shor54/VQE252/QAOA79/HHL162); all semantic contracts verified,1,141 preferred,130 retained including25 VQE energy regressions; no universal superiority. First three tracks724 cases, resumed remaining four547, final invocation zero re-evaluations. Actual compiled freestanding native target softfloat archive independently linked to host C process replayed all2,542 receipts/33,050 semantic fields exact, metadata and padding preserved,14 hostile immutable-output refusals. Original R12 user image SHA unchanged. R12 old unified oracle932 cases/11,708 fields and 548 malformed controls still pass. Lock conflict, raw tamper, resealed semantic tamper, changed binary and candidate refusal controls pass. The native QEMU acceptance route executes both R12 and explicit R13 challengers through direct commands and saved source. Source tree, local target build, actual hosted artifact and CI are reported separately.

Host reproduction from checkout (Rust1.85.1, NumPy):
```
rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes research/nexus-os/v02/rust/algorithms.rs -o /tmp/libalgorithms.so
PYTHONPATH=$PWD python -m axiom_loop.nexusq.algorithm_portfolio --library /tmp/libalgorithms.so --workdir /tmp/r13-campaign --output /tmp/r13-first.json --max-tracks 3
PYTHONPATH=$PWD python -m axiom_loop.nexusq.algorithm_portfolio --library /tmp/libalgorithms.so --workdir /tmp/r13-campaign --output /tmp/r13-resume.json --max-tracks 4
PYTHONPATH=$PWD python research/nexus-os/v02/r13_algorithms/test_portfolio.py /tmp/libalgorithms.so /tmp/r13-validation.json
```

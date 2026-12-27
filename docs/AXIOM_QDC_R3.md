# AXIOM-QDC R3 — scalable certified quantum architecture discovery
27 December 2026 · exploratory research · no competition/stage promotion

R3 is a five-repository extension of R2. The compiler now accepts a mathematical specification without an input circuit (affine maps with phase polynomials, bounded rational-angle rotations, measurement instruments and graph codes) as well as native source circuits. It proposes multiple architectures, admits only independently replayable exact or explicitly error-bounded candidates, selects under resource objectives/caps, and exports OpenQASM 3. It is not a universal quantum algorithm inventor. The proposer and verifier are separate packages written during this research cycle; no cold human review or scientific preregistration is asserted.

## Ten workstreams

| ID | Implemented and tested | Remaining |
|---|---|---|
| R3.01 | Signed 2n Clifford tableau + exact quadratic path sum; affine phase modulo 8; ordered mixed segments; sufficient mixed Pauli-rotation pullback with exact Clifford residual | Complete scalable mixed Clifford+T/measurement equivalence generally is not solved |
| R3.02 | Source-free affine phase synthesis, bounded rational-angle synthesis and graph-code encoder synthesis, exact validation | High-level problem-to-algorithm beyond these mathematical families |
| R3.03 | Retained parity frame, rank-four parity-code search, local ZX color changes, full graph reduction/extraction, teleport reduction and phase-block optimization via optional PyZX; exact portfolio admission | Universal graph rewrites and global optimization on massive adaptive circuits |
| R3.04 | Branchwise signed Kraus-column HMR/reset proof, measurement-bit correction, restricted trace scheduling and forced-live certificates | General measurement-aware lifetime/layout transformation and KMB-compatible virtual measurement |
| R3.05 | Five actual complete-decoder peak windows analyzed with exact dependence-order receipts; twelve dirty borrow attempts rejected | 900Q remains; 889Q not achieved; no new complete circuit or official verification |
| R3.06 | Rational-angle Rz approximation by Clifford+T meet-in-middle, certified rational Frobenius upper bounds including scalar phase | Arbitrarily fine epsilon and generic multi-qubit approximate synthesis |
| R3.07 | Train-context policy versus strongest fixed policy with time-limited and equal-count controls | Genuine recursive self-improvement not established; training cost and observed timer overshoot matter |
| R3.08 | Autonomous graph/CWS description generation and signed encoder/distance checks | Novel inequivalent codes, scalable decoding and fault-tolerant syndrome extraction |
| R3.09 | Routing/circuit/factory co-design, independently checked abstract schedule and explicit surface-code-style resource model | Real logical-to-physical placement, error calibration and device execution |
| R3.10 | Actual Qiskit, TKET and PyZX execution on same 26 circuits with independent exact admission and shared gate basis | Representative blind large-scale benchmark and hardware timing comparisons |

## Exact scalable verification and source-free generation

6 Clifford experiments at 8, 16, 32, 64, 128 and 256 wires; up to 512 signed Pauli images plus exact scalar phase. Width/operation ceilings 256/50,000; path and polynomial work also capped. General mixed proof is sufficient only and fails closed on unresolved non-diagonal residuals.

| Panel | Cases | T/T† | CX | Native operations | Sum of depths |
|---|---:|---:|---:|---:|---:|
| Native source baseline | 26 | 537 | 1,052 | 2,185 | 528 |
| QDC selected | 26 | 128 | 428 | 933 | 315 |
| Direct mathematical-spec lowering | 14 | 1,208 | 31,644 | 33,043 | 8,174 |
| QDC source-free (8–128 wires) | 14 | 382 | 4,665 | 5,186 | 3,179 |

Widths unchanged. Source T improved 16/26; CX improved 7, worsened 3. Mixed-monomial family demonstrates risk of T-first objective: 104→62 T while CX 148→302 and summed depth 81→174; depth-capped **affine** comparison retains its aggregate result. Source-free comparison is against direct naive mathematical lowering, not an external compiler. Five shared structured cases account for all source-free T improvement; four unstructured maps retain T=92 and reduce CX 6,626→3,797. Panels are exploratory constructed families, not representative random quantum workloads.

## Actual external comparison (all 26 paired)

One common native gate basis; T includes T†; CX, operations and depth sums measured identically. Select best certified result by (T,CX,operations,depth) within configured strategies, not exact optimization or equal compilation time. Qiskit 2.6.3 levels 2/3 Clifford+T; pytket 2.18.6 CliffordSimp, FullPeephole, PauliSimp; PyZX 0.10.9 full reduction/extraction, teleport and phase-block optimization. Shared local native simplification. Scalar phase repaired only where exact equivalence can be proven, and corrected gate lists retained. Uncertified attempts excluded (26 TKET); all 26 cases have at least one certified output from each SDK.

| Compiler | T | CX | Gates | Summed depth |
|---|---:|---:|---:|---:|
| Qiskit | 473 | 768 | 1,591 | 409 |
| TKET | 473 | 695 | 2,854 | 668 |
| Internal QDC | 128 | 428 | 933 | 315 |
| PyZX | 122 | 324 | 872 | 266 |
| Certified portfolio of all four | 122 | 262 | 774 | 212 |

QDC wins/losses/ties versus Qiskit 12/12/2, TKET 19/7/0, PyZX 11/11/4. PyZX is stronger on aggregate; its whole-graph pass is available in the QDC optional whole-ZX entry point. The all-four portfolio above is the per-case best of recorded outputs, not the default CLI (which optionally compares internal with PyZX). No broad performance superiority or state-of-the-art claim.

## DQI 889Q investigation

Pinned full R11 decoder: 900 qubits (840 data + 60 scratch), 170,109,031 instructions. SHA-256 89c87e70e977f90065561ca4fa2fd68ba0e454b5c1bb81bc04c38a62c9da7177. Exact old lifetime table SHA-256 525cd0f28731e9308d0924a4c242f97ce0fdaf232c383e51fb6f8ab6f3c29803. At five actual peaks, 14 trace scheduling strategies per window were checked; per-wire and classical-bit order plus guard barriers retained. Longest sixth window (27.8M instructions) exceeds the 300k window limit. All five checked peaks remain 60 scratch, with a forced-live lower bound of 60 **within this restricted trace DAG**. Number of steps above 49 live reduced 5,441→5,364; 5,441→5,356; 3,794→3,741; 4,375→4,140; 4,375→4,143. This does not lower the full-circuit max. All twelve dirty borrowing attempts fail the independent value-restoration proof before any phase correction can justify admission. No local or full 889Q circuit emitted. Need an algebraic change of representation, nonlinear schedule rewrite or a new scratch-free computation at the forced peaks; simple topological scheduling is insufficient for these windows.

12 separate synthetic measurement-instrument cases: aggregate width 90→66, exactly matching outcome branch maps and relative phases. RANDOM is explicitly a runtime capability, not a KMB opcode. This does not establish a DQI implementation.

## Rotation, code and hardware evidence

Eight rational multiples of pi, three search depths each (5,7,8). Depth-8 certified operator-norm upper bounds range 0.004600222–0.015703492. Search is bounded and fails rather than asserting an unmet error tolerance. Rational target intervals bound pi using Machin's formula and alternating Taylor expansions; amplitudes and global phase retained.

12,288 graph-code trials (4,096 each at n=5,6,7), with 19, 12, 144 independently accepted descriptions of k=1, distance=3. Exact signed encoder subspace and logical Pauli action replayed. Different graph/word descriptions may encode equivalent codes; no novelty or advantage over known codes established.

Naive T-first hardware routing initially worsened the model cost on the line-one-factory profile (36,145,044→153,090,000 space-time units). Joint design then compared 5 logical designs × 4 route/layout variants × 6 modeled profiles, all checked for restored logical equivalence and valid graph schedule. The best routed **source** T22/CX137 becomes T7/CX7. 1-factory line cost 24,913,980→1,772,892 (92.88% lower modeled space-time); best choice uses proxy 4,356 physical qubits and 407 physical cycles. 2 factories: 38,262,952→2,757,832; 4 factories: 65,593,632→4,727,712; these values repeat for the ring profile because the selected routes and schedules have the same model metrics. Explicit assumed physical error 1,000 ppm, threshold 10,000 ppm, risk 100,000 ppb, abstract cycle durations/patch counts. This is a model, not an actual FT layout or hardware experiment.

## RSI experiment (negative result)

18 training cases; 24 disjoint generated evaluation cases. 35ms target process CPU per arm/case; no late candidate accepted; signal can arrive late. Strongest fixed policy learned from training vs context adaptive ordering. Fixed and adaptive both T=168 across test, all 24 ties. CX 754 vs 756; gate total 1,192 vs 1,190. Measured search CPU 864.212 vs 863.651ms, max overrun 2.106 vs 1.030ms; training cost 1,970.342ms not included in per-case search budget. Equal-attempt control: 192 each, T168/168, CX769/764, CPU141.324/130.919ms. No genuine equal-total-compute improvement demonstrated. These simulated families are not APEDP's protected holdout. No automatic policy adoption.

## Reproduce

Use the sibling repositories pinned in scripts/research-project-pins.txt, Python 3.12 and PYTHONPATH as in scripts/test_research_projects.sh. Optional external SDKs: install in an isolated environment with pip install -r requirements-qdc-external.txt. From AXIOM-LOOP:

```bash
python -m axiom_loop.research.omega_qdc_scalable docs/examples/qdc-r3-affine.json /tmp/affine-receipt.json --qasm /tmp/affine.qasm
python scripts/research/omega_qdc3_panels.py scalable /tmp/scalable.json
python scripts/research/omega_qdc3_panels.py external /tmp/external.json
python scripts/research/omega_qdc3_panels.py other /tmp/other.json
python scripts/research/omega_qdc3_budget.py /tmp/budget.json --budget-ms 35
python scripts/research/omega_qdc3_hardware.py /tmp/hardware.json
python scripts/research/omega_qdc3_replay.py docs/evidence
python scripts/research/omega_qdc3_dqi_screen.py /path/to/decoder.kmb /path/to/lifetimes.tsv 112457060 /tmp/dqi-screen.json
python scripts/research/omega_qdc3_dqi_reschedule.py /path/to/decoder.kmb /path/to/lifetimes.tsv /tmp/dqi-schedule.json 112457060 117696206 158618161 165090751 169386551 121870231
```

docs/evidence/qdc-r3-*.json.gz retains actual selected gate lists, exact certificates, raw panel outcomes and timing metadata. DQI requires the separately stored large KMB and lifetimes; their hashes and selected order witnesses are retained, not the large circuit itself. Replayer rechecks 512 recorded mathematical artifacts (not elapsed timings or the DQI trace windows; the latter were separately rerun from source). qdc-r3-summary.json binds raw evidence SHA-256 and local verification outcomes. The Lean 4.24 kernel ran all ten registered Omega files, including five local R3 identities, and rejected a deliberately false HMR mutation. These are local theorems, not a formalization of compiler Python. Existing APEDP governance signed-manifest/spec mismatch warning is unchanged; no trustee re-sign or production admission authorized. No stage merge, competition replacement, physical execution, or assertion of cold independent review.

## Local acceptance
- 18 focused R3 tests passed across the five repositories.
- 315 selected APEDP dynamic, native, documentation-integrity and regression tests passed (existing runtime and signed-manifest warnings remain).
- 187 cross-project tests passed against the **published exact companion pins**.
- 512 selected mathematical artifacts replayed, plus separate DQI trace reruns. Ten Omega Lean files passed and one deliberate false mutation failed.

Counts overlap; do not add them as independent tests. Hosted CI must still pass before promotion.

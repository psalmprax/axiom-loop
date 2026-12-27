# AXIOM-QDC R2 — exact unitary architecture discovery
2026-12-27; experimental; continuation of R1. All five repositories participate, while R1 Boolean/field contracts remain backward compatible. No active production route, frozen APEDP evidence, referee thresholds or competition submission changed.

## Implementation

- AXIOM-LOOP: `compile_architecture(spec, **options)` and `export_architecture(receipt)` in `axiom_loop/research/omega_qdc.py` dispatch by versioned schema. `omega_qdc_unitary.py` ranks independently certified candidates on T and CX count, width, gate count and depth, with explicit resource caps and a Pareto ledger. A feasible incumbent competes with new proposals; a failed check is not admitted.
- SCIENTIA-X: commuting Pauli cancellation, signed Clifford conjugation, and compatible axis-block discovery. Unlike local adjacent-gate cancellation, the frame transform exposes rotations hidden through intervening Clifford operations. It retains the required global phase.
- AXIOM-GTC: native H/S/SDG/T/TDG/X/Z/CX with explicit global eighth-root phases, phase-parity network updates, restricted relative-phase compute/diagonal/inverse (never isolated CCX replacement), native simplification, and exact QFT synthesis.
- APEDP: independently defined exact amplitudes in Z[w]/(w^4+1) / 2^e, w=exp(i*pi/4); compare every data-basis column with target and enforce clean ancillary restoration, full complex phase, native graph legality, resource counts and receipt digests. Equality on basis columns means equality on arbitrary superpositions of the declared clean-ancilla input subspace. This does not certify arbitrary initial scratch states. Four abstract identities are kernel-checked in OmegaQdcR2.lean; the concrete compiler and simulator are not formally verified in Lean. Separate implementation, same builder; no cold review.
- MAG-GRAV: line/ring/grid bidirectional abstract connectivity; placement and SWAP routing with restored initial layout. Every SWAP is three neighboring CX gates. No physical device or calibration claims.

## Public API and bounds

The new contract is `axiom.qdc.unitary/v1`: `mode: pauli` with `[Pauli word, k]` rotations applying eigenphase w^k to the -1 eigenspace (wire 0 is first character); `mode: qft` exact positive-sign QFT for 1–3 data qubits; or `mode: source` with a supported exact gate IR reference and declared width. R1 remains `axiom.qdc.problem/v1`. Unit tests exercise general source recovery and clean ancillary width shrinkage when simplified wires become unused. The unitary checker is limited to 6 data/7 total qubits, 2,048 operations, 96 problem-first rotations; frame extraction ≤256 Clifford gates and ≤128 T rotations. Larger or unsupported cases fail closed or retain native source; it is not universal problem-to-algorithm synthesis, approximate rotation synthesis, QASM import, pulse synthesis, or a full scalable equivalence checker. Global phase is checked exactly, not modulo phase. QASM exports include the receipt's initial layout and clean-ancilla contract externally; no external SDK execution was done.

```
python -m axiom_loop.research.omega_qdc_unitary docs/examples/qdc-unitary-problem.json receipt.json --topology line --qasm circuit.qasm
```

Run from the pinned five-project environment. Use `--objective cx,gates,t,depth,width` or `--bounds '{"width":4,"t":15}'` for alternative resource priorities. Example QASM, problem and full exact receipt are in `docs/examples/qdc-unitary*`.

## Exploratory results

Deterministic 43 unrestricted cases (12 shared compatible Pauli, 12 mixed Pauli, 8 intentionally redundant Clifford-source, 8 mixed random native source, 3 QFT), 9 same-line and 9 same-ring cases; 61 selected receipts rechecked after JSON roundtrip, 964 distinct ledger certifications (distinct within each compile, not across the whole panel). No invalid proposal observed on these constructed cases; adversarial tests separately reject altered phase, scratch, topology and receipt. The stronger local comparator is the cheapest certified per-candidate objective among textbook/individual/source lowering and disjoint-support simplification, with relative conjugation for source and matching routing options. It excludes the new joint Pauli/frame discovery and relative QFT design. Raw direct baseline also retained. Not benchmarked against external industrial compilers or blind datasets; panel expanded after initial experiments.

| Unrestricted, 43 cases | Raw direct | Local comparator | R2 selected | Improvement vs local |
|---|---:|---:|---:|---:|
| T | 287 | 187 | 133 | 28.88% |
| CX | 657 | 479 | 371 | 22.55% |
| Gates (includes explicit global phase operations) | 2351 | 1251 | 1063 | 15.03% |
| Dependency depth | 1659 | 934 | 765 | 18.09% |
| T-depth (dependency gate depth) | 234 | 155 | 113 | 27.10% |
| Sum of widths | 147 | 147 | 147 | unchanged |

Width unchanged in every unrestricted case. T count improved over the stronger local reference in 14 of 43 cases, CX in 16, gates in 17, depth in 20. T-first selection regressed CX and total gates on one case, depth on two vs local; that is a Pareto trade-off, not universally better. The source-Clifford family was entirely improved by local simplification (no additional T advantage from frame search), and mixed Pauli had no incremental T advantage. Largest incremental improvement came from compatible shared Pauli rotations. Case 39: local comparator / CX-first selection 6 T, 4 CX, 19 total gates; T-first 4 T, 10 CX, 28 total gates. Both exact. Resource counts are gate-level abstract proxies, not execution time or physical error rates.

| 9-case graph panel | Local T → R2 | Local CX → R2 | Local gates → R2 | Width sum |
|---|---:|---:|---:|---:|
| Line | 49 → 35 | 246 → 150 | 415 → 301 | 30 → 30 |
| Ring | 49 → 35 | 158 → 110 | 327 → 261 | 30 → 30 |

## Concrete QFT architecture

Three-qubit exact QFT with one clean ancillary wire, unrestricted: T 21→15; CX 19→13; total operations 47→35; depth 34→26; T-depth 13→10; width 4→4. The controlled-T gadget uses relative-phase compute/inverse instead of two exact Toffolis; the exact checker compares each of 8 columns to the independently defined Fourier matrix and enforces zero ancillary leakage. On a line the same selected design uses 15 T, 31 CX, 53 operations and depth 39 (baseline 21 T, 49 CX, 77 operations and depth 56). No optimality claim.

## DQI integration check

The 900-qubit complete R11 artifact (170,109,031 instructions, sha256 in receipt) was inspected at worst scratch witness gate 112,457,060. `omega_qdc_dirty_lifetime.py` performs actual KMB operand replay with two symbolic rails, arbitrary boundary and guard values, exact Boolean XOR/AND, and conservative interned opaque handles when expressions exceed budget. All 12 zero-ending lifetimes overlapping that witness stopped because equality at a measurement could not be established. This is a conservative failure to prove a rewrite, not a proof of dependence or architectural impossibility. No dirty borrowing admitted and no new smaller complete circuit produced. HMR-ending lifetimes outside this screen. The 889-qubit target and 99-Toffoli GF(2^24) target remain open; the competition decoder and submission are unchanged. No new official Google simulator run was performed in R2; prior verification limitations persist.

## Reproduction / evidence

`python scripts/research/omega_qdc_unitary_benchmark.py panel.json` reproduces the exploratory panel. `docs/evidence/qdc-r2-panel.json.gz` contains all selected full circuits and ledgers, with uncompressed digest and aggregate metrics in `qdc-r2-panel-summary.json`. `qdc-r2-objective-tradeoff.json` contains the two objective selections. `qdc-r2-dqi-dirty-screen.json` binds the actual KMB source and lifetime table hashes. `qdc-r2-lean.log` records all registered proof files; deliberately false signed-phase identity rejected in `qdc-r2-lean-negative.log`. The 15 focused tests cover all five projects, and APEDP's required dynamic regression passed 315/315 (185 warnings), and the pinned cross-repository suite passed 183/183. Local validation summaries are in `qdc-r2-local-validation.json`. No external cold review, no new competition record, no proof of general RSI, no real accelerator benchmarking. Next: scalable Clifford tableau/phase-polynomial and ZX verification, mid-circuit measurement equivalence with feed-forward, arbitrary-angle synthesis, and global logical-to-physical resource scheduling; actual DQI measurement-safe space/time redesign separately.

# AXIOM-Q / DQI R26 — adaptive affine quotient and quadratic tensor discovery

25 December 2026. **Research modules only; not a Kaggle submission.** Source:
pinned 900-qubit DQI GF(4096) decoder, SHA-256
`a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3`.

## Verified measurements

| Metric | R25 | R26 |
|---|---:|---:|
| Admitted nonoverlapping local windows, zero additional Toffoli | 39 | 241 |
| Grouped source peak steps covered (of 3,703,882) | 744,393 | 1,690,868 |
| Coverage | 20.10% | 45.65% |
| Minimum local reduced width | 875 | 852 |
| Complete decoder width | 900 | 900 |
| Round-trip Toffoli overhead across 55 non-admitted nonlinear encoders | 81,580 | 6,996 |

R26 compiled 202 previously uncovered nonoverlapping windows, covering
946,475 additional peak steps. The fixed-coordinate version has 2,620,280
compiled gate operations; adaptive pivot exchange reduces this to 1,293,107
(50.65% fewer, but 30.89% above the original 987,902 source operations).
Both preserve all 8,415 source Toffoli-like gates and add none in adapters.
The largest remaining source group, 238, has a selected interval
[163589291,163703720) of 114,429 source operations (114,420 grouped peak
steps), and 675 Toffolis. Adaptive compilation uses 889 local qubits and
115,383 operations with the same 675 Toffolis. Six windows use 852.
The encoders and decoders still act on the original 900-coordinate
interface, so this is not a physical whole-circuit liveness certificate.

A conservative rank-preserving affine abstraction carries zero equations
through X/CX/SWAP and nonlinear updates that preserve the equation rowspace.
The fixed basis compiler factors gates into parity transvections; the
adaptive compiler exchanges omitted pivots when needed to keep original
coordinates represented. R26 independently checked 150,678 nonlinear or
diagonal event certificates, 601,392 affine parity classes and 690,045
linear steps for the adaptive variants. Exact source KMB opcode/operand
matching, classical guard, phase and restoration checks passed. Both compiler
variants: 404 local variants, 77,568 actual-syndrome and 25,856 synthetic
legal-subspace window-shot instances. These are repeated window samples, not
full-circuit trials. These checks assume the conservatively derived entry
constraints, not arbitrary 900-qubit inputs. HMR and guarded value-changing
gates are excluded from these particular 202 intervals.

## Nonlinear mathematical discovery

Two of 55 prior expensive quadratic encoders were recognized as projections
of GF(4096) multiplication using relative matrix pencils and exact basis
products. Reusing the verified 42-term multiplier cuts each round-trip
encoder from 1,668 to 84 CCX. The other 53 use rank-minimal scalar
polarizations within the enumerated output-basis family, symplectic
factorization and shared parity-product merging. 104,955 scalar masks
examined across candidates. All 55 passed symbolic polynomial encoder
equality, restoration/phase checks and 192 actual + 64 synthetic samples
per window. Total overhead decreased 91.42%; these adapters are **not**
admitted to the zero-overhead plan. No global optimum claimed. A mixed-field
recognizer also passed ten synthetic hidden-basis GF(8) tests; the additional
real tensors did not match its field-isotopy criterion.

## Cost gate and remaining work

The selected zero-overhead plan leaves 2,013,014 grouped source peak steps
uncovered. Combining its intervals with the earlier R20 local core
intervals would cover 2,305,880 steps (62.25%) with 1,398,002 remaining;
this is a projected union, not an integrated circuit. Hypothetically, under
earlier R20 staged mean-Toffoli costs, the remaining mean-Toffoli budget at
888/889 qubits is about 2,521/1,793; the full set of nonlinear adapters
exceeds it. The exact nonoverlap budget selector excludes unverified
candidates and records conditional frontiers, not competition scores.
An exploratory terminal-A rank scheduling search inspected 116,404 distinct
rank states and attained 892 in its representation; it did not compile a
new core or prove a lower bound for all physical architectures.

716 KMB parts rendered with exact text round trips: 606 adaptive parts
and 110 improved nonlinear encoder/decoder parts (reusing the R25 reduced
windows). No whole decoder below 900 qubits, full official multi-salt
verification, new submission score, or new record is claimed. Preserve the
incumbent competition submission. Next: transport low-degree nonlinear
invariants through zero-affine-rank boundaries, optimize the remaining
nonlinear core and integrate a genuinely lower-width physical schedule
before re-running official end-to-end verification.

## Reproduction

Unpack at the quantum-lower-qubit level. Use the preceding R25 evidence
archive for prior checkpoint files and snapshots, restore the pinned source
at `r2/dqi-optimized.kmb` (not redistributed), and use the exact earlier
Kickmix build for binary rendering. The source verifier and official
benchmark data are not included. Install the repository modules in the
corresponding sibling stage snapshots, as shown under repo_modules, or use
the recorded stage commits. Use Python with assertions enabled and NumPy.

```bash
sha256sum r2/dqi-optimized.kmb
g++ -O3 -std=c++17 r26/fixed_screen.cpp -o r26/fixed_screen
r26/fixed_screen r2/dqi-optimized.kmb r26/uncovered-groups.tsv r26/frames/segments.tsv
# The selected interval manifest, frames, and snapshots are included.
python r26/regression.py
python r26/compile_fixed.py
python r26/verify_fixed.py
python r26/compile_adaptive.py
python r26/verify_adaptive.py
python r26/quadratic_gauges.py
# Set PYTHONPATH to the pinned Kickmix; use compatible Python interpreter.
python3.13 r26/render_best.py
python r26/admission.py
# Replay terminal scheduling from the included rank model:
python r26/A_schedule_search.py
```

Source snapshot reproduction: compile r25/checkpoint_snapshot.cpp and run
the resulting executable with the source KMB, r19/sample-SEED.bin,
r26/snapshots/SEED, r26/cuts.txt, and SEED for 4813, 91241 and 145721.
The optional A rank-model generation also uses earlier R20/R19/R6 files.
The archive is an evidence supplement, not a fully self-contained source
distribution or competition ZIP.

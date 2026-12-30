# GF64 inverse-graph relation synthesis

Frozen field polynomial `0x43`, all inverse graph includes zero. A 7-equation chart derived from complete 29-dimensional quadratic vanishing space was checked exactly. The baseline 12 equations and exact linear-combined 8-equation reduction are evaluated as controls.

Reproduce from this directory using Python 3.13: `python synth.py && python structured_seven.py && python conventional.py && python native_gates.py && python solver.py && python charts.py && python chart_native.py && python dynamic_charts.py && python dynamic_native.py`.

1. `synth.py` exact subset DP over all 4096 coordinate subsets minimizes fixed-coordinate pivot factorization cost, combines parities and output masks, and checks all 4096 pairs. It is not a global tensor-rank proof.
2. `structured_seven.py` enumerates 10795 two-dimensional kernels in the 8-bit residual chart and exactly solves linear consistency for the seventh quadratic equation. Two charts work and best exact 34-product fixed-coordinate synthesis selected.
3. `conventional.py` constructs independent GF64 tower (`GF8`, three 6-product subfield multiplications), and proves 18-product multiplication and `xy=1 or (x=y=0)` graph acceptance.
4. `native_gates.py` emits actual X/CX/CCX primitive gate sequences for clean target flag XOR, including every compute, fanout, equality check, and uncompute gate. Bit-parallel exact reversible replay on all 4096 input pairs with both initial target flag values proves input restoration, flag and clean scratch. No claim of external simulator or device test: simulator here is exact bit truth-vector replay of explicit gate lists, all gates phase-free.
5. `solver.py` specializes equations to known x or known y and performs exact linear elimination followed by nonlinear candidate checks.
6. `charts.py` screens 485 coordinate charts, optimizes 24 exact DP cases, then proves a 32-product chart. `chart_native.py` emits and replays its gate list with actual basis conversion cost.
7. `dynamic_charts.py` scores 1,308,480 projective directions over 160 runs using random complements, then exact DP obtains 31 products. `dynamic_native.py` proves complete 73-CCX flag circuit.

| Method | Syndrome CCX | Complete flag CCX | CX | Width | exact errors / 8192 |
|---|---:|---:|---:|---:|---:|
| Dense 7 | 46 | 103 | 756 | 25 | 0 |
| Structured 7 | 34 | 79 | 502 | 25 | 0 |
| Fixed basis chart | 32 | 75 | 558 | 25 | 0 |
| Dynamic basis chart | 31 | 73 | 568 | 25 | 0 |
| Residual 8 | 34 | 81 | 502 | 27 | 0 |
| Residual 12 | 36 | 93 | 472 | 35 | 0 |
| Conventional product check | 18 product only | 66 | 428 | 23 | 0 |

Unit-only conventional flag (excluding x=y=0):45 CCX. In-place inverse (20 T-like gates, consuming ABIs) is not a like-for-like clean flag.

Structured 7 reduces exact forward Gaussian row XORs 1514 (original12)→358, plus103 evaluations of seventh nonlinear relation; compressed8 needs670 XORs and no nonlinear checks. Reverse 1484→368, plus103 nonlinear checks. No wall-clock speed claim.

This demonstrates chart compression and joint synthesis gains, but conventional product verification still dominates complete gate-count and width in the tested gate family. Negative controls mutate real flag ladder and basis gates; omitted zero case fails exactly two of8192 input/flag states.

# R12 affine-flat root-of-unity cancellation

This is a new bounded phase-compilation research pass beyond the R11
hybrid portfolio. It derives exact finite-geometry identities rather
than adding another numerical coordinate label. No papers or external
data were used during this investigation. The underlying algebra is
not claimed novel in the literature.

## First-principles identity

For a binary parity mask v in GF(2)^n and basis input x, define
l_v(x) = (v·x mod 2), and phase exp(i*pi*l_v(x)/4) = ζ8^l_v(x).
On an affine d-flat F = a + span(b1,...,bd), the restriction of the
linear functional v→l_v(x) is either constant, or balanced. Therefore
the sum of l_v(x) over F is exactly 0, 2^d, or 2^(d-1). For d=2,3,4,

    2^(4-d) * sum_{v in F} l_v(x) = 0 modulo 8.

Equivalently, the product of those corresponding weighted eighth-root
phases is exactly one on **every** basis vector. The zero parity mask,
if present, contributes zero and needs no gate. Any multiple of this
flat relation may be added to existing phase coefficients mod8.
This creates an algebraic gauge freedom in parity representation.

The connection is between finite affine geometry, additive character
restrictions and exact cyclotomic phase arithmetic. It is an exact
reversible circuit identity, not a numerological correlation, proof
about arbitrary arithmetic varieties, or a Riemann hypothesis claim.
It specifically extends R6's independent odd parity moment recovery
by exploiting *dependent* parity supports.

## Search and compiler

Input is an exact small Z8 phase table (up to 8 wires) or a sparse
weighted Boolean polynomial (up to 128 wires). The existing R11
incumbent circuit remains the default fallback. Weighted degree
hierarchy: arbitrary linear, even quadratic, cubic coefficient4.
Outside that hierarchy do not assume a linear parity representation;
preserve the certified existing incumbent.

Two starting representations:
1. Canonical parity polynomial extracted from weighted Möbius
   coefficients using finite alternating subset identities.
2. Actual parity expression recovered from R11's emitted linear-chart
   circuit: track wire-coordinate XOR masks; P8 contributes that parity;
   CZ/CCZ expand via the exact two-/three-variable parity identities.
   Nonlinear map gates reject this representation, not the unitary.

For n≤6, generate all affine d-flats for d=2..4 by iterative GF2
subspace closure, then enumerate cosets. A bounded scoring budget
prioritizes flats intersecting the current support. For larger widths,
sample support-neighbor flats from independent XOR directions; include
deterministic triple completion for small supports. No 2^n table at
large width. Search applies exact flat null relations with coefficients
allowed by d. Retain intermediate improved representations under two
transparent additive proxies (independent parity gate cost and odd
coefficient/T count). The proxy is not the final resource authority:
each retained representation is independently compiled into actual
independent or shared CNOT/P8 parity circuits, with coordinate
restoration, then scored using the R11 native/depth/T/entangler/ancilla
metrics.

Every intermediate phase representation accepted for routing is checked
by exact symbolic weighted polynomial reconstruction against source.
Each emitted candidate is verified by complete basis replay for small
width, or R6 full symbolic coefficient and coordinate-restoration
verification at large width. Output is never accepted just because a
flat scored well. The tested search cap is four improving steps and
2500 scored/sampled flats per step, objective native count; this is a
bounded greedy search, not an optimal parity synthesis algorithm.

Native gate count is primary; T/entangler/depth/ancilla metrics are
also reported. A T-primary objective is available. If downstream all-
resource non-regression is required, use the optional incumbent guard
in the CLI; it checks actual incumbent cost and retains the exact R11
circuit on any regressing metric. This guard does not re-search for
other possible Pareto candidates.

## Archived and fresh results

103 cases: all 88 R11 recorded cases and 15 fresh dependent hidden
parity sources with more supplied generating masks than wire count.
Fresh generators are used only to create source phases; mask lists
are not supplied to blind optimization. The R11 compiler runs first
on each fresh source. 79 cases admit the weighted hierarchy and 24
retain incumbent outside it. All 1018 newly generated circuit
candidates are exactly certified (88,128 independent small-basis
certificate checks and eight exact large symbolic certificates).
The full run took 97.5 s on the measured host.

| Family | R11 native | R12 native | R11 T proxy | R12 T proxy | R11 entangler | R12 entangler |
|---|---:|---:|---:|---:|---:|---:|
| Actual R5, 45 | 591 | 565 | 632 | 594 | 755 | 705 |
| Actual R6 small, 2 | 45 | 45 | 9 | 9 | 36 | 36 |
| Actual R6 32–128 wires, 4 | 4256 | 4256 | 96 | 96 | 4160 | 4160 |
| Fresh dependent parity, 15 | 493 | 484 | 507 | 403 | 604 | 539 |
| Fresh mixed sandwich, 12 | 128 | 128 | 319 | 313 | 294 | 288 |
| Fresh reversible sandwich, 12 | 294 | 294 | 1100 | 1100 | 963 | 961 |

Actual R5: 5 strict native wins plus one same-count resource improvement.
Fresh dependent: 3 strict wins; T proxy falls 20.5% in aggregate. The
large R6 independent moment representations remain unchanged. Across
all 103 cases including outside-hierarchy residue/cube controls, actual
gate count 11058→11023 (0.32% reduction), T32306→32158 and
entangler31904→31781. This avoids inflating the selected structured
subset's gains into a universal compiler advantage.

Concrete improved actual cases:
- r5-15: 16→16 gates, depth13 unchanged, T32→4, entangler32→10.
- r5-21: 21→18 gates, depth16→12, T13→7, entangler18→11.
- r5-36: 40→35 gates, depth25→19, T6 unchanged, entangler32→25.
- r5-39: 42→32 gates, depth28→27, T6 unchanged, entangler32→24.
- r5-42: 41→34 gates, depth26→25, T6 unchanged, entangler30→24.

Negative resource tradeoffs:
- r5-33: 25→24 native, but depth14→18.
- fresh dependent6: 28→27, T28→5, but depth18→23.
- fresh dependent8: 61→55, T94→13, but depth34→36.
All-resource guard retains those incumbents. Guarded actual R5:
591→566 gates, T632→598, entangler755→705. Guarded fresh dependent:
493→491, T507 unchanged, entangler604→603. Thus the large fresh T
reductions are not free depth improvements.

Four deliberately constructed redundant flat-expression controls
test exact relation cancellation (not blind architecture discovery):
shared route gates 24→12, 34→14, 16→8, 7→3. All symbolic coefficients
remain exact. These positive controls are kept separate from the
actual and fresh blinded results.

Independently replay all eleven changed emitted circuits through
exact R4 complex-ring amplitudes: 848/848 raw coefficient comparisons
match including global phase. Five focused tests pass: exhaustive
small-flat character relation, constructed cancellation, random
64-wire symbolic affine identities, outside-hierarchy fallback and
weighted exact candidate.

## Reproduction

Standalone directory includes byte-for-byte pinned R4/R5/R6/R8/R10/R11
dependencies and exact archived R11/R6 receipts. No absolute paths,
prior worktree or network required.

    PYTHONPATH=deps:. python -m unittest -v test_flat_phase.py
    PYTHONPATH=deps:. python benchmark.py fixtures receipt.json
    PYTHONPATH=deps:. python guard_and_replay.py fixtures receipt.json guard-receipt.json
    PYTHONPATH=deps:. python flat_cli.py cli-input.json --output cli-output.json

The CLI example includes a real improved R5 circuit with exact
certificate. Source SHA256:
c4c24c0faefd82276ac937a36060fc98de5ace54e1388d074e5fe9bad913b415.
Receipt SHA256:
4508b2b20107bfd8d61ca6623e7f55c261a652da0dab0357a676d69a96b2058f.
The manifest pins complete replay dependencies and artifacts.

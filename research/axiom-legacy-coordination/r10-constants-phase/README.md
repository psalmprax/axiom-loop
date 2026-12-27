# R10 exact mathematical constant-coordinate experiments

This extends the R8 prime study to parity, binary powers, Mersenne
prefixes, Fibonacci, exponential powers, triangular numbers, and exact
2-adic odd-unit exponent/logarithm coordinates. The question is whether
these structures make actual quantum phase circuits cheaper after
**charging the coordinate map and its inverse**. No floating-point
digit numerology or external papers were used.

## Exact coordinate constructions

For n=3..8, fixed linear charts:
- powers of two: ordinary binary basis (identity).
- odd/even wire ordering: a real wire permutation.
- Mersenne: row j is 2^(j+1)-1, prefix XOR. It admits a simple n-1 CNOT
  chain; use the cheaper of triangular and general Gaussian restore.
- Fibonacci, power3 and triangular: row j has diagonal bit j and the
  lower j bits of the corresponding integer sequence. The explicit
  triangular embedding guarantees invertibility.
- Four random triangular controls for each sequence use exactly
  matched per-row bit weights. Mersenne rows use every lower bit, so
  their weight controls are necessarily identical, not independent
  evidence of superiority.

Nonlinear maps preserve the power-of-two valuation of x. Write
x=2^v u with u odd, m=n-v. Apply u→u^k mod 2^m for odd k=3,5,7;
odd exponent is invertible on the finite odd-unit group. Another chart
writes odd u as ±5^j mod 2^m for m≥2, and maps the exact sign/log index
back into that valuation stratum. The m=1 and zero cases are explicit.
Four shuffled valuation-preserving bijections serve as matched controls.
This is small finite modular arithmetic, not a cryptanalysis task or
claim about arbitrary discrete logarithm efficiency.

Unlike R8, **nonlinear permutations are not left free**. Each actual
basis permutation is synthesized by cycle decomposition and Gray-path
basis transpositions. An edge transposition is a multi-controlled X:
negative controls use X gates; conjunctions use explicit CCX on clean
ancillas; uncompute restores all ancillas. The exact circuit and its
reverse are verified for every basis input, including ancilla cleanup.
Both are charged in native gate count, depth, and transparent CCX/CCZ
cost proxies. This is a generic exact baseline, not a globally minimal
permutation compiler.

Arbitrary Z8 ANF phase polynomials are compiled by actual
compute-conjunction/P8/uncompute circuits. Admitted weighted R5 phase
terms use direct P8/CZ/CCZ and controlled-S parity lowerings. Every
transformed phase circuit is evaluated on all basis states with its
explicit global phase and clean ancillas; the separately verified
mapping/phase/inverse composition is exact. The phase chart may
introduce clean ancillas, explicitly counted. Logical native CCX/CCZ
count as one macro gate, T proxy7 and entangler proxy6; these are not
physical hardware timings.

## Actual R5/R6 small phase circuits

101 cases total: 45 actual R5 and two small R6 phase sources, 24
mathematical functions, 24 shuffled histogram-matched controls, and
six explicitly chart-aligned controls. 258,000 exact phase-basis
checks plus 30,240 forward/inverse mapping checks. Every emitted
circuit is exact on its input basis with ancilla cleanup.

The 47 actual sources' previously optimized R5/R6 native gate sum is
683. Identity direct ANF uses 1351.

| Chart | Median ANF support / identity | Net gates sum (map+inverse included) | Strict wins vs direct | Wins vs actual incumbent |
|---|---:|---:|---:|---:|
| Identity | 1.000 | 1351 | 0/47 | 0 |
| Odd/even wire order | 1.000 | 2041 | 0/47 | 0 |
| Mersenne | 1.231 | 1734 | 9/47 | 0 |
| Fibonacci | 1.173 | 1842 | 10/47 | 0 |
| Exponential3 | 1.105 | 1926 | 7/47 | 0 |
| Triangular | 1.294 | 2114 | 6/47 | 0 |
| Odd power3 | 1.833 | 96274 | 0/47 | 0 |
| Odd power5 | 1.481 | 60676 | 0/47 | 0 |
| Odd power7 | 1.957 | 74564 | 0/47 | 0 |
| Exact odd-unit log5 | 1.700 | 128512 | 1/47 | 1/47 |

Matched triangular random mean net gate sums: Mersenne 1734 (identical
by construction), Fibonacci 1836.75, exponential3 1961, triangular
2099.75. Nonlinear valuation-random control mean sum 267912.25.
No linear chart beats an actual optimized incumbent. The nonlinear
charts typically add huge reversible mapping overhead even when the
symbolic support shrinks.

One actual R5 three-wire hidden-parity case (r5-3) is a narrow positive:
log5 is a single CCX coordinate gate at that width, and native gate
count falls 11→8, depth 8→6, no added ancillas. **T proxy rises 10→14
and entangler proxy 10→15**. A valuation-matched random chart also
reduces native gates 11→10 (T14, entangler13). This is a genuine
native-gate candidate, not an all-resource win or evidence that log5
is globally special. Actual gate list and independent R4 exact-ring
replay are included in examples.json.

## Mathematical function tasks: stronger direct controls

Functions: odd/even, population parity, valuation mod8, power-of-two
indicator, Fibonacci indicator, odd-unit exponent log5, modular cube
(mod8), and popcount mod8 at n4/6/8. Shuffled histogram controls use
identical output distributions. A matrix of chart results by family and
width is preserved.

The Mersenne chart reduces population parity from direct ANF 38/101/204
gates to 7/11/15 at n4/6/8. However a strong semantic XOR-compute/P8/
uncompute control achieves the exact same 7/11/15. This rediscovered
identity is useful but not novel superiority. To prevent a misleading
ANF-only claim, we also compile an explicit marked-basis phase oracle
for every task (choose modal global offset, mark remaining basis
states) and exact direct valuation circuit. All 54 non-actual source
controls are independently replayed on 12,768 basis cases.

| Task / width | Direct ANF | Stronger direct control | Best chart | Interpretation |
|---|---:|---:|---:|---|
| Population parity 8 | 204 | 15 | 15 | semantic parity tie |
| Valuation mod8 8 | 1776 | 119 | 1776 | direct prefix valuation wins |
| Power2 indicator 4 | 61 | 52 | 23 (Mersenne) | bounded positive, ancillas3→2 |
| Power2 indicator 6 | 351 | 126 | 127 (Mersenne) | marked state wins |
| Power2 indicator 8 | 1834 | 232 | 663 (Mersenne) | marked state wins |
| Fibonacci indicator 4 | 44 | 44 | 30 (triangular) | bounded positive |
| Fibonacci indicator 6 | 263 | 167 | 172 (Mersenne) | marked state wins |
| Fibonacci indicator 8 | 1205 | 310 | 689 (random weight control) | marked state wins |
| Odd exponent log5 4 | 17 | 17 | 15 (random weight control) | not a constants-specific gain |
| Odd exponent log5 8 | 18 | 18 | 18 (identity) | no chart gain |

Power2 n4 Mersenne also reduces depth35→23, T172→89, entangler144→78
against the stronger marked-state baseline. Fibonacci n4 triangular
reduces depth37→25, T180→116, entangler148→104 against direct ANF.
The small positive cases are not generalized to larger widths; larger
matched tasks reverse the result. Odd/even, popcount and modular
cube prefer ordinary binary coordinates. The deliberately chart-aligned
families are labelled positive controls, not blind evidence.

## Actual large R6 diagnostic

Use known feature masks from each recorded exact R6 circuit, transform
them by explicit inverse linear charts and recompile them through R6
independent/shared parity strategies. This is a generator-known
diagnostic, not a second feature-discovery algorithm. 2,016 exact parity
equalities; no dense large truth table. All forward/inverse CNOTs charged.

| Width/rank | Actual R6 | Mersenne | Fibonacci | Exponential3 | Triangular |
|---|---:|---:|---:|---:|---:|
| 32/12 | 206 | 296 | 614 | 708 | 453 |
| 64/20 | 621 | 842 | 2242 | 2713 | 1237 |
| 128/24 | 1469 | 1905 | 7397 | 10015 | 2858 |
| 128/40 | 1960 | 2967 | 8127 | 10617 | 3492 |

No sequence beats the existing R6 route. Mersenne costs least but
still loses. These exact large cases support preserving existing
algebraic moment discovery rather than forcing constants charts.

## Interpretation

A constant may be a useful coordinate proposal for a function
mathematically aligned with it. The strongest wins are task-specific
binary parity and small indicator circuits, not a universal advantage
of mathematical constants. Test a new chart using actual native gates,
auxiliary width, depth and T/entangler proxies, and fall back to the
incumbent if any required acceptance metric regresses. No Riemann
hypothesis, general mathematical discovery claim, physical quantum
speedup or universally superior coordinate system follows.

## Standalone reproduction

Exact SCI R5/R6/R4 source modules and prior R8 utility source are included
in deps/; exact fixture receipts are in fixtures/. No absolute paths,
network or prior worktree required. Run from this directory:

    PYTHONPATH=deps:. python -m unittest -v test_constants_phase.py
    PYTHONPATH=deps:. python constants_phase.py fixtures receipt.json
    PYTHONPATH=deps:. python large_constants.py fixtures large-receipt.json
    PYTHONPATH=deps:. python semantic_baselines.py receipt.json semantic-receipt.json
    PYTHONPATH=deps:. python examples.py

Four focused tests pass. Explicit selected gate examples independently
verified 296 raw R4 complex-ring amplitudes including clean ancillas
and global phase. All dependencies are copied byte-for-byte from pinned
source; a manifest provides checksums. The full small benchmark took
117.5 s on the measured host. Other timings are machine-dependent.

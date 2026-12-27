# R8 controlled prime coordinate experiment

Question: does replacing ordinary binary coordinate numbering by prime-based
numbering expose algebraic structure that makes exact circuit synthesis
cheaper? This experiment deliberately tests mechanisms, not numerical
coincidences or a claim about the Riemann hypothesis.

## Methods and controls

For n=3..8, construct fixed invertible binary coordinate charts from the
first independent prime bitmasks, reducing modulo 2^n only for bit width.
Compare identity, Gray code and eight random bases with the **same row
weights** as the prime chart, plus eight random linear charts generated
using the same number of reversible row-XOR steps as the prime chart's
elimination network. A second nonlinear coordinate map assigns each x
the rank of its corresponding prime p_x sorted by (p_x mod 2^n,p_x).
This is a bijection even when residues collide; compare eight random
bijections of exactly the same domain. Also compare multiplication by an
odd prime close to sqrt(2^n) modulo 2^n with odd multipliers having the same
binary popcount (some may themselves be primes). Every mapping is
invertible; no target values are used to choose it.

For each source phase f(x), compute f'(y)=f(pi^-1(y)) and the complete Z8
Boolean Möbius polynomial. Independently reconstruct every source basis
phase using the mapped polynomial. Count nonconstant terms, degree and
admission to SCI R5's weighted diagonal phase hierarchy (linear arbitrary,
quadratic even, cubic coefficient4, all higher terms zero).

**Do not count a nonlinear coordinate permutation as free.** All linear
charts are emitted as actual CNOT row operations with inverse, evaluated
on every basis index, and their native wrapped circuit gate counts include
both forward and inverse overhead. Full emitted phase circuits use the
R5 exhaustive basis certificate. For nonlinear maps we report only
representation sparsity, hierarchy admission and permutation transposition
lower bound; no net quantum gate improvement is claimed because an
equivalent physical reversible coordinate network is not synthesized.

Sources are the recorded 45 R5 phase fixtures and two R6 small hidden
phase fixtures, plus 18 prime/nonprime truth-table tasks at widths 4,6,8
(primality indicator vs equal-cardinality random set; prime cumulative
count mod8 vs random cumulative count; prime vs nearby odd composite
residue indicators). Six deliberately constructed positive controls are
simple phases in either the prime chart or an independent random
weight-matched chart. These are explicit chart-aligned controls, not
evidence of discovery on unrelated inputs.

## Results: 71 cases, 185,696 exact basis reconstructions

47 actual R5/R6 phase sources. Each of the two random linear families
has 376 evaluations (8 repetitions per source). The incumbent aggregate
gate count is **683**, from the actual R5/R6 optimized circuits.

| Coordinates | Median ANF support / identity | Strict support wins | Weighted phase admitted | Native gate aggregate (mean over random reps) | Wins vs actual incumbent |
|---|---:|---:|---:|---:|---:|
| Identity direct | 1.000 | 0/47 | 47/47 | 1351 | 0 |
| Gray | 1.385 | 15/47 | 47/47 | 2544 | 0 |
| Prime bitmask basis | 1.148 | 15/47 | 47/47 | 2255 | 0 |
| Random weight-matched linear | 1.250 | 103/376 | 376/376 | 2882.88 | 0 |
| Random equal-step linear | 1.186 | 122/376 | 376/376 | 2544.25 | 0 |

Prime chart is less costly than these random linear controls in aggregate,
but **67% more gates than identity direct** and **3.30x** the already
discovered incumbent. It strictly beats direct on only two of 47
sources, and beats the actual optimized incumbent on none. The prime
bitmask chart is therefore not a useful general compiler replacement.

The nonlinear prime-residue rank map expands median ANF support 2.522x,
only 6/47 phases remain in the weighted hierarchy. Random permutation
control 2.500x and 48/376 admission (same 12.77% fraction).
Prime odd multiplication expands median support 2.000x, 11/47 admitted;
matched odd multipliers 2.205x, 47/212 admitted. These remain
representation observations only; coordinate overhead would have to be
charged for a circuit claim.

Prime-specific tasks show a narrow arithmetic alignment:
prime odd multiplication reduces median ANF support to 0.761x identity,
6/9 strict wins. The prime indicator shrinks 7→6,36→25,163→124 terms;
the prime residue indicator shrinks 15→7,55→30,242→125 terms.
However prime cumulative count **worsens** at every width
(10→13,44→57,199→228). The residue task explicitly uses the same
near-sqrt prime as the multiplier, so it is a target-aligned control.
Matched odd multipliers yield median1.000x support on prime tasks;
on nonprime controls the prime multiplier worsens median1.287x.
None of these 18 truth-table tasks enter the admitted weighted
quantum phase hierarchy under the tested coordinates; no net circuit
gate saving is established.

## Large R6 feature-aware diagnostic

The first few primes cannot span a 128-bit binary space (their highest
bits vanish), so a full-width prime chart needs an explicit invertible
embedding. Use a triangular chart with row j = 2^j plus the lower j bits
of the j-th prime. Compare identity, a triangular Gray chart and eight
random triangular charts with exactly matched row weights. The R6
hidden-feature masks are supplied here from the recorded benchmark,
then transformed by triangular inversion. This is a **generator-known
coordinate diagnostic**, not another structure discovery experiment.
1,056 exact parity equalities are checked across four 32–128-wire
cases, with no full truth table. Compile independent and shared parity
circuits and charge actual forward/inverse CNOT chart overhead.

| Width/rank | Actual R6 | Gray chart | Prime triangular | Random matched median |
|---|---:|---:|---:|---:|
| 32/12 | 206 | 317 | 413 | 447 |
| 64/20 | 621 | 866 | 1149 | 1223 |
| 128/24 | 1469 | 2040 | 2653 | 2922.5 |
| 128/40 | 1960 | 2284 | 3114 | 3749 |

Every prime chart loses to the existing R6 route, despite beating the
median weight-matched random chart. The prime triangular chart incurs
234,540,1248 and1248 extra chart CNOT gates, respectively. Established
R6 moment discovery controls remain the benchmark.

## Conclusion

Prime numbering can align with a narrowly chosen modular arithmetic
predicate; that is reasonable mathematical structure and worth testing
in task-specific exact arithmetic, not evidence that primes universally
encode cheaper quantum computation. A plain prime relabeling is not
a physical operation and generally destroys the weighted phase structure
our exact simulator/compiler exploits. Keep R5/R6 coordinate discovery
and exact verification as default. Any future prime-aware candidate must
beat matched arithmetic/linear controls on actual end-to-end gates with
full mapping cost, not merely shrink symbols or produce an appealing
number pattern. Nothing here resolves any conjecture about prime
distribution or the Riemann hypothesis.

## Reproduce

From the workspace containing the exact SCI R6/R7 tree:
```sh
PYTHONPATH=scientia-r7/src python r8-prime-phase/prime_phase.py scientia-r7 r8-prime-phase/receipt.json
PYTHONPATH=scientia-r7/src:r8-prime-phase python r8-prime-phase/large_phase.py scientia-r7 r8-prime-phase/large-receipt.json
PYTHONPATH=scientia-r7/src:r8-prime-phase python -m unittest discover -s r8-prime-phase -p test_prime_phase.py -v
```

All three focused tests pass. Source and receipt SHA256 hashes are included
in the receipts/checkpoint manifest. No external papers or data were used.

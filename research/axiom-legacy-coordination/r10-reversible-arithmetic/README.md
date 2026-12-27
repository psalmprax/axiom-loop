# R10: arithmetic constants, parity and position order in reversible synthesis

**Conclusion:** this experiment found no statistically supported special truth-position or optimization advantage for odd/even indices, primes, exponents, π, e, φ, √2, Fibonacci or square-number sequences. They may serve as cheap optional deterministic proposals, but independent exact proof and measured physical gate cost remain the admission criterion. This does not investigate fundamental mathematical constants themselves or prove that constants have no use in other algorithms.

## A. Frozen position ordering challenge

Twelve actual R6/R6.1 reversible Boolean maps, 16–128 wires, selected from the prior structured and independent hidden receipts not used in the R8 16-map experiment. The source maps are archived evidence; the **fresh candidate pool** is independent. For each existing informed coordinate or canonical radical RREF, independently select 24 random GL transvection coordinates, exactly six alternating control/radical shears per candidate. Freeze all 288 proposed coordinates and the arithmetic orderings before evaluating any costs. There are no free nonlinear wire relabelings or ancillas. R6 exact binary linear synthesis and R6.1 optional vector-fanout lowering count all actual X/CX/CCX/SWAP gates. APEDP independently verifies full symbolic ANF equality for all completed candidates. Candidate `admitted` is not identical to mathematical truth: all 288 are exact equivalent maps, but only 16 beat the strongest archived weighted gate cost with CCX nonincrease. Retain the incumbent on failure.

Freeze SHA `ec1d70ae841151b4a7d78e542ec6acd88012a5ab90a8fffc0499b7d3345c7d03`, seed100073619. Position indices 1..24. Fifteen predetermined orders: natural, odd-first, even-first, prime-first, nonprime-first, powers-of-two first, modular exponent order `2^(i-1) mod29`, square-first, Fibonacci-first, Gray order, fixed random permutation, plus fractional rotations `frac(i*c)` for π, e, φ and √2. Finite Decimal precision 80 digits, finite sequence rotation gaps checked far larger than rounding scale; this is a finite integer ordering, not a result about infinitely many digits.

Primary endpoint: sum across maps of relative retained weighted cost saving after top4 or top8 proposals, with nonincreasing CCX and strongest archived fallback. Secondary: mean Spearman rank association between candidate order and cost (positive means earlier cheaper, tied cost ranks averaged). 2,000 independent within-map permutations of candidate labels, same order and budgets; finite randomization one-sided p `(1+count)/(2001)`. Holm familywise correction across all 15 ×3 =45 predetermined tests. No outcome-dependent order adjustment. The randomization null is exchangeability of fresh independent candidate positions conditional on each map, not a theorem about mathematical constants.

| Order | Retained weighted cost top4 | Top8 | Top8 raw p |
|---|---:|---:|---:|
| Strongest archived baseline | 2871 | 2871 | — |
| Natural | 2854 | 2849 | 0.490 |
| Odd-first | 2852 | 2852 | 0.696 |
| Even-first | 2861 | 2855 | 0.463 |
| Prime-first | 2852 | 2852 | 0.704 |
| Powers-of-two | 2866 | 2849 | 0.489 |
| Modular exponent | 2849 | 2847 | 0.347 |
| π rotation | 2857 | 2843 | 0.135 |
| e rotation | 2852 | 2843 | 0.116 |
| φ rotation | 2859 | 2846 | 0.258 |
| √2 rotation | 2852 | 2837 | 0.0325 |
| Fixed random order | 2861 | 2849 | 0.217 |

√2 top8 happens to achieve the entire 24-proposal-pool best total 2837, a 1.18% retained weight improvement, but that is the smallest unadjusted p-value among 45 tests; **all adjusted p-values are 1.0**. Fixed random order has the strongest mean rank correlation 0.0757 (raw p0.097), φ0.0383, π0.0238, e0.0241, √2 0.0221. No corrected significant preference. The apparent pattern is exactly the sort of result a multiple-comparison control is designed to treat cautiously. No useful mathematical truth-position rule demonstrated. Full costs/proof receipts and all permutations' summaries retained.

## B. Direct arithmetic-derived exact coordinate proposals

Separate frozen six-map subset of those actual artifacts, independent stream seed100073701; not optimized on the position test. For each arithmetic family, fixed budget of unperturbed coordinate plus two six-shear proposals. The generator provides finite integers for choosing invertible column shears within the control complement and radical target basis. Twelve named families: odd, even, prime, modular powers of 2 mod65537, square, Fibonacci mod2³², Gray, natural and integerized fractional rotations of π/e/φ/√2. Each has a paired shuffled-stream control using **the exact same integers in different order**; a random GL transvection walk is an additional baseline, not a uniform draw over all GL matrices. All transforms charged physically using same prior compiler; retain strongest archived incumbent, require CCX nonincrease. Finite decimal rotations are seed sources, not exact symbolic irrational arithmetic in the Boolean circuit or a claimed arithmetical theorem.

Direct fixture SHA `517327aa753dbd9e16d7d9439d8b03f19f329bf9d10671ed633ce5d75f0bd98f`. 450 recorded exact attempts including repeated neutral-base receipt, 300 independent perturbed candidate proof calls plus six neutral-base proofs, all exact APEDP symbolic checks. Paired gain direct vs own shuffled stream tested by all 2⁶ sign flips (small six-map exploratory panel); Holm across twelve predetermined family comparisons.

| Generator | Direct retained weight | Own shuffled control |
|---|---:|---:|
| Archived incumbent | 1164 | 1164 |
| Odd | 1164 | 1160 |
| Even | 1164 | 1159 |
| Prime | 1164 | 1156 |
| Modular exponent | 1155 | 1153 |
| Square | 1163 | 1164 |
| Fibonacci | 1164 | 1161 |
| Gray | 1162 | 1152 |
| Natural | 1164 | 1164 |
| π | 1154 | 1161 |
| e | 1164 | 1164 |
| φ | 1162 | 1161 |
| √2 | 1158 | 1163 |
| Random GL | 1163 | — |

π has two strict wins, modulus exponent three, √2 one. The Gray shuffled control is stronger than every direct generator in aggregate. All Holm-adjusted sign-flip p-values 1.0; even the apparent best π direct-vs-own-shuffle p0.25 before correction. One useful cost reduction is still a valid independently certified circuit, but this cannot identify the constant responsible for the improvement. The R8 prime study likewise found only modest case-specific proposals, no stable prime superiority. Keep diverse generators as bounded candidate families, do not hard-code a preferred constant on this evidence.

## Reproduction

Use matching LOOP prior R9 checkout containing R6/R6.1 actual artifacts and APEDP checkout:

```sh
export PYTHONPATH=../axiom-loop-r7:../apedp-r7
python position_experiment.py freeze ../axiom-loop-r7 /tmp/frozen-position.json
python position_experiment.py evaluate /tmp/frozen-position.json /tmp/position-evaluation.json
python position_experiment.py analyze /tmp/frozen-position.json /tmp/position-evaluation.json /tmp/position-analysis.json
python arithmetic_charts.py freeze /tmp/frozen-position.json /tmp/frozen-direct.json
python arithmetic_charts.py run /tmp/frozen-position.json /tmp/frozen-direct.json /tmp/direct-results.json
python -m unittest -v
```

Three focused tests pass: order permutations and precision gaps, rank ties, direct streams deterministic with exact invertible subspace-preserving shears. No remote writes or external paper. Sources and full actual replayable numeric receipts included. Further experiments should use new source-map families and predeclared budgets rather than choosing an arithmetic constant from these exploratory winners.

For exact prior-checkpoint repository reconstruction and source-hash validation, see [DEPENDENCIES.md](DEPENDENCIES.md). The study depends on the matched local LOOP R9.1 and APEDP R7 source trees; run `check_dependencies.py` before replay. Frozen fixtures already contain source maps, so no additional input records are needed for evaluation once those compiler/verifier modules are importable.

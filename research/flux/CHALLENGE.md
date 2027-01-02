# FLUX R1 challenged and AXIOM-NOVA proposed

## Decision

Keep FLUX as a specialized analysis tool. Withdraw any general recommendation to add a CNOT based on peak exposure alone. Specify the intended input space before choosing an objective. This note supplements the [original derivation and executable examples](README.md). The new results concern a stipulated model. They establish neither a flaw in classical mathematics nor a claim of worldwide novelty.

## What survives from R1

A program is a wire count, a vertical bar and an ordered sequence of control>target gates. Each CNOT independently incurs a joint ZZ with the same probability p immediately after the gate. There is no other noise. Assume 0 < p < 1/2, fixed wire labels and no ancillas. Put r = 1−2p.

Each program has an invertible binary map A and a multiset H of target parities pulled back to the input. Composition in execution order gives (BA, H ∪₊ AᵀK), where the union adds multiplicities. A difference d has exposure E(d) equal to the number of masks in H whose binary dot product with d is one. An off-diagonal matrix element indexed by x and y is multiplied by r raised to E(x XOR y), then relabeled by A. The inverse Walsh transform recovers mask multiplicities, not gate order.

For k gates on n wires, the exposures sum to k times 2 raised to n−1. The peak is at least the ceiling of that sum divided by the number of nonzero differences. R1 checked all 349,525 ordered paths of lengths zero through nine on a three-wire line and proved that no longer path can improve the classified optima. Six of 168 maps improve their best **pair** guarantee by spending additional gates. On four fully connected wires 10,065 of 20,160 maps have distinct peak exposures among shortest implementations. Those counts survive this challenge.

## The assumption that changes the answer

Both programs implement (a XOR b, a XOR b XOR c, a XOR c), on the bidirectional line 0—1—2.

    A   3 | 1>0 0>1 1>2 0>1 2>1
    B   3 | 1>2 0>1 1>2 0>1 1>0 2>1

| Quantity at p = 1% | A | B |
|---|---:|---:|
| CNOTs | 5 | 6 |
| Exposure in order d = 1 through 7 | 2,2,4,1,3,3,5 | 2,4,4,2,4,4,4 |
| Worst equal-pair fidelity | 95.196040% | 96.118408% |
| Mean over distinct equal pairs | 97.210521% | 96.661720% |
| Worst arbitrary pure-input fidelity, reference allowed | 95.118412% | 94.158010% |

The 20% reduction in peak exposure was never a 20% improvement in fidelity. A two-word state probes one difference. A uniform superposition probes all differences simultaneously. An input entangled with a reference can do the same. Under independent per-gate erasure to an orthogonal flag, even the pair advantage of B vanishes at about 0.9596% erasure per gate when p = 1%.

## A better question for the compiler

Which states must this implementation preserve? Let V be a binary linear subspace. Permit any pure joint state on the data and a reference whose data words lie in a known affine coset of V. Score by squared overlap with the ideal pure output, before measurement. Then the exact minimum is

$$
F_V = \frac{1}{|V|}\sum_{d\in V} r^{E(d)}.
$$

**Proof.** Undo the ideal transformation conceptually. A sampled fault history leaves a random Z mask M, the XOR of its selected input parity masks. For a joint pure input with data-word probabilities q(x), the overlap for mask M is the squared magnitude of the sum of q(x) times the sign determined by M·x. The expression holds for entangled inputs because distinct computational words are orthogonal. Every mask annihilating V gives a constant sign on the coset and contributes one. All other contributions are nonnegative. Uniform word probabilities on the coset make all those other contributions zero by character cancellation. Thus the minimum is exactly the probability that M annihilates V. Average the characters over V and use independence to obtain the displayed formula.

A one-dimensional V gives the pair criterion. The entire binary space gives the probability of zero net mask. A single known computational word gives fidelity one because phase faults cannot change its outcome. These are three operationally different questions. This analysis does not cover arbitrary non-coordinate code spaces or a measured hardware noise process.

For A and B on the entire space, subtract the two exposure sums to obtain

$$
F_A-F_B = \frac{r(1-r)(1+r+3r^2-r^3)}{8}>0
$$

for every 0 < r < 1. In contrast B wins the worst pair for the same open interval. This is an exact reversal under a changed objective, without changing the circuits or physics.

## A length certificate for the full input space

The mean of E over all differences including zero is k/2. Convexity bounds the graph of r raised to t on [0,k] above by the chord joining its endpoints. Therefore

$$
(1-p)^k \le F_{\rm full} \le \frac{1+r^k}{2}.
$$

The lower bound counts the no-fault event. The upper bound also holds trivially for the identity. If a length-k candidate beats the upper bound at k+1, every longer implementation loses. No extrapolation from a finite sample of long circuits is needed.

At p = 1% all 316 distinct shortest signatures across the 168 three-wire line maps pass this strict test. Consequently, every full-domain optimum there is shortest. The five-gate A attains the best shortest value for its map, hence it is globally optimal under this objective at 1%. For eight maps the shortest signatures minimizing pair exposure and the shortest signatures maximizing full-domain fidelity form disjoint sets. Eight counts conflicts within the shortest layer. Six counts longer improvements for the pair objective. They answer different questions.

## Reproduction and limitations

Run the following inside research/flux with Python 3.12. The integer and rational checks use only the standard library.

    python check_flux.py
    python domain.py
    python -m pip install qiskit==2.6.3 qiskit-aer==0.18.4
    python flux_aer.py
    python domain_aer.py

[domain.py](domain.py) checks 316 signatures on each of the 16 binary subspaces including zero, giving 5,056 exact comparisons. It computes the average of parity attenuations and separately convolves the fault distribution. Both use the same marks. [domain_aer.py](domain_aer.py) builds the gates directly and independently specifies the target. It uses three data wires and three reference wires, the 15 nonzero subspaces, two programs and p of 1% and 20%. All 60 local comparisons agreed within 5.56 × 10⁻¹⁶. Numerical tests check the implementation. The argument above supplies the universal statement.

The biggest remaining challenge is model mismatch. Time-varying error rates, coherent drift, idle relaxation and noncommuting operations can break the unordered signature. No processor was run. Exhaustive classification here stops at three wires for the full objective. No claim is made that this representation replaces standard mathematics.

## AXIOM-NOVA research programme

NOVA is a proposed programme. The executable pieces in this folder are limited to FLUX. The first decision is to fund falsification, objective selection and comparison against simpler representations before autonomous language invention.

| ID | Proposed investigation | Evidence required to advance |
|---|---|---|
| 01 | Exposure algebra | Predict held-out channels with nonuniform gate rates |
| 02 | Invent symbols | Reduce description length including the symbol dictionary |
| 03 | Generate axioms | Supply explicit models and independently checked derivations |
| 04 | Transformation geometry | Find a better circuit under fixed topology and budget |
| 05 | Information preservation | Distinguish logical faults from harmless physical changes on a code |
| 06 | Physical resource accounting | Include routing, elapsed time, leakage and calibration uncertainty |
| 07 | State representations | Compare memory and error against sparse and stabilizer baselines |
| 08 | Composition | Show when compressed descriptions remain valid under extension |
| 09 | Theorem discovery | Replay a generated proof in an independent proof checker |
| 10 | Language evolution | Beat a fixed grammar with all search and training expenditure counted |
| 11 | Cross-domain transfer | Predict a held-out result outside circuit compilation |
| 12 | Autonomous falsification | Produce minimal counterexamples to false proposed laws |

Suggested roles are AXIOM-LOOP for experiment coordination, APEDP for proof checking, AXIOM-GTC for representations, SCIENTIA-X for executable grammar search, MAG-GRAV for measurement challenges and NEXUS-QOS for execution. These integrations remain proposals.

**Next experiment.** Give the compiler an explicit input subspace and a fixed time budget. Compare gate count, peak exposure and domain fidelity selectors on the same candidates. Evaluate their choices on unseen asymmetric noise, including at least one channel that invalidates FLUX. Retain the simplest selector that improves the requested outcome. Publish regressions and counterexamples as well as wins.

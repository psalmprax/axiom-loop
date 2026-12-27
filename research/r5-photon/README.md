# R5: finite photon occupation geometry

This prototype was derived from elementary polynomial multiplication and bosonic occupation normalization, not external papers or performance claims. It models ideal, lossless passive linear transformations of indistinguishable photons. It is not a hardware implementation, not a simulator of arbitrary interacting quantum matter, and not a claim of quantum advantage.

## Derivation

Let integer or complex matrix columns (A_{ij}) be mutually orthogonal and have squared norm (d_j>0). The normalized transfer is (U_{ij}=A_{ij}/\sqrt{d_j}). For input occupation (n_j) with (N=\sum_j n_j), introduce commuting formal variables (z_i):

```
P(z) = product_j (sum_i A[i,j] z_i)^n[j]
C[q] = coefficient of z^q in P
amplitude(q) = C[q] sqrt(product_i q[i]! /
                       (product_j n[j]! d[j]^n[j]))
```

The square root is from the normalized occupation basis, not an arbitrary rescaling. Every polynomial factor is homogeneous, hence total photon number is conserved. For single-photon inputs in each arm of the normalized two-mode Hadamard transfer, the unnormalized polynomial is ((z_0+z_1)(z_0-z_1)=z_0^2-z_1^2): the single-single outcome cancels exactly, while the two bunching outcomes each have probability 1/2.

Build a bipartite graph of input/output modes, edge exactly when A[i,j] is nonzero. Its connected components partition all nonzero terms; no threshold is applied to numerical couplings. Each component's output occupation must sum to the corresponding input photon count. The global polynomial is a product of local polynomials in disjoint variable sets. A global coefficient is a product of local coefficients; exact support cardinality is the product of local nonzero support cardinalities for integer matrices. Local expansions with exactly identical ordered transfer blocks and input occupations are shared by immutable-by-convention caches. Complex floating-point coefficients may leave numerical residues at mathematically canceled outputs, so their stored support is not exact.

An independent small reference instead assigns labelled input photons to labelled output slots via every permutation, divides squared amplitude by input and output factorial normalization, and sums interference terms explicitly. It does not use graph decomposition or coefficient DP.

For integer matrices, column orthogonality and norms are computed with exact sparse integer Gram accumulation, and probabilities and total probability mass are rational. Summing each local probability distribution and multiplying across components gives full exact mass without enumerating the global support.

## Frozen observed benchmark

Run command below and consult `receipt.json` for exact machine measurements. The global sparse baseline expands the global polynomial using the same dynamic programming kernel (without input validation), then stores all coefficient tuples. Factorized construction includes validation; comparisons exclude matrix construction (same shared input matrix). Three independent timing iterations; additional tracemalloc run tracks Python allocations, not external device/process memory. Full coefficient agreement is checked for **all** global support entries where the baseline is materialized; the independently enumerated permanent reference is restricted to at most eight photons and tested in separate unit tests/connected control.

* 24-mode/24-photon independent balanced pairs: 4,096 nonzero global coefficients exactly reproduced, two cached coefficients. The actual benchmark reported in the receipt shows the construction and traced memory ratios; this is a structured-case gain, not general photonic acceleration.
* 128-mode/128-photon, 64 independent balanced pairs: 2^64 exact nonzero outcomes, each with probability 1/2^64. Only two cached coefficients plus component metadata and the transfer matrix. Exact total probability mass 1. No global sparse materialization or speed ratio claimed at this size.
* Fully connected four-mode control: one component, 11 nonzero coefficients; no factorization gain; 35 occupation outcomes cross-checked against the independent permutation reference with zero probability error and exact mass 1.
* The eight-mode case can be slower or use more memory at this small size because metadata and validation dominate. No uniform advantage is claimed.
* Tests cover exact cancellation, complex phase interference, nonuniform repeated occupations, permuted row components, tiny but nonzero coupling, vacuum, invalid occupations, nonorthogonality (including near-orthogonal large integer input), exact total mass, and larger exact coefficients.

This is appropriate as a reusable algebraic building block for a virtual scientific photonics platform when the transfer graph is disconnected. It is not a new physical theory; block factorization is an expected consequence of independent modes. In connected graphs (even if cross coupling is tiny), it cannot provide this factorization. It does not model loss, distinguishability, detectors, interaction/nonlinearity, fault-tolerant logical operations, or arbitrary entangled large optical states. Exact real-integer probabilities are certified only by arithmetic for the model; complex floating tests are numerical. For huge integer problems use exact probability rather than float amplitude. All claims concern ideal simulated model behavior.

## Reproduce

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest -v
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmark.py > receipt.json
```

Requires Python 3 and NumPy. Independent small permanent enumeration is factorial-time and intentionally bounded.

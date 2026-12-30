# AXIOM Absolute Geometry R5 — candidate mathematical theorems and practical transfer

## What counts as a discovery

This wave explicitly distinguishes (1) established mathematics, (2) independently derived, new-to-project theorem or algorithm, (3) verified improvement of the user's existing research kernels, and (4) literature-priority novelty. The last category has **not** been established. A targeted primary-source comparison is included in each track, and limitations and stronger-baseline counterexamples are kept.

## 1. Two strongest candidate mathematical theorems

**Quadratic extension rigidity.** For a normalized triangular polynomial base over Z with power/Dickson Frobenius maps, consider only a quadratic Frobenius lift in a new variable y, Ψ₂(y)=a y²+2b y+2c. With no assumed monicity or degree condition on any other prime map, a full commuting family extending it exists iff its leading coefficient is the scalar ±1 and the normalized parameter d=(b²−Ψ₂(b)−2ac)/2 satisfies Ψ₂(d)=d². The full family is then uniquely determined: in z=a y+b, every prime is a power or Dickson map Ψ_p(z)=D_p(z,d) (d=0 power). The condition is effective from one map. This removes R2's monicity restriction and does NOT assume cubic degree3. The proof uses an auxiliary prime, Laurent extremal coefficients, a new-to-project odd-degree factorization and the obstruction at primes dividing a nonunit. No arbitrary nontriangular or higher-quadratic-degree case is claimed.

**Complete morphism theorem in the normalized family.** Any λ-ring morphism between two such towers maps each pure variable to zero or a pure monomial. If a Dickson variable's parameter maps to a nonzero pure monomial d, its image is either u+v with uv=d (including 2u), or u D_k(t_j,d_j) with u² d_j^k=d. If d=0 it maps to a line element or zero. The converse holds. In particular any isomorphism permutes pure variables and Dickson variables with matching parameter exponent vectors. This covers arbitrary morphisms, not just triangular ones, inside the normalized class. The algebraic proof rules out Laurent support of three or more terms and uses independent Dickson flips. This supplies a complete parameter comparison criterion.

Closest established one-variable result: Clauwens, [Commuting polynomials and λ-ring structures on Z[x]](https://www.sciencedirect.com/science/article/pii/0022404994900612) (1994), based on Ritt. Borger's [Λ-rings and the field with one element](https://arxiv.org/abs/0906.3146) discusses the known toric/Chebyshev structures. We did not find the precise relative one-map and full morphism statements in this targeted search, but that is not proof of literature novelty. Both candidate theorems received independent **internal** mathematical proof review, not external peer review or formal kernel certification.

Exact tests: 60 signed quadratic families, 24 nonconstant leading and 36 non-line parameters, 209 additional prime congruences, 156 full symbolic commutations, 51 arbitrary-higher-degree nonunit controls, 36 odd-degree factor identities. The morphism track exhaustively tested 8,441 bounded polynomials and agreed exactly with 16 formula-derived admitted cases, tested 240 higher-degree prime instances and 180 isomorphism comparisons. Six finite-prime panel counterexamples demonstrate why testing primes alone cannot establish the all-prime property.

## 2. Other rigorous advances from the six-agent swarm

| Track | Verified work | Novelty boundary |
|---|---|---|
| Integral tensor lifting | A single modular Jordan block admits same-rank finite-order Z_p lift iff its rank is a subset sum of cyclotomic degrees; 164 classes checked, 80 ranks excluded; 3,697 trace checks. All-prime graded tensor defect certificates: 966 ranks, 1,584 prime-power kernel checks; 568 standalone Smith witnesses. | Built on cyclotomic and modular representation theory. Generic fiber alone cannot recover the lattice. 94.32% fewer logical matrix cells on tested graded representation (not measured RSS). |
| Nonlinear p-adic approximation | Explicit constructive Greenberg-type finite horizon for singular multivariate binomial systems; 108 random systems, 98 complete derived-horizon independent oracle agreements, 10 resource refusals. 606 finite states tested for infinite liftability, 425 liftable/181 nonliftable. Sharp tame-chain exponent bound and finite-state witnesses; 102 independent artifacts replayed, 204 tampering controls rejected. | Greenberg and Rond establish related approximation theory. This is a concrete mixed-characteristic constructive specialization, not general nonlinear decision or first binomial theorem. |
| Continuous STEM | Exact finite spectral information horizon for conformal spherical Poisson models: weighted low-degree optimal coefficients require only source modes ≤K+D, independent of higher tails; 27 exact tail tests, 1,410 exact comparisons. 18 variable-metric cases and 12 held-out weighted L² improvements, median3.62%; energy tradeoff retained. | Established conformal and harmonic selection rules underlie theorem; source-tail independence does not mean true error is independent. |
| Symbolic STEM | Guarded analytic DAG proof (sin/cos, sqrt, exp/log) and adaptive sign-chart certificates, 272 exact proofs and 872 mutated receipts rejected; 128-factor proof uses 897 DAG nodes vs 2^128 expanded independent-atom terms. | Factored SymPy also avoids expansion; narrow end-to-end speedup measured, no universal superiority. Equality saturation and analytic identities established. |
| Multicycle statistics | Exact reusable convex repair-cost curve for binary series-parallel networks with fixed singleton marginals, 64 full curves agree with actual exact parametric LP. 142 sharp uncertainty extrema, 51 infeasible budgets, 8,096 decomposition nodes/169 LP certificates replayed, 233 corruptions rejected. Median preprocessing 7.31–68.60× faster on tested curves. | One-shot route not universally faster; general graphs, unfixed singleton probabilities and arbitrary rational weights outside guaranteed complexity. Prior art SP Boolean quadric polytope and convex tension optimization. |

No all-STEM universal model or physical law established. All results are in precisely defined mathematical models.

## 3. Actual GF(4096) coherent quantum arithmetic transfer

The verified R5 candidate uses the actual AXIOM-GTC rank42 field-multiplication tensor as source. Seven GF8 charts are derived and exact phase-polynomial support is transported through them. A quotient-moment implementation of the established column-shift/TODD family and frame-restoring routing yields the following results.

| Route | T/T† | CX | CZ | Two-qubit gates |
|---|---:|---:|---:|---:|
| Raw actual rank42 coherent lowering | 294 | 1586 | 0 | 1586 |
| Matched direct shift optimizer | 247 | 1708 | 115 | 1823 |
| Chart-aware single-pass | 198 | 1576 | 121 | 1697 |
| Chart-aware additional restarts | 197 | 1372 | 137 | 1509 |

All routes have 36 logical wires and 24 external H gates. Final candidate removes 32.99% of T and 4.85% of two-qubit gates versus raw; 197 uses more restart budget, so 198 vs247 is the fairer matched-pass comparison. Extra local diagonal Clifford phases are tracked. Exact cubic coefficient equality and full linear-frame restoration prove phase correctness on all 2^36 computational-basis inputs; 4,096 literal gate replays pass and a mutated T coefficient is caught. Independent rank-slice and Griesmer-bound proof gives T≥83 within the restricted ancilla-free diagonal phase-polynomial model, leaving substantial room. That is not a tight/global optimality claim.

This is a **coherent Clifford+T lowering** improvement; it is not reduction of native CCX count in the competition's existing abstract instruction metric. No claim that R39+ complete-decoder score is beaten. The R4 projected multiplier and R39+/R13 benchmarks remain unchanged.

## 4. Evidence and limits

Standalone mathematical proof/source and receipts are included for all tracks. The root's Frobenius candidate theorems were independently internally reviewed and exact tests retained; externally established priority and formal verification remain open. The goal is to identify precise new problems/theorems and rigorous capability, not relabel known mathematics. The full absolute-shtuka construction, arbitrary nonlinear geometry, and a complete superior decoder are outstanding.

Each module's README/PROOF describes reproduction and primary references. Python 3; SymPy exact algebra; NumPy/SciPy only where used for external proposal/baselines. All receipts, including refusals and cancelled legacy symbolic runs, are explicitly scoped. No hardware experiments or real scientific-law validation. No stage merge or competition changes are implied by this archive.

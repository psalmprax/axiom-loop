# AXIOM-Q R23 — proof-guided mathematical discovery (MP01–MP10)
2026-12-25. Research evidence; no new full-size Kaggle submission.

## Research architecture
SCIENTIA-X (non-neural-program-search): exact affine vector fitting,
bounded conjecture grammar and counterexample-driven split search.
APEDP (science): independent exact finite-domain circuit certificates,
binary matrix and support-multiplicity verification, compositional pivot
proofs, and an independent numerical state-discrimination checker.
AXIOM-GTC: density-factor/ensemble optimization and numerical discrimination.
AXIOM-LOOP: two phase compilers and resource-aware experimental selection.

The proof-guided system chooses among affine leaves, clean AND chains,
borrowed MCX, and classical-mask-selected parity pivots. It verifies phase
and all-input restoration, runs actual Kickmix official verifier on compiled
binary files, and compares costs to identically parameterized baselines.
The proof checker handles a defined monomial/measurement fragment, not
arbitrary quantum circuits, unbounded domains, or general theorem proving.

## General mathematical theorem for the DQI support lattice
Let F be a finite characteristic-two field, x_j distinct nonzero evaluation
points, e a vector of weight at most t, n>=2t. S_i=sum_j e_j x_j^i,
i=1,...,n. For J of size k<=t, A_J is the linear map from error coefficients
on J to the n syndromes. A_J has full column rank: for any distinct nonzero
points, the first k rows form a usual Vandermonde matrix times an invertible
diagonal of the x_j. For injectivity on weight<=t, subtract two error
vectors; the nonzero support has size <=2t, so the same argument applies.
Equivalently, the Newton polynomial basis proves the Vandermonde determinant
is the product of nonzero point differences. Thus S lies in im(A_J) iff
supp(e) is contained in J. A reversible binary row-elimination map transforms
S into (e_J, residual); the residual is all zero precisely on im(A_J).

For mask M, each admitted support contributes parity sum_{j in J} e_j dot M_j.
For a true weight w>=1 the parity is repeated binom(m-w,k-w) times over
all supports of size k. Choose c_k in GF(2) by downward triangular recursion:
  c_w = 1 + sum_{k=w+1}^t c_k binom(m-w,k-w) (mod 2).
The autonomous finite grammar finds the closed form
  c_k = sum_{j=k}^t binom(m-k,j-k) (mod 2)
      = binom(m-k-1,t-k) (mod 2), for k<m.
For k=m use c_m=1. Proof:
  sum_{k=w}^t binom(m-w,k-w) c_k
   = sum_{j=w}^t binom(m-w,j-w) sum_{k=w}^j binom(j-w,k-w)
   = sum_{j=w}^t binom(m-w,j-w) 2^(j-w) = 1 (mod 2).
The first equality rearranges a finite sum; the second is counting nested
subsets; the last follows because all j>w terms are even. The empty error
contributes zero. The closed form is a standard combinatorial identity
applied here to circuit synthesis; no claim of mathematical priority.
This proof applies to all valid field sizes and budgets, assuming the
injection contract. Exact integer certificates and emitted row-operation
certificates are independently checked for every compiled support. The
general theorem above is an explicit mathematical proof, not a Lean
kernel-checked universal theorem. The exact circuit certificates cover
the stated finite domains.

For the full competition m=4095,t=35, c_k is nonzero only at k=3,31,35.
The support count has 87 decimal digits, so this architecture cannot be
enumerated at competition scale. The compiler refuses above its budget.
The next research target is a compact algebraic contraction of the support
sum (determinant/symmetric-polynomial/recurrence factorization), rather
than enumerating supports. No full-size sub-900Q DQI result is claimed.

## Compositional phase proof and pivot
Instead of computing a final conjunction flag, the pivot variant chooses
the first active classical mask bit, uses classical-controlled CNOTs to
compute its linear parity in situ, applies a single CCZ on the remaining
two conditions and parity, and restores the data. A local checker enumerates
all mask assignments and propagates exact linear forms in the data variables.
It proves the actual macro and lowers it to its equivalent phase contract.
Then an independent bit-level checker enumerates every syndrome input within
the bound; it tracks all mask-phase coefficients and fresh HMR outcomes.
It checks legal phase, unmodified syndrome and scratch cleanup over the
entire input basis, including illegal syndromes for restoration. Because
phase coefficients are tracked symbolically, all classical masks and HMR
histories are covered, not merely sampled. Illegal syndrome phases are
unspecified. Removal of phase or measurement corrections yields explicit
counterexamples. Actual KMB is independently checked by the official verifier.

## State-decomposition and discrimination
Equal-prior pure-state pair discrimination success is (1+D)/2. With
independent ensemble labels and weights, the average pure trace distance
is bounded above by sqrt(1-Tr(rho sigma)) by Jensen's inequality, since
the weighted mean squared overlap is Tr(rho sigma).
For qubit states, rho=(I+r.sigma)/2 and sigma=(I+s.sigma)/2. Choose chord
directions u perpendicular s and v perpendicular r,u; choose u as a
common normal of r,s (with degenerate fallback). Intersect r+a*u and
s+b*v with the Bloch sphere and choose weights to reproduce r and s.
All cross dot products equal r.s since u.s=r.v=u.v=0. Hence all pure
pair overlaps equal Tr(rho sigma), attaining the bound. This extends
to common two-dimensional support embedded in any dimension by isometry.
For one pure state and one mixed state of arbitrary rank, choose A A*=sigma,
H=A*(rho - Tr(rho sigma) I)A, a traceless Hermitian matrix, diagonalize H
and apply a Fourier unitary. Each diagonal in that basis is the average
eigenvalue, zero. Columns of the rotated factor produce a decomposition
with constant overlap, also attaining the bound.
These are proofs for specific cases, not a new solution of the general
mixed-mixed conjecture. Generic d=3,4,8 uses unitary Givens coordinate search
and preserves density exactly in mathematics; measured numerical
reconstruction errors are reported. Independent verification constructs
actual Helstrom projectors for all component pairs. This research is not
a faster chemistry or inverse-square-root circuit; no physical advantage
without the stipulated classical side information is claimed.
Source: Pusey and Rudolph, https://arxiv.org/abs/1208.2550 .

## Workstream coverage and scope
MP01: exact affine conjectures and five-template support grammar.
MP02: proof-producing linear elimination, exact finite circuit certificates,
general support-sum proof and restricted state-decomposition proofs.
MP03: explicit distinct nonzero points, sufficient syndrome count, legal
error support, classical-input and scratch contracts.
MP04: full legal phase (including relative phase in superposition), all-domain
restoration, independent symbolic measurement-phase checks.
MP05: constructive qubit/pure-mixed ensembles, numerical generic search.
MP06: independent per-pair Helstrom measurement verification.
MP07: holdout field sizes, correction budgets, proof of general support formula.
MP08: grammar counterexamples, violated assumptions, phase mutation and
missing HMR correction tests.
MP09: affine/tree and support-subspace compilation, proof-checked pivot macro.
MP10: actual two-salt local verifier costs, baseline comparisons, rejection
of infeasible full-size enumeration and no unverified leaderboard promotion.
Full formal theorem prover, full competition performance, general mixed-mixed
global optimum, and chemistry/inverse-sqrt speedups remain open.

## Reproduction
Use CPython 3.13, NumPy and authorized competition Kickmix/verifiers; scripts
assume the previous R4 official package layout under quantum-lower-qubit/.
This supplement does not include that proprietary competition package.
From quantum-lower-qubit/:
```bash
export PYTHONPATH="$PWD/r4/official/kickmix:$PWD/r4/official/verifiers:$PWD/../loop:$PWD/../science:$PWD/../nnps/src:$PWD/../gtc/src"
for spec in '2 2 12' '3 2 20' '3 4 20' '4 2 16' '5 2 12'; do python r23/dqi_affine.py $spec; done
for spec in '2 2' '3 2' '3 4' '4 2' '5 2' '3 6' '4 4'; do python r23/dqi_support.py $spec pivot; done
python r23/theorem_experiment.py
python r23/state_experiment.py
python -m dqi.verify_submission_dqi r23/gf8-n4-support-pivot.kmb --m 7 --n 4 --degree 3 --r 3 --salt r23-pivot-a --max-workers 1
```
Other receipts specify the field and the parameters. Replay salts are named
in each receipt filename. Gates and receipts are research artifacts, not
the entire competition submission. Verify SHA256SUMS before replay.

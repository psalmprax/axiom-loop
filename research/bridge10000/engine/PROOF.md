# Ordered finite matrix/operator representation bridge

## Scope and APIs
The scalar commutative bridge from Swarm1000 is unchanged. This opt-in module
ordered_bridge.py works over exact square matrices with entries in Q or Q(i),
dimension1–4, finite domains1–16 and total full joint assignments ≤20,000.
It does not assume matrices commute or that they are unitary, stochastic,
Hermitian or physically realizable. It is not a foundational absolute shtuka
theorem or a general quantum simulation claim.

Input specification:
  field: Q or Q(i);
  dimension: fixed square operator dimension;
  variables: ordered dictionary of name: positive cardinality;
  factors: ordered list of scope and row-major variable-table values,
           each value an independently typed matrix of nested rows;
  keep: retained output axis names/order.

Q entries are integer or exact fraction strings; Q(i) entries are
[real,imag]. Floating point, inconsistent shapes, duplicate or unknown axes,
invalid domain cardinality, unsupported dimensions and unknown fields are
refused. The public API evaluate, oracle, certify, verify, optimize, and
basis_transport operates on the validated spec. No aliased operator outputs
are treated as interchangeable.

## Ordered contraction and always-safe contiguous elimination
For a fixed retained assignment x_K, let the exact operator output be

    Z(x_K) = Σ_{x_(V minus K)} A_1(x_S1) A_2(x_S2) ... A_m(x_Sm).

The operator product is in the given factor order. Addition of matrices
is commutative, multiplication is associative and distributive on both
sides, but generally not commutative.

Let v be a hidden variable. If its first and last factor occurrences
are positions l and r, every operator strictly outside [l,r] is
independent of v. Write the product as L(x) B(x,v) R(x), where B
is the *entire contiguous span*, including v-independent intervening
operators. Then finite two-sided distributivity gives

    Σ_v L B(v) R = L (Σ_v B(v)) R.

Replace that span by the summed factor on the union of span axes minus
v, preserving all other operator positions. Induction over any
elimination order proves equality with the literal full ordered sum.
If v is absent, its sum contributes cardinality(v) times the identity
matrix; this factor is central and can be inserted anywhere. The empty
product is identity and empty matrix addition begins with zero.

## Certified compact gather (sufficient condition, not necessary)
When v occurrences are not contiguous, a smaller touched-only factor
is allowed if a stable gather to their first position is proved.
Each intervening gap factor G is moved right past exactly those
v-dependent factors T originally to its right. This preserves
the relative order among touched factors and among gaps. For every
crossing pair and every compatible assignment to the union of its
two scopes, compute exact

    G(x) T(x) = T(x) G(x).

Shared variable assignments must agree; comparing incompatible table
rows is unnecessarily restrictive. If every crossing identity passes,
operator associativity and the adjacent swap equalities prove the
gathered product is identical for every full assignment. Touched
factors are then contiguous and can be summed. Certificates record each
crossing position, number of compatible assignments checked, and digest
of exact products. At the first noncommuting compatible pair, retain
explicit AB and BA matrices and witness assignment. Strict commute
mode refuses; auto mode uses an entire contiguous span. Failure of
this sufficient proof is not a proof that no other exact
regrouping/aggregate cancellation could exist. The implementation
does not silently reorder an unproved pair.

Concrete independent counterexample: choose X(x)=a_x I, a_x positive,
B(y)=[[1,b_y],[0,1]], C(x)=[[1,0],[c_x,1]], positive b_y,c_x.
B C has top-left 1+b_y c_x and bottom-right1; C B has the opposite.
Original Σ_x X(x)B(y)C(x) differs from Σ_x X(x)C(x)B(y) because
b_yΣ_x a_x c_x>0. All300 generated true counterexamples compare the
literal original ordered output to literal reordered input using
independent direct enumeration. A different300 inputs fail strict
compact proof with explicit AB≠BA; the fallback remains exact.

## Independent oracle and typed exact evidence
Evaluation uses operator outer-product matrix multiplication and local
factor elimination. Oracle iterates complete joint assignments, multiplies
operators literally in original order using a separate direct dot-product
matrix multiplication implementation, calculates table indices by direct
strides, and aggregates complete assignment products. No proof-assisted
regrouping or intermediate factor elimination is used by the oracle.
Both Q and Q(i) employ exact Fraction real/imaginary coefficients.
A certificate binds the input digest, exact output, independent oracle
digest, order and strategy, complete elimination trace and counted
matrix-operation costs. Verification recomputes and compares the receipt;
this is reproducible bounded verification, not a compact asymptotic
certificate or cryptographic authentication.

## Common basis geometry
For any one invertible rational matrix P, consistently re-encode every
operator by A'_j=P^-1 A_j P. Consecutive P P^-1 cancel, so the ordered
product is P^-1 (A_1 ... A_m) P; finite addition similarly preserves
conjugation. The output is Z'=P^-1 Z P. The implementation computes
an exact inverse by Gaussian elimination, checks both inverse products,
certifies source and target by the independent oracle and checks all
conjugated output matrices. A singular chart is refused. This is a
common coordinate change, not independent per-factor transformations.
A nonorthogonal rational P is not a physical unitary change of basis:
interpreting norms, probabilities or adjoints would require a
compatible Gram-metric/dual change, which is not asserted here.

## Results and limitations
All 1,800 unique semantic input graphs (IDs6400–8199) completed:
- 300 rational contiguous exact positives;
- 300 rational commuting-gather exact positives, including
  state-dependent factors that commute only on compatible assignments;
- 300 complex rational ordered exact positives;
- 300 literal unsafe-regrouping counterexamples;
- 300 refused unsafe compact gathers with exact fallback;
- 300 malformed typed inputs refused.

No unexpected failure. All900 positive cases verified against the direct
oracle, reverse contiguous elimination order and corrupted receipt refusal.
The serialized replay independently repeats every disposition and validates
the literal counterexample/witness. Additional common-basis tests use
nonorthogonal rational shears, checked on both fields. Identity/zero,
isolated-axis handling and singular basis refusal are explicitly tested.

In 500 optimization panels (all300 compatible-gather and deterministic
100 each rational/complex others),436 execution-matrix-op improvements
were strictly admitted with exact output. Aggregate matrix add/multiply
calls 21,192→14,152, −7,040 (33.22%). Selected commute certificates also
perform 3,600 additional matrix multiplications, recorded separately.
Selection evaluates four bounded candidates; neither this search nor
independent-oracle replay is cost-free. Execution operator count is
a repeat-use computational representation metric, not verified elapsed
time, memory, quantum gates, physical advantage, or global optimality.
No arbitrary quantum channels, non-square maps, infinite domains, matrix
actions on different Hilbert spaces, approximate commutation,
categorical coherence, mixed operator semantics or noncommutative
addition are covered. To infer a physical quantum result would require
further unitary/channel and metric/measurement checks.

## Reproduce
From this directory, standard Python3:
    python3 run_cases.py
    python3 test_engine.py
The existing scalar engine is not imported or mutated. cases.json,
summary.json, verification.json, run.log and verification.log provide
the reproducible records. The deterministic seeds alter actual factor
entries; no ID nonce is used to establish uniqueness.

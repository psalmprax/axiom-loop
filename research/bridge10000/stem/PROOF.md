# Advanced STEM semantic representation guard — Swarm10000

## Exact result and scope

IDs 8200–9999, **1,800 unique deterministic exact mathematical inputs**. Six families, each 300 cases: 150 valid, 100 counterexamples, 50 rejected malformed or underdefined transfer claims. Total 900 pass, 600 counterexamples, 300 refusals, zero failed. Each case includes input, proposed contract status and a certificate/witness. Uniqueness is based on actual serialized mathematical input (not case ID): rational parameters affect chart coefficients, density/channel parameters, transition probabilities, anchor/domain or flux values. The shared arithmetic substrate uses arbitrary-precision Python Fraction and Gaussian-rational matrices; polynomial coefficients are exact. No floating tolerances.

The independent checker reads serialized records, never imports the generator, and uses alternate direct formulas: original oriented physical flux and Jacobian matrix action; physical channel branches and Gram-weighted trace; direct partial-reduction amplitudes; repeated stochastic evolution versus path enumeration; derivative of expanded residual versus product expansion; explicit edge ledger rather than matrix incidence generation. Six deliberately corrupted certificate fields, one per family, were rejected. Generation about 4 seconds, independent replay about 1.4 seconds in this run.

These tests extend the earlier 180-case cross-STEM audit beyond ordinary linear metrics, pointwise divergence, one-step stochastic contraction and unconstrained quadratic quotients. The mathematical claim is **typed semantic preservation of actual operators, domains, measures, density conventions and observable information**, not a new universal mathematical bridge, a discovery of absolute shtukas, or physical quantum/propulsion performance.

## 1. Nonlinear Piola conservation with boundary Jacobians (8200–8499)

Take a regular orientation-preserving coordinate chart x=T(u,v) from a rectangular reference cell. Let J=DT. The correct flux is the cofactor-adjugate pullback

Fhat = det(J) J^(-1) F(T(u,v)).

The exact Piola identity in this orientation is div(Fhat)=det(J) div(F) composed with T. Boundary continuity also requires the transformed measure/normal: in 2D the physical outward flux along a counterclockwise oriented boundary is the line integral F_x dY - F_y dX. The oriented reference boundary integral equals this physical flux, not merely a sum of unweighted components.

In the admitted family, X=a u+b with a>0, Y=s(u)v+t(u), s(u)=b0+c u² positive on [0,1], and F a polynomial vector field. Then J=[[a,0],[Y_u,s]], detJ=a s; Fhat=(s P, -Y_u P+a Q), P,Q physical F composed with T. Differentiate and expand. The cross terms cancel using ∂_v Y_u=∂_u s, leaving a s(P_X+Q_Y) composed with T. This establishes conservation and orientation for the specified chart. All positive cases verify both complete polynomial identity and exact integrated flux on each of the four physical curved boundaries separately, plus domain volume integral. Counterexamples omit -Y_u P in reference F_v; an explicit rational interior witness differs from correct divergence. Refusals give chart singular at an interior rational point, nonzero Jacobian kernel.

The argument covers the constructed smooth polynomial family; it does not silently extend to singular maps, arbitrary topology, discontinuous fluxes, or grids whose boundary quadrature is only approximate.

## 2. Metric-aware complex density operators and Kraus channels (8500–8799)

Physical Hilbert space has its usual inner product. An invertible chart C maps coordinate amplitudes y to physical x=C y. Its Gram metric G=C† C. For physical density ρ, the coordinate covariance is K=C^(-1) ρ C^(-†), not ordinary similarity when the intent is a contravariant density coefficient matrix. K is Hermitian PSD by congruence, and normalization is tr(GK)=trρ=1. For physical observable O (Hermitian), O_C=C† O C and expectation tr(K O_C)=tr(ρ O).

For physical channel Φ(ρ)=Σ_j P_j ρ P_j† with Σ P_j†P_j=I, let A_j=C^(-1)P_j C. Its coordinate channel is K↦Σ A_j K A_j†, and trace preservation is Σ A_j† G A_j=G. Physical complete positivity follows from the actual Kraus form; this is not a test of CP by positivity on only a finite sample. An equivalent representation using linear operators and similarity is legitimate with a different typed trace/adjoint convention; this suite deliberately fixes the covariance convention and never mixes them.

Positive cases use rational complex amplitudes with positive outer-product density, exact normalized trace, two Kraus operators built from a Pythagorean pair and a phase unitary, nonorthogonal complex chart, and independently compare physical output state and observable expectation by direct pure-state branch contraction. Counterexamples exhibit naive tr(K)≠1 and Σ A_j†A_j≠I even though weighted TP holds. Singular C is refused with exact null direction. We do not claim a new physical channel, hardware advantage or hardware fault tolerance.

## 3. Weighted bipartite partial trace and observable identifiability (8800–9099)

For factorized chart C_A⊗C_B and density covariance K, reduction of subsystem A is

(K_A)_{ij}=Σ_{b,c}K_{(i,b),(j,c)}(G_B)_{c,b}, G_B=C_B†C_B.

Conjugating K_A by C_A returns physical ρ_A=Tr_B ρ_AB. Derivation: expand physical density as (C_A⊗C_B)K(C_A†⊗C_B†), sum physical B diagonal, use Σ_β (C_B)_{β b}(C_B)^*_{β c}=(G_B)_{c,b}. This takes the B metric into account and is validated by direct amplitude slices, not by shape alone. A local observable O_A⊗I has expectation tr(ρ_A O_A).

General observable identifiability theorem: an expectation tr(ρ_AB O) is determined by ρ_A for **all** bipartite states iff O=A⊗I_B (for Hermitian O). The sufficiency is the trace identity. Necessity follows from the adjoint of the partial trace: if O annihilates every Hermitian trace-zero kernel difference D with Tr_B D=0, then O lies in orthogonal complement of that kernel, equal to range of the adjoint map A↦A⊗I_B. Such D are actual differences of states after scaling around full-rank maximally mixed density: I/d±εD are positive trace-one for sufficiently small ε. Thus inability to identify is a physical state-space obstruction, not just a matrix-example mismatch.

Counterexamples use two exact Bell densities with opposite relative phase, equal A marginals, and differing expectation of a nonlocal X⊗X component. Refusals use a genuinely nonproduct invertible basis change, exhibit a nonzero 2×2 operator-Schmidt reshuffle minor and reject silently applying the factorized weighted-trace shortcut. An arbitrary entangling C may still admit a different explicitly transported partial-trace map; it is not ruled out in all senses.

## 4. Markov strong lumpability under partial observation (9100–9399)

For a row-stochastic P with observation class projection π, an exact Markov quotient Q that advances the observed distribution of **every** initial hidden distribution exists iff for each class a and b, the sum Σ_{j:π(j)=b} P_ij is the same for every i with π(i)=a. Necessity follows by choosing two point-mass hidden distributions in a common source class; sufficiency follows by exchanging the finite row/column sum. Equivalently for class-indicator matrix H, P H = H Q, so P^k H = H Q^k for all nonnegative k by induction. This is stronger than matching one observed trajectory or assuming tensor independence.

Positive cases construct nontrivial row allocations with different hidden probabilities inside each class, but identical class totals; verify one-step condition and exact two-step path enumeration against repeated quotient evolution. Counterexamples move positive mass between distinct blocks for exactly one hidden state, maintaining row normalization, and expose two same observed point masses with different next observed distributions. Malformed Markov matrices with an explicit negative entry are refused. This is a finite discrete-time result, not a claim about arbitrary partially observed/non-Markov dynamics or quantum channels.

## 5. Differential constraint, anchor and denominator/domain guard (9400–9699)

Let R(t)=m(t)y(t)-q(t). The differentiated constraint R'(t)=0 is equivalent to R constant on each connected domain component where differentiability holds. It is not equivalent to R=0 without an anchor R(t0)=0 on every component. Proof: integrate derivative (for these exact polynomial inputs, compare coefficients of the derivative). If the original model specifies y=q/m, clear-denominator equivalence also requires m(t)≠0 throughout the domain. Clearing denominators or differentiating can otherwise lose definedness or admit spurious solutions.

Positive cases are cubic trajectories with nonzero positive m(t)=1+c t², q=m y, exact derivative zero and exact anchor. Counterexamples select q=m y−c0 with nonzero c0; derivative zero yet residual c0 everywhere, including at the anchor. Refusals use m=t−a, a∈(0,1), cleared constraint holds even at a but original division undefined. In the independent checker the fully expanded polynomial residual is differentiated, independent of generator's product-rule expression, and five pointwise rational evaluations check the claimed residual. No extension through the singular point is asserted.

## 6. Conservative graph-PDE flux identifiability (9700–9999)

Let B be the oriented edge incidence/divergence matrix of a closed finite-volume mesh. Given source s and partial observed edge flux Hf=g, admissible fluxes satisfy L f=(s,g), L=[B;H]. A scalar linear observable w^T f is identified for every feasible flux iff w annihilates ker L, equivalently w lies in the row space of L. Proof: two feasible points differ by kernel; row representation w=B^T c+H^T d implies w^T f=c^T s+d^T g. If w fails to annihilate the kernel, take any feasible f and perturb by a kernel vector to obtain same data and different observable. This is precisely an observation/constraint-aware quotient criterion; reconstructing all fluxes is unnecessary for a sufficient observable.

Positive cases construct explicit dual source and observation weights and two genuinely distinct feasible fluxes. Independent edge-ledger replay verifies conservation, observed edge readings, dual row representation and observable equality. Counterexamples exploit a parallel-edge circulation that leaves both divergence and observed edges unchanged but changes a selected hidden edge flux. Refusals provide inconsistent closed source sum Σs≠0, violating 1^T B=0. This supports uncertainty/falsification only; no physical force or levitation claim.

## Cross-project transfer

| System | Legitimate next use | What this does not prove |
| --- | --- | --- |
| AXIOM-GTC | Exact metric-weighted tensor contractions; Piola-aware geometry kernels; certified marginal/quotient and Markov compression only when required invariant holds | No blanket speedup, smaller tensor rank, hardware advantage or physical quantum advantage |
| AXIOM-LOOP / hybrid model | Learned stochastic state dependence and Markov lumpability gates, correct bipartite-coordinate conventions, domain and boundary validation of symbolic planner | Learned stochastic operations are not deterministic Boolean algebras; no new model training/inference or accuracy gain tested |
| SCIENTIA-X | Proof-producing symbolic domain/anchor guards, observable quotient criteria, transformed linear-operator equivalence | Does not discover every valid program or mathematical law |
| APEDP | Nonlinear coordinate flux-conserving differential operators; boundary/source consistency and observation-aware PDE identifiability | Does not validate unknown PDE physics or identify laws beyond data/model constraints |
| MAG-GRAV | Generic conservation ledger and measurement-identifiability diagnostics, proper metric and coordinate transformations | No evidence or design of thrust, self-levitation, gravity control or propulsion |

Reproduction: python generate.py; python check.py. Both use exact.py only as arithmetic substrate; checker does not import generator. cases.json contains immutable inputs and individual receipts, independent-receipt.json binds every actual case input hash and status. MANIFEST.sha256 binds source, proof, and evidence. These finite exact experiments and scoped identities provide a reusable admission gate, not a universal correctness theorem for all STEM systems.

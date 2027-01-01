# constantterm/gln R1 representation track

This track implements bounded exact algebraic models for **four actual headline theorem declarations**, not proofs of their full general Lean statements. The input is the verified Challenge.lean SHA256 7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d (upstream commit 2e2c0bfdd88e). The runner binds the full file and each exact theorem declaration, records source line spans and declaration hashes, and checks prior stage source digests. It never evaluates the external Challenge as executable Lean code. All four source declarations contain sorry.

## 1. Results.functoriality_all_representations

The actual statement includes LawsOfLifts.Result, SubquotientsInductionsAboveEll, LGroupGaloisRepresentationsTheorem, FunctorialLifts.Result, the Gq families, WeilForm, Gr and BlockLifts. We implemented exact finite quotient analogues of induced standard and tensor-induced representations from explicit left coset cocycles g r_j=r_i h. The two independent trace oracles are the induced-character conjugacy sum and coset-cycle product formula. Induced factors satisfy det(I−T Ind(g)) = product over cycles det(I−T^length ρ(h_cycle)). Tensor-induced traces are products of traces along cycles. At index two, Asai plus/minus twist by coset permutation sign and their sum matches induction of the tensor product with the conjugate representation.

The arbitrary-block finite semidirect subgroups (C3 matrices)^d ⋊ S_d, d=2,3, exercise the actual block-permutation formulas of IsInducedStandard/IsAsai, not merely one Shapiro cocycle image. Every group multiplication is checked by exact matrices, with induced and tensor trace formulas, including the swapped quadratic Asai trace. Exact symmetric/exterior square characteristic factors multiply to the full tensor square.

We additionally exercise the repository's existing rational WD transfer implementation, not just a replacement module. New block direct-sum inputs have real nilpotent monodromy and nontrivial inertia. Independent polynomial substitution and determinant-minor expansion check Sym and exterior powers, including d=0. The independent derivative of the action of I+tN checks the actual monodromy matrix; each block-branching component is compared after an explicit basis permutation, then its actual Euler factors are multiplied. Exact central scalar power checks and malformed WD refusal controls are included.

- 2,612 cocycle checks and 1,524 exact finite representation group laws.
- 53,460 arbitrary finite L-group block representation laws, 234 trace formula checks, 31 symmetric/exterior tensor factor identities.
- 72 actual stage WD branching cases, 360 exact matrix checks,72 monodromy derivatives,72 local factor decompositions,144 scalar twists and4 malformed WD refusals.

**Unresolved:** arbitrary number-field L-homomorphisms, adic geometric functoriality, general WD compatibility beyond the supported rational inertia model, global automorphic lifts and their completed L-functions. These bounded checks do not prove the headline.

## 2. Results.base_change_induction_strong_artin

Actual headline includes Model.Transfers, Model.StrongArtin, arithmetic Transfers, Extension, CyclicDescent, Clifford, Twist/Gu descents and Descents over number fields. Four exact finite nonabelian examples (S3/C3, S3/C2, S4/S3, D8/C4) implement restriction and ordinary/tensor induction with nontrivial rational representations. Mackey character decompositions use independently enumerated subgroup double cosets. Frobenius reciprocity is checked by character inner products and a separate rational linear Hom solver. Induction transitivity is checked both through characters and an explicit invertible coset-basis intertwiner on the entire S4 action.

For local Artin factors, finite inertia I and a Frobenius element normalizing I are supplied. The independent methods use an averaged inertia projector and explicit invariant nullspace, and recombine factors by decomposition subgroup double cosets. All factors are exact rational/integers, including nontrivial ramification. The cyclic extension family over cyclic orders2–16 uses exact cyclotomic polynomial reduction: all extensions of a restricted character form a twist fiber, and their sum agrees with induction. A rational-field obstruction (C2 sign extension to C4 would require square root of −1) is distinguished from complex extension. The S4 standard representation restricted to normal Klein group has three nontrivial rank-one projectors, orthogonal and complete; the larger group permutes them transitively, an exact finite Clifford case.

- 172 local factor cases,128 with nontrivial inertia,44 independent unramified cycle-factor cases.
- 52 Mackey character checks,24 induction transitivity intertwiner checks,24 Clifford conjugacy checks.
- 219 cyclic extension fibers and2,463 exact induced-character checks.

**Unresolved:** actual automorphic base-change and induction, existence and uniqueness of global Strong Artin lifts, cuspidality/irreducibility correspondences over all number fields, analytic continuation and Riemann hypotheses. No finite representation result proves these.

## 3. Results.arthurForm

The headline includes ArthurRamanujanSplitReductive, SplitReductiveGroups.Result and Chevalley/dual existence with actual spectrum statements for arbitrary finite Cartan data. New integral type-A models use standard and symmetric monomial representations of GL(n), with an explicit standard summand where necessary for full integral weight-lattice span. Both split-coordinate and Dynkin-coordinate lattices are checked by Smith normal form, rather than only rational rank. Verify Cartan pairings and self-transpose dual, exact integer root weight changes, all Chevalley/Serre relations, factorial-divisibility of divided powers, positive contravariant form, and root one-parameter subgroup laws. Independent finite GL generation uses elementary transvections and diagonal tori, checking determinant and the full known group order.

For every partition of n=2..6, explicit SL2 triples are built on Jordan blocks, ordered by h weights. Verify [h,e]=2e, [h,f]=−2f and [e,f]=h, and the commuting unitary diagonal s with phases 1,i,−1,−i. At each simple root, test the exact phase ratio and integer d in g=u*(sqrt(q))^d using formal phase/exponent pairs for q=2,3,5,7. Central cocharacter exponent is exactly zero in these cases. No numerical eigenvalue approximation is used.

- 11 integral Chevalley/split models,418 Lie/Serre/adjoint relations,222 nonzero weight transitions,31,746 divided-power entry checks and416 root subgroup laws.
- 224 explicit exact Arthur SL2/phase-weight forms,5 hostile corruptions rejected,5 finite split GL group-generation cases.

**Unresolved:** arbitrary finite Cartan types and their dual Lie group constructions, real adelic invariant measures, spectral membership of these parameters, and Arthur-form classification for every element of actual spectrum. Explicit verified arithmetic forms are not asserted to lie in that spectrum.

## 4. Results.genericTempered

The headline is GenericIwahoriTemperedness for unitary irreducibles of p-adic Chevalley/split groups weakly contained in adelic quotients. The bounded finite analogue constructs the actual Steinberg augmentation representation of GL2(F_p), p=2,3,5,7, and the GL3(F2) Steinberg representation as the eight-dimensional cycle space of its incidence flag building (14 vertices,21 edges, boundary rank13). Generator multiplication laws and exact character norms establish these finite complex irreducibles. Borel fixed dimension and nontrivial unipotent Whittaker multiplicity are exactly1. The Whittaker covectors are explicit and covariance checked; the additive characters use exact exponent arithmetic or signs. Trivial nongeneric controls refuse. Positive Gram forms are conserved.

The finite regular matrix coefficient embedding is explicit. Summing the rank-one Gram operator of the orbit of a nonzero vector gives the expected scalar multiple of identity, and every group-by-generator equivariance is independently verified in exact arithmetic. This proves finite regular containment, which is not the p-adic theorem.

- 5 finite Steinberg representations,2,718 group elements,29,244 generator group laws,95 Whittaker basis covariance checks and29,244 regular embedding equivariance checks.

**Unresolved:** genuine p-adic local groups, smooth representation theory, adelic spectral weak containment and Haar-measure temperedness. Finite-group regular containment is automatic for unitary finite representations and cannot prove infinite-group generic/Iwahori temperedness.

## Reproduction and receipt

Copy representation.py, representation_finite.py and representation_arthur.py to research/constantterm_bridge/. The standard run_study(repos) accepts challenge, loop, and study_output paths. It writes representation-result.json with the four theorem keys, source hashes and full exact bounded evidence. The test_nexus helper runs through actual finite representation operations and stage comparators. Full receipt has all four bounded models passed and explicitly full_general_proof=false; no Lean declaration has been discharged.

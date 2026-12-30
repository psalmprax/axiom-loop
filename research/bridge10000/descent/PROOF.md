# Beyond cyclic overlap: finite group relation-kernel coherence and effective descent

## Scope and relation-kernel theorem
Let G be a known finite group, S=(g_1,…,g_r) a generating tuple (duplicates allowed), K=F_(p^m), and σ its p-power Frobenius. Fix a homomorphism χ:G→Z/m, identifying the target with the cyclic Galois group Gal(K/F_p). Given invertible matrices A_i over K, let T_i=A_iσ^χ(g_i) on V=K^n. This is a general group of semilinear operators with prescribed coefficient automorphisms; **a noncyclic G is not the Galois group of a finite field extension**. In particular its scalar-kernel actions can be nontrivial. We do not construct an absolute shtuka.

Let F_r be the free group on x_i, π:F_r→G send x_i↦g_i, and φ:F_r→ΓL_K(V) send x_i↦T_i. The scalar projection of φ equals χ∘π. A unique compatible G-action exists iff ker π ⊆ ker φ. This is the ordinary universal property of a presented group; our constructive finite verification is as follows.

Choose a deterministic spanning tree of the right Cayley graph by breadth-first search from e. Assign to each g a word w_g in positive generators, w_e empty, with π(w_g)=g, and operator U_g=φ(w_g). Check ALL r|G| directed edges:

    U_g T_i = U_(g g_i).

Equivalently, kill the Schreier relation w_g x_i w_(g g_i)^−1 under φ. A failed edge is a concrete witness: w_g x_i and w_(g g_i) represent the same abstract element but induce different endomorphisms. Any genuine G-action must pass each check. Conversely, if all pass, for a negative generator use the edge at gg_i^−1 to multiply by T_i^−1, which shows U_g T_i^−1=U_(gg_i^−1). By induction all words act as U_(π(word)), hence φ kills ker π and U_g U_h=U_(gh). Uniqueness follows from generation. The proof does not assume commutativity, distributivity of subgroup lattice, finite-field scalar faithfulness, or individual local norm sufficiency.

The previous cyclic subgroup criterion with pairwise intersection agreement was sufficient because a cyclic subgroup lattice is distributive. For a finite abelian noncyclic group, even three cyclic subgroups with pairwise trivial intersection can have a higher relation. With G=C2×C2, g_3=g_1g_2, take A_1=A_2=I, A_3=[[1,1],[0,1]] over F2 (or embedded in GF4) and χ=0. All three are invertible involutions (order divides2), commute, and agree on every pairwise intersection, yet T_1T_2≠T_3. The global group action cannot exist. Neither pairwise local order checks nor attaching more labels can establish the missing relation. This is an elementary counterexample to the weaker gate, not a novelty claim.

For arbitrary nonabelian G, local actions must also honor noncommuting relations. As a basic example in S3, two involutory generator images can have a product of order2 even though their abstract product has order3. Both local equations then pass while (T_1T_2)^3=id fails. Analogous D8 failures violate srs=r^−1.

## Effective descent obstruction even after full action coherence
Let an actual semilinear G-action ρ on V be coherent and N=kerχ. N acts K-linearly; W=V^N is a K-subspace stable under G because N normal. The action on W factors through G/N≅imχ. Put d=gcd(m,all χ(g)), k=K^(imχ)=F_(p^d). Ordinary (finite Galois) descent for K/k applies to W with the quotient action, giving K⊗_k W^(G/N)≅W, and W^(G/N)=V^G. Therefore the natural map K⊗_k V^G→V identifies with the inclusion of W. In particular

    dim_Fp V^G = d · dim_K V^N,
    full effective descent on V ⇔ V^N=V ⇔ ρ|_N is trivial.

This is precise: a valid action can fail full descent, yet its kernel-invariant part always descends. For an explicit positive-action/non-effective example, take G=C2², K=GF4, χ(a,b)=a, rank3, T_1=σ, T_2=(I+E_12) linear, T_3=(I+E_12)σ. Relations hold. The scalar kernel contains g_2, so W=ker E_12 consists of vectors with second coordinate zero, dimension2 over K. V^G has dimension2 over F2, not3. The action is valid; the attempted full descent is not. It would be wrong to confuse these conclusions. A finite cyclic faithful scalar character has trivial N automatically, recovering the preceding work's effective descent case.

## Morphism category
For coherent actions on V and V', the induced action on E=Hom_K(V,V') is g·M=ρ'(g) M ρ(g)^−1. This is semilinear with the same χ because pre/post coefficient conjugation multiplies each scalar by σ^χ(g). Equivariance on the generating tuple implies equivariance on every group element, since the maps are invertible and satisfy all relations. The same kernel-invariant theorem applied to E gives

    dim_Fp Hom_G(V,V') = d · dim_K Hom_N(V,V').

Thus the correct compatible-morphism space can be computed without assuming the whole group factors through Gal(K/k). When both modules descend fully, N acts trivially and the formula reduces to the usual d·dim_K(V)·dim_K(V'). Noninvertible morphisms are allowed; invertibility is required only for group-action operators.

## Independent exact verification design
Candidate checker uses inherited exact finite-field arithmetic, twisted semilinear composition, local norm/order and overlap diagnostics, then all labeled right Cayley graph edges. The independently implemented oracle expands each supplied map into a full integer matrix over F_p via a separate polynomial convolution/monic-long-division arithmetic routine (not the candidate's shift-multiply algorithm), with independent Frobenius powers. It builds canonical words from the **first two abstract generators only**, by left multiplication on the known group table, then evaluates their products in the expanded representation; every declared generator must equal its canonical word image. It checks all |G|² multiplication relations, all local order and pairwise overlap diagnostics, plus matrix rank for invertibility. For admitted candidates every assigned semilinear operator expands to the oracle's corresponding matrix. No floating point tolerance. Independently solve the stacked linear equations (T_g−I)v=0 for group and kernel invariants, using exact prime-field rank. Verify kernel-dimension formula and full-descent equivalence on every valid action. For morphisms the oracle builds every basis coefficient of K-linear matrix space, computes full local or kernel intertwining residuals using ordinary F_p matrix products, and checks rank against the dimension formula. Group tables' associativity and scalar-character multiplication law verified explicitly. Field irreducibility by SymPy; inherited field code copied as `field_prior.py` for standalone replay.

## 1600 assigned distinct semantic cases
Only IDs3200–4799. Canonical input hashes exclude family labels and numeric case IDs; generation rejects semantic duplicates. Parameters include C2²,C3²,S3,D8; ranks3–5; finite fields of characteristics2,3,5 with extension degrees2,3,4,6; genuine nontrivial matrices and gauges. Scalar characters have proper kernels; image can be a proper subgroup of Gal(K/F_p) when extension degree exceeds image order. Valid actions built from constant representations (identity, commuting transvections, natural permutations) and random invertible gauge change. Controls alter actual relation/order/rank/intertwining conditions, not just metadata.

| Family | Count | Outcome |
|---|---:|---|
| Abelian valid factorable |200|pass, full descent |
| Abelian valid nontrivial kernel |200|pass, proper subspace descent only |
| Nonabelian valid (S3/D8) |200|pass,100 full descent/100 nontrivial kernel |
| Triple relation conflicts |200|counterexample; local orders, commuting and pairwise overlaps all pass |
| Pairwise overlap conflicts |150|counterexample; local orders/required commutation pass |
| Nonabelian group-relation conflicts |150|counterexample; local orders/overlaps pass |
| Order violations |150|refused |
| Singular action |100|refused |
| Equivariant morphisms |125|pass |
| Non-equivariant morphisms |125|refused |

Totals:725 pass,375 refused,500 counterexample,0 failed. Of600 valid group actions,300 effective full descent and300 valid but nontrivial kernel, independently verified. `pass` means the predicted case property was upheld, **not all actions descend fully**. Each of250 morphism cases also checked the exact kernel Hom dimension formula. `cases.json`, `summary.json`, `run.log`, source `group_descent.py`.

Supplementary `witnesses.py` extracts explicit equal-abstract-group-word unequal-action certificates for every invertible invalid group action:650 cases (500 relation counterexamples+150 order violations). Each records same abstract group element, two generator words, and a particular prime-field basis column with differing concrete expanded outputs. `relation-witnesses.json` also includes the two direct examples above and exhaustive small V4 rank2 over prime coefficients in GF4: all64 triples of four local involutions,22 commuting and local-overlap consistent,10 globally valid,12 commuting triple-relation conflicts. These supplemental audits are not extra numbered cases. All test counts are bounded exact computational checks, not proofs by sampling.

## Prior art, lessons and unresolved absolute geometry
This is a finite executable specialization of standard group presentations, the Schreier transversal method and effective Galois descent. No priority claim. For classical Schreier constructions see the lecture notes of Ben Knudsen, *Configuration Spaces in Algebraic Topology*, Lecture4, primary author notes https://scholar.harvard.edu/files/knudsen/files/lecture_4.pdf ; see also *The Reidemeister-Schreier and Kuroš subgroup theorems*, primary paper https://www.cambridge.org/core/journals/mathematika/article/abs/reidemeisterschreier-and-kuros-subgroup-theorems/1145A2D5AC02F04E951584D889274AA7. The finite graph criterion above is given with its own elementary proof, no dependence on that theorem. Ordinary Galois descent and the need for cocycle/effective conditions are explicit in Stacks Project Tag0CDR https://stacks.math.columbia.edu/tag/0CDR and Tag023A https://stacks.math.columbia.edu/tag/023A . Geometric descent cocycles on triple fiber products are not literally the same objects as our abstract generator relations; both require coherence, and neither can be replaced by pairwise local plausibility. Stacks Tag0CDQ https://stacks.math.columbia.edu/tag/0CDQ also treats finite étale torsor covers, which would be a different next model allowing a noncyclic genuine Galois group via multi-component schemes, not covered here.

For the actual absolute geometry aspiration see Peter Scholze's ongoing Dec2026 *Shtukas over Spec(Z)* https://people.mpim-bonn.mpg.de/scholze/Jugendtraum.pdf (Def2.1,2.5/Thm2.2/Lem2.4), Scholze–Weinstein *Berkeley Lectures* https://people.mpim-bonn.mpg.de/scholze/Berkeley.pdf, and Borger–de Smit *Lambda actions of rings of integers* https://arxiv.org/abs/1105.4662. Their geometric Frobenius isomorphisms, test spaces, vector bundles and meromorphic legs, integral/all-prime lifts and global arithmetic bases require substantial additional structure. Our finite group action on one finite field tests only scalar semilinear relation coherence and effective invariants. It supplies neither an arithmetic surface nor an absolute differential/Kodaira–Spencer class, cohomological realization, global all-prime/archimedean descent, or universal scientific/physical implications. The prior 160-case cyclic track proof details these limits further. No claim has been made to prove Alpöge's announced absolute shtuka direction or any conjecture in number theory. No decoder or LLM improvement is inferred from this theorem alone.

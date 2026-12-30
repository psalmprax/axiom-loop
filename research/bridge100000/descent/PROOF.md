# Concrete multi-chart finite semilinear groupoid: holonomy and effective module gluing

## Scope
This is a finite graph/path-groupoid module equalizer, with a chosen set of triangular relations. It is not an arbitrary Čech cover of schemes: vertices are copies of one finite field K, edges specify isomorphisms of its coordinate realizations, and declared triangular faces are relations in the path groupoid. The underlying graph may genuinely have holes. We do not identify this graph with a geometric open cover, claim effective scheme descent from incomplete triangle data, extend across all primes, or construct the general absolute shtuka. The useful new implementation-level result is an exact effective-gluing/obstruction algorithm using only the scalar quotient rather than the possibly huge matrix holonomy group. The mathematical ingredients are classical spanning-tree/path-groupoid reduction, Schreier generators and finite Galois descent; no priority claim.

## Setup and local data
Let K=F_(p^m), σ(a)=a^p. A finite undirected graph has vertex spaces V_v=K^(n_v), with equal ranks on each connected component. Each oriented edge u→v has an invertible semilinear map

    T_uv=A_uv σ^(k_uv) : V_u → V_v,

where σ acts coordinatewise and the scalar edge map is σ^(k_uv). The supplied reverse transition must be the inverse: T_vu=T_uv^−1, which forces inverse scalar exponents. A specified triangular face (u,v,w) imposes T_vw T_uv=T_uw (including scalar exponents modulo m). These relations ensure a well-defined functor from the path groupoid with exactly the specified reverse/face relations; if a face identity or inverse fails it is invalid input under these hypotheses. There can be nontrivial loop holonomy even when every declared face relation holds, so a groupoid action alone is not yet a full common-module gluing.

Define the actual scalar equalizer and module of compatible chart sections by

    R = { (a_v) ∈ ∏_v K : a_v=σ^(k_uv)(a_u) on each oriented edge },
    M = { (x_v) ∈ ∏_v V_v : x_v=T_uv x_u on each oriented edge }.

The coordinatewise R-action preserves M because each T_uv is semilinear for the corresponding scalar transition. The chartwise natural maps are K_v⊗_R M → V_v, a⊗x↦a x_v, using the vth projection R→K_v. Call this particular equalizer gluing *effective on full charts* if all these maps are isomorphisms. A proper glued submodule is possible even for perfectly valid local path-groupoid transitions.

## Theorem 1: reduce multichart gluing to root holonomy
For each connected component choose a root r and a spanning tree. Let P_v:V_r→V_v denote composite semilinear transport along the unique tree path, with scalar part σ^(κ_v), P_r=id. For every edge not in the tree define the root loop operator H_e=P_v^−1 T_uv P_u. These operators and their inverses generate the holonomy group Γ≤ΓL_K(V_r) (tree edges give identity). Filled triangle relations reduce the words as appropriate; no enumeration of the fundamental group is required to find this image. Let its scalar projection be χ:Γ→Z/m, and N=kerχ. Let d=gcd(m,all scalar exponents of the H_e), k=F_(p^d); when no non-tree edges exist d=m.

**Scalar equalizer.** Every scalar assignment compatible on the tree has a unique form λ_v=σ^(κ_v)(λ_r). The other edges impose exactly that the root scalar is fixed by all scalar parts of H_e. Thus this component's scalar equalizer is k. Different components contribute independent factors; globally R is the product of those finite fields (a finite étale F_p-algebra, with chart maps twisted by tree exponents). This is an actual coordinate equalizer ring, not an asserted arithmetic absolute base.

**Module equalizer.** Every tree-compatible vector assignment has unique form x_v=P_v x_r. The other edges impose H_e x_r=x_r, so M on this component is naturally V_r^Γ. Since N acts K-linearly, W=V_r^N is a K-subspace, invariant under Γ by normality. The action on W factors through Γ/N≅imχ=Gal(K/k), even though Γ can be very large and nonabelian. Ordinary finite Galois descent for that quotient action identifies K⊗_k W^(Γ/N)≅W. But W^(Γ/N)=V_r^Γ. Consequently the chartwise base-change map identifies with the inclusion W→V_r and its semilinearly transported copy P_v(W)→V_v. In particular:

    dim_Fp M_component = d · dim_K V_r^N,
    rank_K image(K_v⊗_R M→V_v) = dim_K V_r^N,
    effective full gluing ⇔ N acts trivially on V_r.

For disconnected graph components use the product decomposition of R and direct sum of the compatible section spaces, testing full gluing componentwise. The result is independent of root and spanning-tree choices: it comes from the same intrinsic equalizer. If all scalar loop exponents vanish then N=Γ, so full gluing occurs precisely when all matrix holonomies are identity. Nontrivial pure Frobenius loop action is compatible with full gluing over the smaller fixed field; merely requiring every holonomy to be trivial would wrongly reject it.

## Theorem 2: small scalar-quotient kernel certificate without enumerating Γ
Suppose loop generators H_1,…,H_b have scalar exponents k_i modulo m. Construct representatives Q_a in Γ for every a in the generated scalar subgroup C≤Z/m by breadth-first extension with the positive generators, taking Q_0=id. There are exactly |C|=m/d representatives. Then N is generated by the linear Schreier relators

    L_(a,i) = Q_a H_i Q_(a+k_i)^−1       (a∈C, 1≤i≤b).

Every L has scalar exponent0, hence lies in N. Conversely consider any word in H_i and their inverses whose total scalar exponent is0. Along its sequence of partial exponents insert the Q_a and Q_a^−1 consecutively. Its product telescopes into the product of the displayed relators (for a negative step use the inverse relator at the preceding scalar residue). Start and end representatives are both Q_0=id. Thus the original kernel word is generated by the relators. This is the standard Schreier transversal argument specialized to the known small scalar quotient; no assumption on relations or size of Γ itself. Their common fixed K-subspace is therefore exactly V_r^N. Solve the stacked linear equations (L_(a,i)−I)x=0 over K. The number of tested kernel relators is b(m/d), never the order of the full semilinear matrix group.

Combined with theorem1 this gives an executable compatibility/effectiveness gate and exact global section rank formula. It extends the prior single G-action kernel result to genuine multi-vertex chart data, nontrivial cycle holonomy, disconnected scalar rings, and a compressed kernel computation that does not need the matrix-group order.

## Morphism gluing theorem
Two chart systems V,V' on the same graph with the same scalar twists and each valid local path-groupoid datum have compatible K-linear chart morphisms C_v if and only if C_v T_uv = T'_uv C_u on all edges. For the spanning trees this says C_v=P'_v C_r P_v^−1; semilinearity cancels because the scalar twists agree, so these are genuinely K-linear. For non-tree edges the condition becomes H'_e C_r=C_r H_e. On the root matrix space E=Hom_K(V_r,V'_r), these are fixed-section equations for the induced semilinear maps C↦H'_e C H_e^−1, of the same scalar exponent k_e. If H_e=Aσ^k,H'_e=Bσ^k then this induced map is C↦Bσ^k(C)A^−1. Apply theorem2 to these induced maps and theorem1's invariant argument to obtain the exact compatible-morphism F_p dimension d·dim_K E^N (with N now the induced scalar-kernel). The direct independent oracle solves all chart-coordinate intertwiner equations and checks this dimension, not just a given map. If source/target descend fully, the induced kernel is trivial and this reduces to the usual rank product over the base field. A morphism need not be invertible.

## Explicit hole, scalar monodromy and local triangle controls
Take K=GF4, rank2, five vertices0,1,2,3 forming a square with edges0–1,1–2,2–3,0–3, and one *declared filled* triangle0–1–4 with edges0–4,1–4. Tree edges and all transitions on the attached triangle are identity. The remaining square edge T_03=J=I+E_12 (characteristic2), supplied reverse J, creates a linear loop with χ=0. All edge inverses and the actual declared triangle relation pass. Yet the square loop forces x_2=0: direct chart equalizer F_p dimension2 versus full4, K-span rank1 instead of2, and full base-change gluing fails. Thus pairwise plus declared triangular checks on this finite graph are insufficient for global effectiveness. This is not a counterexample to the Stacks fpqc/Čech theorem; the missing hole is not a filled simplex in a full Čech nerve of an established cover.

Replace J by σ: square scalar holonomy now gives k=F2, linear kernel trivial, global sections F_p dimension2 and effective rank2 after base change to GF4. If both scalar and nontrivial linear loops are present (add edge0–2 with J, leave its cycle unfilled), k=F2 again but global sections have F_p dimension1 and effective rank1. All three possibilities independently confirmed by direct full-chart linear equations in `controls.json`. A separate filled triangle with J in its diagonal is properly rejected for failing the explicit local face relation (despite all pairwise edge inverses).

## Exact validation and independent oracle
For each input, candidate checks invertibility, explicit reverse maps, declared face cocycles, constructs spanning tree and root holonomies, builds scalar quotient and linear kernel constraints, computes K-rank by exact field Gaussian elimination. The independent oracle instead expands each supplied semilinear edge over F_p on polynomial bases, using independently implemented polynomial convolution and monic long division (not the candidate's shift-multiply algorithm). It validates reverses and face composition by full expanded matrices. Independent union-find detects graph components. It builds the **full multichart** scalar equations a_v−σ^k(a_u)=0 and vector block equations x_v−T_uv x_u=0 for every oriented edge, using no root/holonomy or kernel formula. Exact nullspace/rank over F_p measures global compatible section and scalar sizes. Project each direct nullspace basis to each chart and multiply by a K-basis to recover projected K-span rank via independent prime-field elimination. Compare all candidate dimensions, component sets and effective flags, not merely success/failure. For morphisms the oracle builds the full chart-coordinate coefficient system using expanded intertwiner residuals, checks given local maps and the dimension of all compatible morphisms. All arithmetic integer modular, no floating tolerance. Field polynomials checked irreducible by SymPy. Inherited trusted finite field helper copied from prior track into `field_prior.py`; oracle arithmetic distinct.

The 16,000 numbered input cases are explicit rank, field, graph/edge matrices, scalar twists, reverse maps and faces (plus source/target/morphism for the category tests). Canonical semantic input hashes exclude IDs and family labels. Families vary graph topology, scalar twists, prime characteristic and extension degree, ranks, gauges, and genuinely violated or fulfilled conditions, not identity padding. Incremental checkpoint protects partial runs but only completed `cases.json` is authoritative. `controls.py` adds unnumbered direct witnesses; the separate early dry-run of 48 morphism checks is not counted.

## Prior art / unresolved global geometry
* Stacks Project Tag023A https://stacks.math.columbia.edu/tag/023A , Def35.2.1 demands an isomorphism on each actual fiber product and coherence on triple fiber products; Def35.2.3 defines effectiveness. Tag0CDQ https://stacks.math.columbia.edu/tag/0CDQ and Tag0CDR https://stacks.math.columbia.edu/tag/0CDR give effective finite Galois/fpqc descent under the genuine hypotheses, and the finite étale G-torsor model. These are precise prior art, not refuted by a finite graph with missing cycles.
* The small kernel-relator method is an ordinary Schreier transversal computation, cf. Ben Knudsen, *Configuration Spaces in Algebraic Topology*, Lecture4, primary author notes https://scholar.harvard.edu/files/knudsen/files/lecture_4.pdf . Here the elementary telescoping proof is included, with no priority claim.
* Peter Scholze's ongoing Dec2026 *Shtukas over Spec(Z)* https://people.mpim-bonn.mpg.de/scholze/Jugendtraum.pdf (Def2.1/2.5/Thm2.2/Lem2.4), Scholze–Weinstein *Berkeley Lectures* https://people.mpim-bonn.mpg.de/scholze/Berkeley.pdf and Borger–de Smit's *Lambda actions of rings of integers* https://arxiv.org/abs/1105.4662 establish genuine geometric/Frobenius prior-art context and all-prime arithmetic lift requirements. Our graph model neither specifies the absolute arithmetic base nor actual sheaf topology, meromorphic modifications/legs, all-prime integral and archimedean compatibility, effective global geometric descent, arithmetic differential/Kodaira–Spencer classes or cohomological realization. None of those structures follows from finite graph effectiveness. No application to all STEM, quantum hardware, or arithmetic conjectures is verified by this theorem alone.

## Completed numbered campaign and explicit witnesses

| Family | Number | Result |
|---|---:|---|
| Trees |2,000|Full effective gluing |
| Trivial cycles |2,000|Full effective gluing |
| Nontrivial pure scalar cycles |2,000|Full effective gluing over appropriate scalar subfield |
| Linear-hole holonomy, declared triangles valid |2,000|Counterexample: proper effective submodule only |
| Mixed nontrivial scalar and linear kernel cycles |1,500|Counterexample: proper effective submodule only |
| Declared filled-triangle defects |1,500|Refused |
| Incorrect supplied reverse edge |1,000|Refused |
| Singular transition |1,000|Refused |
| Disconnected components |1,000|500 full,500 proper submodule only |
| Compatible chart morphism |1,000|Pass; exact full-chart Hom dimension |
| Incompatible chart morphism |1,000|Refused; exact full-chart Hom dimension |

Total 16,000 distinct records, exclusive IDs32000–47999, canonical uniqueness excluding family and ID independently confirmed after the run. Status7,500 pass,4,000 counterexample,4,500 refused,0 failed. Of10,500 valid chart groupoid objects,6,500 were fully effective and4,000 yielded only proper compatible submodules. 2,000 morphism cases also checked full Hom dimensions by both root-induced and direct all-chart methods. Runtime203.5s, scoped machine configuration. `pass` means the predicted case property was upheld, not that every valid input admits full gluing.

For **every 4,000 partial-gluing counterexample**, `obstruction_witnesses.py` independently extracts a concrete closed path with zero scalar exponent and nonidentity action. It uses direct prime-field-expanded edge maps, reconstructs actual signed oriented-edge words, replays the path with exact integer matrix multiplication, checks it starts and ends at the recorded root, and emits a particular polynomial-basis column on which the action differs from identity. Each certificate has the original numbered case ID and component vertices. `obstruction-witnesses.json` contains all4,000 exact witnesses (one deficient component per case); not additional numbered cases. Thus improper effectiveness is witnessed constructively by a specific linear monodromy loop, beyond a numerical invariant-dimension discrepancy.

The temporary incremental checkpoint was compared record-for-record with the completed compact `cases.json`, then removed as a verified duplicate to reduce package size; `checkpoint-integrity.json` preserves its exact SHA and equality confirmation. Run `python3 -B groupoid.py`, `python3 -B controls.py`, then `python3 -B obstruction_witnesses.py` for reproduction. `summary.json`, completed compact `cases.json`, `controls.json`, `obstruction-witnesses.json` and source are the durable evidence.

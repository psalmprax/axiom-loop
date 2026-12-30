# Third-order nilpotent coordinate-cover descent

## Scope and theorem

Let (A=k[\epsilon]/(\epsilon^e)) over a finite field (k=\mathbf F_q). A finite (A)-module is a finite-dimensional (k)-space with a nilpotent endomorphism (N^e=0). Its unique type is
\[
M\simeq\bigoplus_{j=1}^e(A/(\epsilon^j))^{m_j}.
\]
This follows from the nilpotent Jordan decomposition (equivalently the structure theorem over (k[T])). Set (r_i=\dim_kN^iM), including (r_0=\dim M,r_e=r_{e+1}=0). Then (m_j=r_{j-1}-2r_j+r_{j+1}) and (r_i=\sum_j m_j\max(j-i,0)). Consequently all the rank levels matter. In particular at order three, (A\oplus k) and ((A/(\epsilon^2))^2) both have dimension 4 and rank (N=2), but rank (N^2=1) and 0, respectively. They are not isomorphic even though the previous square-zero diagnostic would not distinguish the numerical pair.

For modules of types (m_j,n_j), (dim_k\operatorname{Hom}_A(M,L)=\sum_{i,j}\min(i,j)m_i n_j), because the image of the generator of (A/(\epsilon^i)) must be annihilated by (\epsilon^i), with a (\min(i,j))-dimensional choice in target cyclic block (j). Put (E=\sum_{i,j}\min(i,j)m_i m_j). Then
\[
|\operatorname{Aut}_A(M)|=q^{E-\sum_j m_j^2}\prod_j |\mathrm{GL}_{m_j}(k)|.
\]
Indeed (A)-endomorphisms acting on (M/\epsilon M) have block triangular constant terms by lengths: for source length (i<j) target length (j), the image is in (\epsilon^{j-i}A/(\epsilon^j)) so the constant term vanishes. The diagonal block constant terms are independent free coordinates. Such an endomorphism is invertible exactly when every diagonal block is invertible: mod-(\epsilon) surjectivity implies surjectivity by nilpotent Nakayama, hence bijectivity of a finite module. Each prescribed diagonal block tuple has precisely (q^{E-\sum m_j^2}) lifts.

For actual open-and-closed coordinate covers of a product ring (R=\prod_{s\in S}A), decompose all restrictions per coordinate idempotent. Fix one coordinate with a connected partial comparison graph. By partial we mean that not all pair/triple overlap assignments have been supplied; graph edges carry typed (A)-isomorphisms and reversed edges their inverses. This is not yet a full Čech descent datum. Choose root, spanning tree, and root-to-vertex isomorphisms (P_v). For any edge (u\to v), define (H_{uv}=P_v^{-1}g_{uv}P_u\in\operatorname{Aut}_A(M_{root})). Compatible raw sections form the module
\[
K\cong\bigcap_{uv}\ker_A(H_{uv}-1),
\quad x\mapsto(P_vx)_v.
\]
Proof: tree equations force every chart vector to equal its transport; substituting the other edge equations gives exactly these kernels. All projections are injective, with root image (K). Thus every projection is an isomorphism iff all (H_{uv}=1). This is also exactly when the missing comparisons admit a full cocycle completion, necessarily unique (the maps must be (P_vP_u^{-1})). For arbitrary disconnected graph, apply the formula componentwise; assuming equal types, all holonomies trivial, there are (|\operatorname{Aut}_A(M)|^{c-1}) ways to connect (c) components, after choosing one root chart as anchor. A type mismatch or nonidentity holonomy blocks completion. Uncovered coordinates still prevent global identification. A raw compatible equalizer is not evidence that the specified edges descend effectively.

A connected graph morphism between two partial module comparison systems, with root objects (M,L), is determined by one typed map (f:M\to L), subject to (fH^M_{uv}=H^L_{uv}f) for each common edge. This follows by transporting the tree commutative squares to the roots; no claim that arbitrary nilpotent modules arise from geometric shtukas.

## The exact 16 billion domain

Concrete ring (A=\mathbf F_2[\epsilon]/(\epsilon^3)), (R=A\times A). Four labelled open-and-closed charts all contain site 0; chart 0 additionally contains site 1, all others contain no site 1. This is an actual coordinate cover (site 1 has a fixed one-dimensional residue-field module, no comparison ambiguity). On site 0 every chart has (M_t=A^2\oplus B^t) for (B=A/(\epsilon^2)), (t=0,1,2,3). Given partial square comparisons 0→1→2→3→0, take (P,Q,U) independently from the first 1000 automorphisms of (A^2) in ascending tuple encoding, extended by identity on (B^t). Matrix entries are 3-bit polynomial coefficients, packed row major little-endian. The full catalog is exactly 1536: (|GL_2(A)|=2^{8}|GL_2(\mathbf F_2)|=1536). Source directly enumerates all (8^4=4096) candidate matrices and independently checks ordinary binary invertibility of each expanded map.

Fourth comparison (D=H(UQP)^{-1}), with four root holonomy options extended by identity on (B^t):
| H on free block | Fixed free-block module | Total raw type | Rank triple (r0,r1,r2) | Completion |
|---|---|---|---|---|
| I | A² | A²⊕Bᵗ | (6+2t,4+t,2) | unique |
| (1+ε)I | k² | k²⊕Bᵗ | (2+2t,t,0) | impossible |
| (1+ε²)I | B² | B²⁺ᵗ | (4+2t,2+t,0) | impossible |
| I+εE₁₂ | A⊕k | A⊕k⊕Bᵗ | (4+2t,2+t,1) | impossible |

For rows 2/3 fixed vectors are respectively annihilator of ε or ε², equal to (ε²A)² or (ε A)². Row 4 fixes ((x,y)) iff εy=0; x unconstrained. Each nonidentity holonomy has a literal witness (e.g. first standard vector for rows2/3, second for row4). All four reduce to the identity mod ε; row3 even reduces to the identity mod ε². Thus the previous dual-number comparison is genuinely insufficient for an obstruction in the thicker ring, and raw ranks r0/r1 alone even fail to distinguish rows3/4. The complete square can only be extended to all pair comparisons satisfying the triple cocycle in row1. Local typed invertibility alone is insufficient in the other three rows.

For each fixed actual module type and holonomy, 1000³ independent actual comparison triples give a billion distinct mathematical inputs. Uniqueness proof: type t is recoverable from the chart's dimension (or type); the first three labelled edge maps recover the three catalog indices exactly; the fourth recovers H by multiplying around the cycle. No family index, case ID, or arbitrary nonce is part of semantic input. These 16 mutually disjoint families therefore have exactly 16,000,000,000 typed inputs, 4 billion unique effective completions and 12 billion explicit obstruction instances by the proof. Assigned global virtual index range 32,000,000,000 through 47,999,999,999 inclusive, each family a billion contiguous indices; actual semantic inputs, not agents.

## Execution and independent oracle

The compressed proof above covers the whole finite product domain without traversing it; actual native checks are separately reported in summary.json. Each executed family selects index k=(999983 i+32452843 family) mod 10^9, i=0..N-1. Since 999983 is relatively prime to 10^9, all selected indices within a family are distinct. Three base-1000 digits choose literal catalog entries, as in the theorem. No random outcomes, and no counting the algebraic universal argument as an execution.

Candidate computation uses ring convolution, determinant, inverse and holonomy multiplications. Independent oracle constructs 4d literal GF2 equations on chart vectors from coefficient shifts of each edge map, not from H or a computed root product. Gaussian elimination finds the full kernel, verifies every kernel vector and its componentwise N image satisfy every literal equation, then separately projects onto all four charts and measures dimensions and ranks of N,N² on the root projection. It checks all against the exact rank theorem, including injectivity of each projection. Executed tests include the three negative holonomy classes rather than simply accepting the valid family. Input digest encodes t and the four literal matrices as little-endian uint16 words (10 bytes); module, graph, ring, and fixed other site are determined from these actual values by the published typed domain. Output digest encodes three measured ranks and admission bit. Per-family SHA256 stream receipts are in receipts.jsonl; all actual executed samples are reproducible by the code. Smoke run (160k) preceded larger run and must not be added to count where inputs overlap. No per-case artifact is claimed beyond deterministic reexecution and compact stream digests.

## Prior art and limits
Ordinary finite modules over a truncated polynomial ring, rank/Jordan classification, nilpotent Nakayama, and effective descent are classical. Primary Stacks Project references for the actual full-data requirement and effective open-cover gluing are <https://stacks.math.columbia.edu/tag/023A> and <https://stacks.math.columbia.edu/tag/023E>; the nilpotent lifting argument is <https://stacks.math.columbia.edu/tag/00DV>, item 11. The partial graph domain is an engineered stress/admission specialization. This does not construct absolute shtukas, achieve absolute-geometry descent, or assert novel world-first mathematics. No decoder or LLM improvement follows from these finite-module proofs absent a separate actual matched transfer test.

Supplementary independent control program `controls.py` enumerates **1,156,631 literal binary matrices** across all 121 ordered pairs of cyclic-block types with dimension ≤4 and nilpotence index ≤3 (including zero). It checks the Hom count formula and the full isomorphism count formula by direct binary rank and generator commutation. **89,443** matrices are typed homomorphisms; zero disagreements. It explicitly compares the binary rank signature of modules of types (1,3) and (2,2), respectively [4,2,1] and [4,2,0]. These are separate small controls, not additional square-cover campaign inputs.

Reproduce main run via `./build.sh 1000000`; smoke via `./build.sh 10000` in a copied directory. Requires C++17 and OpenSSL SHA256 headers/library; Python standard library for controls. SHA stream encoding is on the tested little-endian runtime. Mathematical formulas apply independent of machine representation.

# AXIOM-Q-ADELIC R1 — arithmetic representation discovery
2026-12-27; exploratory, not preregistered or cold-reviewed. Runner GPT-6.2. Continue the [AXIOM-QDC R4 checkpoint](AXIOM_QDC_R4.md), [R26](AXIOM-Q-R26-adaptive-affine-and-quadratic.md) and [R23](AXIOM-Q-R23-proof-research.md). [Prediction and plan](AXIOM_Q_ADELIC_R1_PLAN.md). No active route, acceptance threshold, protected holdout, stage merge or competition replacement. R4: 189 integration tests, 315 prescribed APEDP tests, 11 Lean files; nonlinear source-free CCX 9415→5214 on 21 constructed problems, four-engine portfolio, exact mixed trace, local workspace 49/54/54/41/40 at five witnesses but full windows peak 60. Existing 900Q decoder remains incumbent. R26's 45.65% peak-group coverage and 62.25% projected union refer to the distinct R26 pinned source and are not additive to R4/R1.
 
## Source reconstruction and qualifications (AS-01, AS-11)
Read actual source from [readable edition at 91ea0fd91b5f](https://github.com/AndrewVSutherland/alpoge-anon-claude/tree/91ea0fd91b5f), including:
- [rename table](https://github.com/AndrewVSutherland/alpoge-anon-claude/blob/91ea0fd91b5f/names/renames.tsv) blob 318698d7dda50af9e91aadba69995670849dc0fd, and final-module mapping blob 8be9def0ee01f863eaa83e38b216ce0f68381d6d.
- [ArithmeticGaussianGeometry](https://github.com/AndrewVSutherland/alpoge-anon-claude/blob/91ea0fd91b5f/projects/01-torsion-lang-silverman-shafarevich/src/P/Framework/GaussianModels/StepRankIntegrals/ArithmeticGaussianGeometry.lean), blob 2cc59addd4bfb3ada1e51050e24bd4600a1b2f95, release declaration v746865, extends rational Gaussian geometry. Organizes independent ranks and density, integral local realization at each prime, scaling by local valuations, compatibility with subspace operations/coordinate renaming, a summed prime defect bound with entropy, and rank-preserving residue reduction.
- [PrimesMatrixCondition](https://github.com/AndrewVSutherland/alpoge-anon-claude/blob/91ea0fd91b5f/projects/01-torsion-lang-silverman-shafarevich/src/P/AbcPolynomialMethod/AllDegreesAbc/ScalarColumnImage.lean), blob 6ca73ec41b3400a69c6c8d58a7feb485453b63aa, release w347031: rank of image under t of the reduced subspace is unchanged when each matrix entry of t is raised to p, with the subspace held fixed. **The matrix is over the algebraic closure of the residue field, not restricted to the prime field.** DegCondition is an existence implication, not a proof that any arbitrary geometry satisfies this.
- [Sutherland independent verification](https://math.mit.edu/~drew/alpoge-anon-claude/) reports 41 published statements, 448 independent checks and 50 closure replays, and 62 further theorems (60 standalone, 480 checks). These are external results; no local replay of 14.5M lines. Renamed edition includes editorial renames/12 edits; mathematical interpretation separate from proof acceptance.
- [Ulam exposition](https://www.ulam.ai/archive/shtukas-over-spec-z.pdf), [Waterloo mathematical analysis](https://www.math.uwaterloo.ca/~mrubinst/alpoge_41_statements/forty-one-theorems.pdf), [simultaneous adelic comparison](https://github.com/openai/math/tree/main/preprints/Simultaneous-adelic-comparison-and-arithmetic-tensor-geometry-December-14-2026). The classical finite models here are not the synthetic real-valued rank/entropy structure, infinite prime product inequality, or a full Drinfeld/Scholze comparison. No use of unestablished geometric application or general theorem as a resource certificate.

Finite Frobenius condition: for an F2-defined matrix S and t in GF(2^d), t^2 S=(t S)^2 entrywise; Frobenius is an automorphism and preserves matrix rank. Verified 60 finite models over GF(4), GF(8), GF(16), GF(64), GF(4096). Counterexample over GF(4)=F2[a]/(a^2+a+1), t=(1,a), S=column(a,1). Image tS=0, whereas t^2 S=a+a^2=1. Thus arbitrary extension subspaces do not satisfy the fixed-S condition. This clarifies why the source axiom is nontrivial.

## Finite arithmetic/model results

| AS | Implementation / result | Remaining |
|---|---|---|
|01|Actual two declarations read and mapped; source-field distinction and finite counterexample|Full reconstruction of Gaussian geometry/common import closure|
|02|Five local Lean identities, exact finite model certificates|Original foundational lemma dependency replay|
|03|20 finite lattice flags, exact ranks and gcd of maximal minors/local indices|Infinite-dimensional, real-valued filtrations and Gaussian axioms|
|04|40 exact rational product formulas/height receipts|General number-field heights and simultaneous adelic inequality|
|05|5 normal-basis comparisons, 11 fused GF4096 multiplication kernels, 60 finite Frobenius-rank examples|General transformations across all DQI stages|
|06|120 truncated Witt ghost identities (p=2,3,5; 3 coordinates; add/multiply), exact integer lifting|Full Witt calculus/efficient quantum mapping|
|07|32 finite determinantal-divisibility matrix bounds, 14 tight; CRT tensor contraction|Geodesic tensor functional/general tensor rank theorem|
|08|Deterministic CRT coefficient uniqueness and finite local indices|Full adelic category/local-global theorem|
|09|38 rank-two Gauss basis reductions, total squared lengths 2,738,022→2,411 on deliberately sheared bases|General tangent/short-basis theorems|
|10|19 hidden bounded ANF definitions recovered, including three Witt carry definitions|New grammar/definitions beyond generated features|
|11|Source/expository comparison and explicit fixed-subspace obstruction|Full equivalence with Drinfeld/Scholze shtukas|
|12|Exact finite arithmetic, circuit and independent local Lean identities, no asserted general quantum consequence|Full formalization and any new quantum-computational theorem|

Rank bound proof: for T≡A (mod q), rank A=r, each R-minor of T is divisible by q^max(0,R-r) by multilinearity. Its magnitude is at most B^R, B=max row L1 norm. Exclude every R for which divisor exceeds B^R. No logarithmic rounding. High-rank perturbations give loose bounds, not false rank exclusions. Matrix rank is not a qubit lower bound.

## Quantum architecture results
| QAD | Implementation / result | Limitation |
|---|---|---|
|01|Exact cyclotomic residue arithmetic, R4 reference and global phase mutation checks|Bounded unitary Clifford+T, no general dense-matrix acceleration|
|02|Reversible polynomial/normal-field transition and Frobenius-fused bilinear kernels|Not arbitrary multi-domain quantum IR|
|03|CRT trace verified 6 connected 8–64Q cases where R4 path-component cap rejected; 6 mutations rejected|Budget/width cap, measurement semantics separate|
|04|19 hidden definitions; exact actual nonlinear checkpoint screening of 5 windows|No certified new nonlinear relation in actual windows|
|05|GF(4096) 11 Frobenius powers: 15816→14598 CX, 42 CCX per circuit, width 36|Specific fused products, not reduced rank or new full decoder|
|06|32 exact determinant obstruction certificates; 14 tight|No tensor-rank or physical-width theorem|
|07|New hidden-definition discovery and compiled nonlinear bilinear functions; R4 ANF panel retained|Not general unbounded algorithm synthesis or blind evidence|
|08|42 legal syndrome recoveries, including 12 for GF4096/t35, exact support/phase; no support enumeration in algorithm|Standard BM/locator/Vandermonde classical algorithm, not new reversible implementation|
|09|Actual five R11/R4 windows, two bounded nonlinear grammars (direct product XOR one control and product+linear spans): no admitted new dependency|Complete 900Q incumbent, no 889Q circuit|
|10|Three fresh Rz angles certified 1.308e-6 to 2.950e-6, 514–602 T/Tdg|High gate counts; no competitive synthesis proof|
|11|Fresh biased channel graph-code candidates 6Q and 7Q improve exact decoder failure by 8.93% and 14.67% vs oriented references|Extra graph search CPU, no novelty/physical fault tolerance|
|12|Fresh 3-seed, 72 evaluation context-adaptive search, total CPU includes separately charged independent replay; see below|Not strict equality, not recursive engine self-rewrite|
|13|12 Omega files checked by Lean including 5 new local identities, selected Python receipt replay|No formal verification of complete compiler, no blind cold review|
|14|Fresh physical CPU fault batch measurement, 2568 independent scalar cases|No GPU/QPU device; modeled bare-ancilla schedule nonzero observed-only ambiguities|

### Frobenius synthesis details
GF(2^12) polynomial 4179, consistent with authorized Kickmix GF2Field(12) (primitive=2, mul(2048,2)=83). The existing 42-term tower tensor is transformed by pulling the linear Frobenius map into the first input masks. Independent checker evaluates 144 basis products for each original and each fused tensor (3168 total), and all arbitrary-target output polynomials and concrete no-extra-scratch circuits. Baseline performs a fused linear square power, terms and inverse. All eleven powers reduce CX vs this explicit baseline. Not necessarily superior to other optimizations that already absorb the map. Normal basis rotations are free *as relabels*, not guaranteed free on physical topology. Compare conversions as well: for squaring chain 1+2+3 at GF4096, staged 163 CX, fused 52 CX, normal basis conversions 106 CX plus permutation. Fused polynomial wins. No complete DQI splice or resource score.

### Exact tensor trace verification
For relative U V†, equality iff trace equals dimension. H contributes 1/sqrt(2) and sign, other gates exact eighth roots. Local network counts closed paths in Z[w]/(w^4+1). Each integer coefficient has absolute bound 2^(n+h); target has bound 2^(n+floor(h/2)). Pairwise coprime odd moduli (need not be primes) exceed the sum of these bounds, so matching residues imply exact coefficient equality. Variable elimination peak scope 3 for six tested nearest-neighbor CZ reordered between H/T layers. 2–11 moduli, 1,716–78,430 charged factor operations. The family has low contraction width despite connectivity; not general polynomial-time equivalence.

### Compact DQI support sum
R23's parity sum over supports has nonzero coefficients at k=3,31,35 for m=4095/t=35, 87-digit support count. Use the existing mathematical legal-syndrome uniqueness theorem: recover minimal linear recurrence from 2t moments via BM; locate roots over nonzero field elements, solve Vandermonde weights; verify all moments and locator product from reconstructed support with independent field arithmetic. For legal syndromes, Vandermonde uniqueness implies the phase equals the inclusion-exclusion sum. 42 generated cases, 12 with full m=4095,t=35 dimensions; weights 0/1/17/35 on full field. Small m=7/15 support sum explicitly enumerated as an extra phase comparison. Full-scale CPU receipt wall-clock not official DQI, process CPU per case 2.8–51.4ms including support proof on this host. Not a new classical decoding algorithm, no claim of beating incumbent reversible BM decoder or covering illegal syndromes for a reversible circuit. Need reversible space/cost synthesis, formal branchwise uncomputation and official verifier.

### Actual DQI architectural screening
R11 source SHA 89c87e70e977f90065561ca4fa2fd68ba0e454b5c1bb81bc04c38a62c9da7177; exact full-scan clean-start and lifetime hash in receipt. Checked original witnesses 112457060/117696206/158618161/165090751/169386551 with up to 13 nearby checkpoints per window. Bounded quadratic product and span grammar on currently represented physical controls found zero candidates satisfying the requested non-affine relation. This is a negative bounded search, not a mathematical width lower bound. No complete circuit emitted; no new official competition verification.

### QEC and charged self-improvement
New iid Pauli weights I/X/Z/Y=(9800,50,10,140)/10000. 5Q tied failure 0.00382239192776; 6Q 0.00382239192776→0.003481042308090164; 7Q 0.00350553765236194→0.002991299748172401. Each n arm <=192 orientation candidates; graph proposals 1024 additional bounded trials; CPU charged separately, so not an equal total-compute claim. Six selected exact exhaustive decoder crosschecks. Actual CPU 0.824–1.806 million modeled fault propagations/s, 2568 scalar-vs-vector cases; bare ancilla observed-only ambiguities remain, including 7Q 17→13. No QPU/GPU.
 
Fresh RSI seeds 11971/48219/97411, 12 training + 24 eval per seed, 1600ms nominal/arm. Strongest fixed largest-product: 21028 CCX/4 CCZ/21656 gates; adaptive 20638/59/21178. Total CPU inclusive of replay 4961.565ms→4881.779ms (adaptive 1.61% less, including 1020.607ms training). CCX reduction 1.85%, combined CCX+CCZ 1.59%. Wins/losses/ties 31/14/27 vs best per-seed fixed. Budget monitor allows some in-flight overrun; no strict equal expenditure claim. No protected held-out data or engine self-edit. 

## Further-theorem families
Theoretical themes from assessment are not implementation claims: many-term abc, subspace, Liouville and short bases motivated integer rank bounds/valuation/finite bases; Büchi/square-values and Witt inspired definition discovery, not a claim about Büchi theorem optimization; dynamical heights, periodic points and endomorphism rings motivated exact integer gauge conjugacy and finite field representations (4 models ×24 steps); resolution, Ramanujan and plane-octic geometry remain research directions. Skolem and support recurrence are distinct (no solution of general Skolem via BM). Rational distances, power-free, Erdős–Szemerédi, Vojta, Zilber–Pink, GRH/Artin L-functions, integral-point/elliptic/exponential/Fermat families were reviewed as conceptual relevance only, not applied as executable theorems. No assertion that any of the 62 results implies a quantum resource win. 

## Reproduction and validation
Nine compressed receipts; manifest binds SHA-256. Run with pinned sibling repositories:
```sh
export PYTHONPATH="$PWD:../science:../axiom-gtc/src:../non-neural-program-search/src:../mag-grav"
python scripts/research/omega_adelic_replay.py docs/evidence
python scripts/research/omega_adelic_replay.py docs/evidence --dqi-source /path/to/r10-rebuilt-pruned.kmb --lifetimes /path/to/final.lifetimes.tsv
bash scripts/test_research_projects.sh tests/test_omega_adelic_r1.py
```
New explicit API in `axiom_loop/research/omega_adelic.py`: certify_mixed, compile_frobenius_multiply, recover_support. No default compiler path or active APEDP route changed. Panel generation scripts `omega_adelic_panels.py`, `omega_adelic_followups.py`, `omega_adelic_source_model.py`, `omega_adelic_dqi.py`. Actual CPU timing not reproduced by mathematical replay. 191 pinned integration tests passed, 314 prescribed APEDP tests passed and one skipped for missing configured interpreter; separately ran missing Kickmix test with Python 3.13 (passed), 10 focused tests passed, all 12 Omega Lean files passed. Existing numerical warnings remain. Hosted CI separate; PRs stay drafts. All evidence exploratory.

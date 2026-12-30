# AXIOM-STEM R9 — certified representation optimization
R8 separated correctness of a coordinate chart from correctness of an algorithm. R9 searches cheaper representations, requiring exact or independently tested semantics, charging transformations/setup/cleanup, and keeping losses. Seven parallel implementation tracks (six agents plus root). Not a construction of absolute shtukas, not an unrestricted quantum speedup, not a new official competition submission. R39+ remains complete score benchmark.

## 1. Actual native quantum decoder
|Forward component|R7 optimized|R9 width-first|R9 joint|
|---|---:|---:|---:|
|Qubits|889|865|887|
|Literal instructions|18,421|18,661|10,848|
|CCX|863|863|817|
|CX|17,100|see receipt|9,797|
|HMR/CZ clear lifetimes|88|see receipt|46|

Joint rank48 in-place chart computes both pivot residues without new residue registers, reuses both AND chains, then restores coordinate map and HMR compensations. Instructions −41.11%, CX −42.71%, CCX −5.33%, two fewer qubits. Actual controlled Frobenius word circuit CX66→54, 11CCX unchanged. Roundtrip 21,696 instructions/1,634CCX. Width-first alternative uses 24 fewer qubits but 1.3% higher instructions; retain tradeoff. 7,156 native R9 lanes and 2,048 matched R7 lanes zero phase/value/selector/scratch/bit errors; 13 tamper refuses; literal all840 source dimensions, 48 rows, 46 AND/HMR lifetimes, 8192 field+selector inputs and 70 word copies verified. Independent 45,056 factor-point checks. Full all-order guard, coherent dual-mask route, live flag integration remain unresolved: no complete replacement, no Q²T improvement claimed.

Fresh frozen official-core R39+ and R13 4096/4096 each zero/zero, unchanged scores 762519716997.3185 and 788449095741.254. R8 stratified/adverse failures remain. Official verifier batch callbacks and score formula, not unmodified full CLI or leaderboard.

## 2. Actual frozen hybrid model inference
Compile elimination scopes, contract with direct einsum, cache axis-safe exact factors, skip provably irrelevant proposal calls for fixed policy; preserve approximate tree fallback (not relabelled exact). 22 actual R40/R46 archived arms, 20 unique checkpoints, 1,408 matched routes/14,080 predictions. 10,421/14,080 correct, all indices and argmax unchanged, probability max error0, pooled NLL .5231296599. R7 test8025/10560, stress2396/3520 unchanged.
- Round 1 old60.441s→13.754s =4.394× proposal+inference; with common actual model/kernel setup74.664→27.977s =2.669×.
- Root separate full round old66.825→15.363s =4.350×; with setup82.861→31.400s =2.639×; all 14,080 predictions unchanged again.
- 1,322/1,408 first and repeat case time wins, 86 losses retained. Proposal calls13200→9690; dynamic17 arms3.48×, static5 arms30.13× due unused proposal elimination (selected-only also faster). Scope cap not process RSS.
- Fresh 24 shared DAGs×2 kernel styles×22 actual models, 101,376 entries verified against explicit independent latent enumeration max2.33e−15; 1056 wrong-axis controls detected; learned9501/12672 fresh word hits vs exact symbolic12672/12672. Exact symbolic reference solves all frozen 14,080 in ~0.035–0.051s and remains more accurate and faster for known finite arithmetic. Do not equate this with general-purpose LLM or quantum-specific superiority. No weights changed.

## 3. Actual GTC exact quantum simulator readout
Hermitian translation-pair contraction and local reuse of exact real quadratic factors, preserving signed phase. 8,160 independent signed comparisons; final 30 workloads vs faster of original actual native and native+full-query memo: all24 multi-query workloads win, median2.79×; overall24/30, median2.27×; six single-query losses (retain native path). Fresh 64/64 alternative exact/certified interval comparisons (only 3 nonzero), hence additional strictly nonzero analytic structured CZ-cycle holdout 384/384 exact.
|Structured holdout|12q|64q|128q|
|---|---:|---:|---:|
|Full setup+readout speedup|10.23×|11.79×|7.31×|
This accelerates admitted observable readout, not unrestricted 128Q state-vector simulation, new QEC, or hardware advantage. Logical cache caps, not measured RSS.

## 4. Exact arithmetic geometry charts
R7 153 accepted families/912 actual prime maps: literal93,023 terms→4,704 exact toric chart terms (19.8× fewer); full reconstructable headers gzip1,300B vs strong deduplicated literal88,457B (68×), raw literal182,123B. 358 matched unique builds median .1240s literal→.000936s chart (~132× construction only). R8 74 rows/296 descriptors/592 base+gauge maps: compact gzip3435B vs strong literal gzip24989B (7.27×); median literal .1592s→.00382s (~41.6× construction only). Fresh nilpotent n1021, literal13,281 coeffs/4.724MB JSON, 241B descriptor excluding reusable header,13.016s literal vs53µs descriptor. Exact chart substitution/reconstruction independently verified all912 R7 and592 R8 maps, 62 tamper refusals, 13 fresh toric and5 nilpotent degree11–1021. Reconstructing literals is not free; actual separate validation seconds1.204 and1.068. No generic prime-span constraint reduction implemented, no end-to-end application acceleration claim.

## 5. Integral lattice representations
Actual R8 447 witness reencodings and 800 ambient generator covariance checks, 990 tamper rejects. Three cold rounds, end-to-end median including certified basis/dual/point transport: transformed literal cached1.587s, canonical cached BFS .4268s, canonical strong ambient direct .1613s, new frequency .1599s. ~9.9× vs actual transformed BFS but **essentially tied 1.01× vs strongest ambient direct on actual probes**. Cached literal orbit object bytes 5,145,360→135,252 (−97.37%) by canonical reuse, also achievable by strong ambient direct. New multiset residue-count DP and sparse frequency kernel: 96 fresh exact cases incl28 denominator2, 13 scaled direct comparisons all wins 39.49–781.32× (median154.22×), ranks128/512 sparse (median104.57×) and dense ranks8–10 (median185.57×). Six huge beyond literal cap match independent grouped reference; no direct timing comparison. Preserve p=2 denominator, D parity, residue alias and resource-cap controls. Known type and certified lattice basis, not unknown-group recognition.

## 6. GF4096 classical bilinear chart
Actual GTC rank42 tower tensor and strong fixed-chart shared-products optimizer:219 XOR/42 AND at depth18. Alternative chart208 XOR/42 AND depth18 (−5.02% XOR), or204/42 depth21 (−6.85% XOR and greater depth), and shallower options 214 XOR depth16 vs fixed229, 221 XOR depth15 vs fixed241. All conversions embodied in original polynomial masks, 1728 exact tensor coefficients per candidate, independent SLP checker and R8 field tensor full mode ranks12/12/12 (no deceptive input quotient); explicit basis-conversion control costly291 XOR at depth35. Same AND rank, no claim of native CCX reduction. 1,045 admitted alternative charts,14 singular refused,24 refined; bounded heuristic not global optimum.

## 7. Root semilinear execution chart
R8 actual GF(2^d) semilinear matrix powers linear over GF2: fuse output words into exact chunk-LUT chart, charge setup and all input/output packing. 144 actual matrices,18,432 fresh vector checks,5,400 independent basis columns,89,088 chunk entries and288 tamper refusals. NumPy wins all24 versus vectorized strong field-log/LUT; first generic C++ packed variants mostly lose vs native scalar LUT. Reworked fixed n/d native fused word and half-word kernels and specialized direct LUT control. Frozen route developed on separate cases, then fresh36 disjoint R8 matrix/power/exponent holdouts, 331,776 native vector comparisons and 9,384 independently verified word-table entries:
- Latency route33 wins/3 ties/0 losses, median1.141× total setup+10 batches and1.319× warm, median plan bytes1.0.
- Memory cap9/12 wins,3 losses, median1.242× total and1.146× warm, median5.208% original lookup-plan bytes.
- GF4096 nine fresh cases all improve: median1.374× total and1.144× warm, median4.167% LUT bytes (24× smaller). Same field initialization charged as common process setup, common matrix power charged in final total. Native CPU, lookup bytes only, no claim for arbitrary sizes, process RSS/energy, or native quantum gate reduction.

## Admission / reproduction
All domain artifacts retain scoped proofs, negatives and costs. R8 exact field/coordinate semantics and unchanged STEM metric/units gate retained; R9 representation policy+application gate validate evidence integrity. Application gate records matched actual native component and actual inference system as separate tested scopes. Complete decoder no candidate and full model-weight nontransfer. Both premature-promotion controls refuse; combined gate representation-ready and application-evidence-valid, release_eligible=false. R9 is the optimization research benchmark for these scoped components; R39+ remains complete benchmark.

Replay needs pinned GTC c56849f, published R7 and R8 archives and original native binary/checksums. Full original KMB and archived weights are referenced, not duplicated. Actual new source, kernels, proofs, metrics, and exact certificates included. Next step: all-order coherent decoder integration with exact cleanup and mask transport; further benchmark real workloads and stronger external controls, not treating isolated component wins as complete score gains.

Independent native GF4096 multiplication verification: exhaustive all16,777,216 input pairs per four algorithms, zero mismatches; 16,404 fresh scalar SLP evaluations, 10 R8 certificates, eight tamper refusals. Nine-round prepacked bit-slice ns/pair fixed .589149, min .545288, balanced .506775 (13.98% faster), schoolbook1.692497. Packed end-to-end fixed20.345516, min19.868141, balanced20.032009, schoolbook21.144894; scalar branchless2.450146 wins strongly. Thus representation gain applies to prepacked bit-slice, not universal multiplication latency. Explicit quotient factor maps can cost more to execute than fused masks; report these negative cases. Arithmetic charts do not all compress: monomial n257/1021 remains one term, and expanded nil Laurent chart alone has 15,283 coefficients vs old11,005; run representation, not mere basis change, provides the gain.
Independent separate lattice checker additionally reproduced 121 actual classical probes, 13 scaled and six large reference cases, 96 fresh lattice cases, all32 Weyl prime sets using243 degree-divisor candidates vs111,394 archived eigen tests, and refused115 corrupted histograms (the mathematical degree criterion is established).

Archive: [manifest and ordered parts](evidence/axiom-stem-representation-r9/manifest.json). Prior R7/R8 archives, original native inputs and GTC checkpoints required for full reproduction.

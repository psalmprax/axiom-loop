# AXIOM-VQC: exact adaptive syndrome gauge R2

A concrete complete 900Q decoder score improvement, based on finite-field trace-dual representation and low-rank polynomial gauge selection. This is a finite-field use of the partial-shtuka/Langlands research, not a proof of general Langlands or absolute shtukas. No physical quantum hardware or general-purpose quantum speedup claimed.

## Exact mechanism

For the DQI contract, syndrome S_k = Σ_j e_j (α^j)^k over GF(4096), k=1..70, and phase parity is the sum of raw bit pairings of e_j with classical mask M_j. The nondegenerate field trace provides the exact dual isomorphism D2(d) with bit i equal to Tr(d·2^i).

For any polynomial F(x)=Σ_{k=1}^{70} f_k x^k with constant zero, XOR D2(F(α^j)) into M_j. The phase difference is exactly Tr(Σ_k f_k S_k), implemented by classically conditioned Z on the original syndrome basis, no extra quantum T. Then undo the mask change after use. This identity holds for all allowed error supports, not only sampled masks.

The incumbent already interpolates through 70 anchors and uses an adaptive one-free-coefficient gauge. The frozen literal fixed prefix [0,2854759) emits the original fixed interpolation phase and normalized mask words R_j=D2^{-1}(E_j)/B(α^j), where B(x)=x∏_{i=0}^{68}(x−α^i). More than 3 million independent source-linear coefficient checks verify this exact map. All 4,095 literal scan preprocessors were independently audited on all 4,096 possible raw words at each site (16,773,120 cases); they use the actual registered mask, recompute their own scratch and execute exactly ten CCX + one CCZ iff that word is nonzero. No stale per-site skip flags. The core after cut110330467 reads only original registered mask and scratch proven initialized or zero. All 228 read-before-write old scratch bits are zero at both source cuts. Source final tail [161249154,161250044) contains only 890 SWAPs without classical dependencies.

### Three actual complete implementations

1. **Monotone two-dimensional adjustment**: preserve the entire original adaptive gauge. At the start of the quantum core, use C(x)=x∏_{i=0}^{67}(x−α^i), so a+b·x gives one more free gauge direction after giving up only one fixed anchor. Fixed 16 uniformly spaced points, 120 pair interpolants in normalized coordinates. Score all candidates on all remaining mask words, strict improvement only; compare clipped counts at16, which cannot choose an actually worse adjustment. Native compensation and mask restoration exact. Added classical work, not runtime winner.
2. **Exact sorted-mode plus adjustment (dedicated scratch)**: replace original ~107M classical adaptive histogram with exact bitonic sort of 4,026 normalized words plus70 high sentinels. 159,744 fixed compare-exchanges. Exact 12-bit run-count mode including pivot, deterministic smallest tie, then the 120-pair search. Retain original fixed interpolation, entire quantum core and final SWAPs. Save raw input masks and restore exactly instead of using original classical close.
3. **Exact sorted-mode plus adjustment (scratch reuse)**: same mode and pair logic but reuse old classical scratch for the two sequential workspaces; exhaustive definite-initialization checks and independent dirty-scratch literal replay confirm equivalence. Saved mask backup49,140 bits is the only classical storage increase. Mode-only switch skips pair search; faster operational alternative rather than best score.

All candidate static T-like counts remain317,207. The advantage is in **active**, not static, CCX/CCZ, because additional zero masks skip the exact original native scan guards. Same physical 900Q. The original source SHA b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09 remains immutable. Full source sections independently read back unchanged in every retained interval; no competition submission changed.

## Independent search and OS relevance

- Exact two-dimensional search on 64 actual post-gauge masks: 262,144 slope histograms, 1,055,391,744 cell updates, 1,073,741,824 coefficient labels analytically accounted; all64 improve globally by183 extra zero cells. 281,406,257,233,920 bilinear tuples covered analytically, not separately executed and not literal LLM agents. Uniform-mask union bound shows this strategy cannot plausibly close the much larger 889Q gap by itself.
- Exact GF4096 rank effort: 203,574,856 exact disjoint-family basis visits; no rank41 replacement among reviewed nine-place GF8 interpolation, paired-field, and mixed binary CRT families. Two actual rank42 alternatives verified 33,554,432 multiplication pairs; neither promoted. Other bounded affine/phase/width/arith searches documented separately with independent native checks; no invented static gain.
- Runtime kernel admission can prove signed reversible dirty-input equivalence and exact resource constraints; reject unsupported measurement/feedback and cross-domain stochastic operators. Five local controls, 384 original Kickmix basis executions, coherent 12/64-wire exact/factored simulation (3,432 exact Pauli checks, 140→92 non-Clifford simulator updates). 22 actual frozen model records, 10,560 held-out words, exact unchanged model outputs. This is an experimental kernel admission boundary for a future OS, not a complete OS, physical device, or fault-tolerant QEC improvement.

## Reproduction

The native builders in research/decoder_gauge_r2/root take exact donor KMB; original kit and donor are authorized private inputs, not committed. The source hash is checked before any candidate emission. Copy source directory to a scratch workspace, materialize original kit under assets/contest, and the original R39plus raw binary under assets/r39plus.kmb; run from the scratch root:

    python root/adaptive_gauge.py assets/r39plus.kmb root/adaptive.kmb root/build.json
    python root/fast_adaptive.py --dedicated assets/r39plus.kmb root/fast_adaptive_v2.kmb root/fast-build-v2.json
    python root/fast_adaptive.py assets/r39plus.kmb root/fast_adaptive_v3.kmb root/fast-build-v3.json
    python root/fast_adaptive.py --mode-only assets/r39plus.kmb root/mode_only.kmb root/mode-only-build.json
    python3.13 root/native_compare.py --shots 102400 --batch 2048 --seed 301230114500 --workers 6 --out root/v3-full102400.json --candidate root/fast_adaptive_v3.kmb --build root/fast-build-v3.json

The original official simulator and verifier are pinned; replay uses unmodified sampler, exact native output arrays and official statistical score. Streaming reaction-depth source is included separately due memory limit of large raw official CLI reporting; no hosted leaderboard result. The public mathematical tests require only NumPy/pytest; OS ABI unit checks require Python standard library. See evidence receipts in runs/decoder-gauge-r2. Preserve scope of all individual research claims; no full-domain decoder correctness, general quantum advantage, or 887Q/889Q score superiority claimed.

## Complete verified score winner

Pinned source and emitted V3 on the full matched 102,400-shot panel (2,048-shot batches, seed301230114500). Source/candidate both one value failure, same batch44 index1873, zero exclusive phase failures, all outputs/error indices and classical mask restoration matched. One interrupted batch29 was rerun on its original predetermined RNG seeds and merged only after exact full seed/coverage validation. V2 and V3 output digests and T totals agree across all 50 matched batches. Independent fresh 4,096-shot panel also passes zero errors both sides, 5,830 fewer active T gates. Stress: two seeds on 570 and426 archived legal cases (1,992 per arm) retained every original union failure index, no new or repaired failures.

Source 32,296,623,488 active T → V3 32,296,476,154 (147,334 fewer). Mean T315,396.71375→315,395.2749414063. Matched score305,730,597,483.93854→305,729,202,771.2106 (0.00045619% reduction); 22.11946% fewer active instructions, 22.24956% lower summed measured native execution time in this concurrent paired run, descriptive only. Literal 161,250,044→122,547,469 (24.00% fewer), unchanged streaming reaction depth19,604. Width900Q and **static** T317,207 unchanged. This establishes a strict matched complete score improvement, not a large nonlinear breakthrough or an improvement on every hardware metric. Raw/compressed binary sizes increase slightly; mode-only is the storage-oriented alternative.

V3 gz binary SHA256 511a1063350299a73682a60b6081e94c590add7168e5c030cc5347fa2e677a0d; raw SHA256 06ad75c078f79b68c4a61583825c26a7100a51fbc5abf0f470ed489cf21f6342. Original source remains available and immutable. No original donor binaries committed. Actual files delivered privately.

## Second complete winner: runtime-oriented exact mode

The same full matched 102,400-shot panel produced one identical value failure, zero exclusive phase failures, zero mask errors for mode-only. Interrupted predetermined batch18 was recovered on its exact seed and merged with complete seed coverage. Active T reduced by56,705; mean315396.71375→315396.15999023436 and matched score305730597483.93854→305730060695.5174 (0.00017558% reduction). Active instructions fell46.8740%, summed paired native time fell50.3345%; timings descriptive. Literal operations161250044→76945139 (52.2821% reduction). Raw size961042325→650497892 bytes (32.31% smaller), gzip86657833→77100226 bytes (11.03% smaller). Reaction depth19,604 unchanged. This is the runtime/storage-oriented alternative; V3 remains the best verified 900Q matched score.

Raw SHA256 f2e94c43aea16615eeb31fc03f1a7bcfbeea78d6fafa1dd3efa5ca85fcee9716; gzip SHA256 f00f457e7ae04d7737ef852374543ce80990ebe0d2bf29103f7aa9e79891744f.

Low-memory V4 uses original anchor backup + merged gauge coefficients (864 new bits), exact original fixed transform replay to restore masks, and same V3 scan selection. It has 125,340,974 literal operations and 106,892 classical bits; original 106,028. The 4,096-shot paired 512-batch verification and fresh 128-shot pilot passed, zero observed errors. Until the full V4 panel result is recorded, it remains a separate validated candidate, not an independently full-budget benchmark.

## Final portfolio validation

V4 full matched panel recovered the two interrupted original predetermined batches3/4 with exactly the same seeds. All 102,400 V4 native shots per arm passed the same statistical acceptance as source, with one pre-existing value failure and zero exclusive phase failures, all classical masks restored. Every V4/V3 candidate output digest and T total across all 50 matched batches is identical. The lower-memory version therefore ties the new complete local matched score benchmark, with 106,892 classical bits (only864 more than the original; 31.11% fewer than V3), 125,340,974 literal operations, 20.89158% fewer active instructions than R39+, and 21.89536% lower summed observed native time in this paired run. Its exact old anchor restoration has independent full finite proof and literal splice/lifecycle checks.

Mode-only fresh4,096: both zero errors, 2,277 fewer candidate active T, score762499265979.4912→762497921977.8867; 46.87364% fewer executed instructions. Mode-only and V3 both preserve all exact stress union failure indices (1,992 signed cases per arm). Do not use any of these as full-domain fault-tolerant guarantees.

Recommended portfolio: V3 / V4 tie on strongest matched score, V3 has lower measured active instruction count, V4 has near-original classical memory. Exact-mode-only is the runtime/storage candidate (approximately half native replay time in full matched run), with a still-improved matched score. Original 887Q and 889Q research candidates do not beat this score. Static CCX count unchanged; the savings are actual execution-time CCX/CCZ skips induced by exact classical gauge zero cells.

The unmodified mode-only full-report CLI was also attempted at 4,096 shots and exit137 killed the process without a report. Do not equate the separate complete native-core receipts and bounded streaming reaction-depth audit with a successful full-report CLI.

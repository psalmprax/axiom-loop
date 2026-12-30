# Narrow decoder history schedule: exact abstraction and coherent-component review

Source verified: GitHub psalmprax/axiom-loop commit 16921ef8143ea06d8eb783815d7bd08ace2931aa, docs/AXIOM_GEO_R13_FINAL_VALIDATION.md and pinned causal.zip archive SHA256 f01f2af7fb978391767fd6b876d69b62152974bc619ced6489a2cf618a091640, size306528. Examined root/lazy_static.py and adversarial/static_fallback.py; actual archived 352 packed records independently replayed below. This is not a full native 885Q decoder.

## Exact abstract history algebra

Let k=number processed, a=count actual A reductions, b=k-a. Bounds A=34-2a,B=35-2b, d=A-B=2k-4a-1. Thus preferred A iff 2a<k; |d|=1 iff a=floor(k/2); stop iff a>=18 or b>=18. Target bits A/B and fallback tags mutually losslessly convert using prefix target count: actualA = preferredA XOR fallback. At finite prior-head replay, unpacked target tape would permit direct target control without replaying degree history, but 34 explicit target bits are not in 20-flag 885 envelope. It is not a width improvement.

Reflected recurrence m=(|d|-1)/2, sign parity I(d>0); fallback m→m+1; normal m>0→m-1; normal at m=0 preserves m and flips sign. Stop iff m>34-k. For first stop, m≤36-k (previous m≤35-k, one step), and F=#fallback≤(k+m)/2≤18 because m=F-number of nonstalled normal reductions. At complete k34, m=0 implies F≤17. This is bound on active fallback count, not zero-head count.

Independent exact DP over direct (A,B,F) and reflected (m,sign,F) agrees for all 2^34 mathematical bit strings (abstract histories, may not correspond to legal syndromes). Complete 2,333,606,220 = choose(34,17); first-stop padded raw completions14,846,262,964. Canonical stopped prefixes4,407,922,860 plus complete2,333,606,220 =6,741,529,080 distinct canonical abstract histories, requiring at least33 bits if losslessly storing history alone. A 20-bit bound therefore requires head-dependent encoding/restricted geometry, not sparsity alone. Actual executed151,071 full explicit short/random histories and independent DP state transitions, not 17B executions.

Archived352 word records: actual target/fallback conversion and all counts exact (2992 fallback,196 active normal-zero, active zero heads maximum18). A zero head does not establish fallback. Maximum18 zero heads is empirical here, not universal lower bound for all legal words.

## Reversible history component

A 6-bit reflected count m and history bit b can be updated by permutation:
 b=1,m<63 -> m+1,1;
 b=0,m>0 -> m-1,0;
 b=0,m=0 -> 0,1;
 b=1,m=63 -> 63,0 (wrap extension).
Encode y as seven bits, high=not b, low=m xor 63 if high1 else m. Increment y modulo128 then decode. Positive permutation gates X/CX/CCX only, 6 count bits, modifies one history bit, 4 arbitrary borrowed dirty bits, no extra clean helpers. Multi-control X dirty ladder proof: compute chain using dirty ancillas, target, uncompute, repeat excluding first chain gate; target difference is product of all controls, dirty restoration exact; cost4n-8 CCX for n>=3. Seven-bit increment cost41 CCX, inverse41. Literal2048 full count/history/dirty basis states including wrap exact plus inverse. As phase-free permutations, this implies exact superposition action on those representations.

Same controlled six-bit popcount increment41 CCX, literal2048 basis/dirty checks. Prefix preferred, gap1, active computed by disjoint threshold comparators and equality marker, literal80640 basis/dirty/output toggle checks. Schedule compute-copy-uncompute all34 prefixes conservative47,968 CCX before final output flag erasure, reverse extraction or finite-site arithmetic; not claimed optimal and alone score-negative relative required savings. Direct target tape avoids finite replay's repeated history queries but consumes explicit target storage. Total count+three output flags9 clean temporary, 4 dirty borrowed, must be costed against actual arithmetic lifetimes; not an 885 width proof.

## Packing tradeoff and concrete negative integration

Archived group codec in repro-885/replay/geo-r13/root/head_group_size_native.py already provides 26T/50Q pair, no helpers, 4096 forward+4096 inverse signed native shots, strictly better than independently derived 29CCX pair marker construction. No new codec win. Group codec packs flags by using a zero fallback payload as metadata; valid f implies h=0. When packed p=1, original f_i=p AND last_payload[i] for i<n-1, original f_last=p AND last_payload[n]. First fallback payload may hold original last head; direct read-only tag access cheap, but direct head access requires coherent conditional routing or gated field arithmetic, no advantage established.

Naive sequential count plus unpack/pack is NOT a valid drop-in. Reflected bounce changes a normal f=0 at m=0 into f'=1, regardless of head payload. For normal nonzero h this violates codec's required f' implies h=0 (actual archived nonzero heads at first step supply concrete affected branch). Restoring f immediately while retaining m advanced would merge original m=0 and m=1 in normal branch, noninjective. Thus cannot just keep6 scratch across arithmetic and repack modified prior tags per group. Need retain bounce history, uncompute/recompute, or new reversible representation. A head-dependent packed format can still be an efficient eventual architecture, but no coherent full schedule allocation, T-budget gain or 885Q binary proved.

Actual new native-failing w29 word separate lazy/static replay conducted by repro_review (not duplicated here): exact word-model locator/evaluator, B18/A14/fallback3/early_B_zero,256 prior-head replays,70 words35 unpacked flags. This establishes host correctness of proposed replacement on that word, not native repair or universal admission.

Evidence: history.py, history.json/history.log from actual independent run; exact prior archive pinned, no repository modification. No new competition submission, no claims of broad quantum advantage.

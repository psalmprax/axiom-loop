# V4: exact low-backup classical gauge restoration

This research artifact is an implementation challenger, not a new unqualified decoder benchmark. It preserves the exact V3 mode/pair selection and all native source decoder arithmetic, including its pre-existing low-weight failure limitations. No competition submission or repository branch is changed.

## Exact identity and implementation

Let the GF(4096) field use polynomial modulus 4179, primitive element 2 and points x_i=2^i. Write D for inverse trace pairing on raw 12-bit masks, and D2 for its inverse. The source fixed mask interpolation polynomial P=x I(x), deg≤70, is uniquely determined by the first 70 raw mask words: P(x_i)=D(M_i) for i=0..69. The original source prefix has two relevant cuts: at 2338604, registered masks are raw E_i=M_i xor D2(P(x_i)); at 2854759, the first 69 words are zero and the remaining words are normalized D(E_i)/B(x_i), where B=x prod_{i=0}^{68}(x+x_i). The coefficient phase compensation is exact for every legal syndrome because S_{k-1}=sum_i e_i x_i^k.

V3 selects mode t and 2D adjustment a,b with C=x prod_{i=0}^{67}(x+x_i). The post-gauge raw mask is F_i=E_i xor D2(t B(x_i)+C(x_i)(a+b x_i)). V4 saves just M_0..M_69 (840 bits) and a'=a+t x_68,b'=b+t (24 bits). Thus the entire adaptive delta is D2(C(x_i)(a'+b' x_i)). After the unchanged core, V4 subtracts this delta outside the first 70 positions, reinserts the saved anchor words, and clears old scratch. This gives Q_i=M_i for i<70, Q_i=E_i for i>=70. The fixed interpolation of Q is exactly P. Rerunning the raw classical prefix without its 840 conditional Z gates gives Q xor D2(P), which equals M outside anchors. Finally reinsert M anchors and reset old/new scratch. No additional quantum gate or RNG event is introduced during restoration. Source core itself has no writes to registered mask words or fresh backup bits.

## Exact finite implementation evidence

- `fixed_exact.cpp`: all 2,629,367 affine product checks, 58,800 anchor polynomial interpolation evaluations, 3,381,840 normalized anchor coefficients and 579,600 local nonanchor coefficients, all 840 fixed conditional-Z coefficients. The intervening nonlinear scratch-only counter region is excluded from mask-output affine propagation after verifying no registered-mask writes therein and only registered XORs afterward.
- `fixed_raw_exact.cpp`: corresponding exact raw map at cut 2338604, 2,338,604 affine product checks. Covers all raw mask values by linearity, not a finite sampled approximation.
- `fast_init.cpp`: complete V3 branch-aware initialization audit under arbitrary old scratch; mode 29,336,924 reads, pair 56,566,022 reads, zero undefined. V4 mode/pair blocks byte-identical to V3.
- `v4_lifecycle.cpp`: actual complete V4 prefix/restore literal gates on 64 independent input-mask planes, checks core registered writes absent (4,650,829 scratch writes, 6,594,078 classical reads), deliberately dirties old scratch at core exit; 3,144,960 exact restored registered bits and 3,696,128 clean scratch bits. Raw masks and phase polynomial before the core match V3 exactly.
- `verify_v4.py`: independently checks source/candidate pins, retained source fixed 24,775,171 bytes, native core 453,409,158 bytes, tail 8,010 bytes; V3 mode/delta/phase 170,079,760 bytes, pair/delta/phase 340,189,106 bytes. Closing restoration reuses precisely 2,337,764 original classical gates with only old 840 conditional Z omitted.

## Resources

| Resource | Frozen R39+ | V3 exact gauge | V4 low-backup |
|---|---:|---:|---:|
| Qubits |900|900|900|
| Static Toffoli-like |317207|317207|317207|
| Classical bits |106028|155168|106892|
| Literal instructions |161250044|122547469|125340974|
| Raw bytes |961042325|990686998|1015949487|

V4 reduces allocated classical bits by 31.112% vs V3; extra backup falls from 49,140 to 864 bits (98.242% reduction). Instructions are 22.269% fewer than frozen source, but 2.793M more than V3 because of the extra classical restoration. Raw binary is larger than both; no disk-storage reduction claim. V3 and V4 have identical score-relevant gate and phase computations on the core under any initialization, scoped to the verified finite raw-mask transform and shared middle circuit. No new universal decoder correctness claim.

## Native test

`v4-fresh128.json`: original official verifier sampler/core, fresh seed 202612311449, 128 matched shots on source and V4, zero value, exclusive phase, raw phase, mask, or ancilla errors. Mean active T 315377.1171875→315375.484375 (209 total saved); score confidence interval not sufficient for official score at 128 shots. Single timing 1.1555→0.8914 seconds, not a robust latency claim. Historic 2048-batch matched execution attempted twice and OS-killed during other concurrent runs; do not report those as completed tests. A 512-batch matched replay is tracked separately.

Completed `v4-matched4096-b512.json`: same paired seed 301230112743, eight 512-shot batches (different sampling schedule than earlier 2048-shot batches). All 4096 shots per arm pass with zero value, exclusive phase, raw phase, mask, or ancilla errors and all output digests match. Mean active T 315390.236328→315388.864014, 5,621 total active gates saved; paired score 762508956130.7169→762505638329.6547 (0.0004351% improvement). Active instructions 457,306,799,302→361,755,937,424 (20.894% reduction), observed seconds 19.076→15.286 (~19.87% reduction, one sequential paired run, not general timing superiority). Streaming reaction depth 19,604 unchanged, max guard depth 14 (`v4-depth.json`). Not hosted leaderboard, not complete official CLI, not a fully repeated 102,400-shot V4 verification. V3's exact core and full-budget tested status remain distinct.

## Final full-budget native verification

The complete matched 102400-shot original sampler and native simulator run is now complete. Two predetermined batches3 and4 interrupted in concurrent testing were replayed on the exact same seed schedule and merged only after exact full seed verification. Same one pre-existing value failure, zero exclusive phase errors and zero classical-mask errors on both arms. V4 active T sum32,296,476,154; source32,296,623,488 (147,334 savings). Same score305,729,202,771.2106 as independently full-budget V3, source305,730,597,483.93854. V4/V3 output digests and T totals identical for all50 batches. See runs/decoder-gauge-r2/root/v4-verified102400.json. This completes the actual matched-budget promotion as a memory-oriented score tie, not physical hardware or hosted competition validation.

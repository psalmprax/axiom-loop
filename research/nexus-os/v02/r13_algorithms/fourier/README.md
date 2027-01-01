# R13 scoped Fourier optimization challenger

This is an additive classical simulator challenger alongside R12. R12 is preserved byte-for-byte, fetched from GitHub commit 200e90e43196603f658963a3c506bfc2fd177baf (source SHA256 1cfb722820a5f52943154e473727a62a8b21b84b3fef2d88469d8b059aa30954). No external geometry implementation is invoked: the factorization uses conventional separable Fourier characters and FFT butterflies, motivated by geometry-based compression. Not novel quantum algorithm discovery, physical quantum speedup, or quantum circuit resource reduction.

## Contract
Same parameter and receipt fields as R12: qft_opt([n,basis,inverse,probe]), QFT widths 1..8, inverse strictly 0/1; qpe_opt([t,num,den]), t1..8, 1<=den<=65536, 0<=num<den. Negative inputs rejected with exactly R12 error semantics. Results retain signed scaled integer amplitudes and probabilities at 1e9, norm, original conceptual H/CP/SWAP/X/qubit counts. QPE lower-index tie choice unchanged, including wrap. No arbitrary states/oracles.

Basis-state QFT factors into n separable phase vectors whose product is a single root of unity; this computes the requested probe without generating N amplitudes. QPE target is a known eigenstate |1>, so no target register needs expansion. Fourier register is prepared by tensor factor recurrence and inverse FFT. If num*N is divisible by den, orthogonality certifies a single exact outcome; returns that outcome without constructing state. Otherwise uses range-reduced Taylor root recurrence and normalized complex f64 arithmetic with numerical norm refusal. The direct host oracle compares full signed amplitudes—not merely observed probabilities. Approximate arithmetic aside from integer dyadic proof; not an unrestricted exact numerical theorem.

## Measured proof
- All 174,760 supported QFT basis/inverse/probe receipts match frozen R12 exactly.
- 160 fresh QFT full-column pairs, 20,400 signed direct trig oracle amplitude checks.
- 768 independent mixed dyadic/tie/nondyadic QPE distributions with 48,960 signed direct DFT oracle amplitudes; receipt equality across all.
- 510 exhaustive half-bin QPE tie receipts; 14 malformed/negative input rejections.
- 4 tests pass, no_std rlib builds. Oracle tolerances up to 4e-13.

## CPU performance
Final warm panel uses fresh seed, 32 inputs each width, 128 repeated receipt calls/input, alternating incumbent/challenger order, checks exact full receipts before timing, black_box prevents elision. Each family 32768 calls. Same Rust compiler and -O. QFT aggregate 90.236→3.336 ms, 27.05x; nondyadic QPE 229.238→56.948 ms, 4.03x; dyadic QPE 232.210→0.740 ms, 313.66x. Ratios of total times, not average ratios. Narrow-width QPE near tie (1.06x at t1), large-width QPE5.49x at t8. QFT widths1..8 2.65..104.99x. R13 exact dyadic branch trades generic simulation for analytic proof valid only for this known phase.

Cold panel independent processes: 96 inputs per family, same args per arm, alternating order; timer inside process around a single receipt call: QFT 1.020→0.030 ms sum (34.14x); nondyadic QPE1.379→0.393 ms (3.51x); dyadic QPE1.231→0.157ms (7.84x). Including process startup/IPC (Python wall clock), QFT 117.533→127.147ms (0.924x); nondyadic QPE115.970→109.948ms (1.055x); dyadic QPE111.840→119.224ms (0.938x). Thus process-inclusive acceleration not established. Timing is local, unpinned software/hardware performance, not universal; low-microsecond cold measurements include timer overhead. Historical pre-twiddle-reuse V1 timing preserved separately; no cherry-picking process losses.

Operation counts (conceptual algorithm loops, not CPU instruction count), example maximum 8 counting wires:
- QFT R12: 1024 pair H updates, 1792 complex controlled phase multiplies, 256 swaps, 256 norm samples; 28 phase root evaluations. R13 probe: one phase root evaluation, amplitude scale, analytical product norm, no statevector passes. R12 max 512-complex array (8192 bytes), R13 QFT probe constant storage.
- QPE R12: 4096 pair H updates, 4608 phase products, 512 QFT swaps, 256 X swaps, 512 norm samples, 36 root evaluations. R13 nondyadic: 255 prep products +1024 butterfly products+255 stage twiddle recurrence updates =1534 complex products, 1024 butterfly add/sub pairs, 256 scale and norm samples, 16 root evaluations. State array256 complex values (4096 bytes) plus Rust temporaries. R13 exact dyadic: integer arithmetic and receipt construction only.
- Original quantum gate counts unchanged. QFT eight-wire H8/CP28/SWAP4; QPE nine-wire H16/CP36/SWAP4/X1.

Reproduce: rustc --edition=2021 --test tests.rs -O -o fourier-tests && ./fourier-tests; rustc --edition=2021 --crate-type=rlib no_std.rs -O -o libfourier.rlib; rustc --edition=2021 -O bench.rs -o fourier-bench && ./fourier-bench > warm.csv; python cold_bench.py. The included r12-connector.rs is the frozen comparison source, not a replacement of live R12.

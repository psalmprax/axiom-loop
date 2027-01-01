# Bounded educational Shor period-finding

Native `shor(&[N, a, t])` supports only N=15 or21, coprime a in [2,N),
t=4..6 phase bits. A superposition of M=2^t phase rows and single initialized
work basis state |1> undergoes controlled modular multiplication permutations.
The work register dimension is the next power of two ≥N; the permutation fixes
out-of-range basis states. The supported initialized register state remains
one work-basis entry for each phase row, so the statevector is represented
losslessly as equal-amplitude sparse coherent rows, not independent samples.
The inverse QFT adds complex amplitudes for each shared work basis before
squaring and tracing out the work register. No measurement before interference.
Computed sine/cosine uses bounded Taylor evaluation (no native dependencies).
This is a numerical probability calculation, not an exact symbolic quantum
state or physical shot execution.

Classical post-processing uses continued fraction denominators, verifies a
proposed order by modular exponentiation, removes divisors to prove minimal
order, and attempts gcd(a^(r/2)±1,N) only for even verified orders. The output
reports a representative recoverable phase bin (prefers one with valid
factors), not a random outcome or a claim that the modal phase succeeds.
All phase bins contribute probability mass to separate verified order and
factor recovery totals. No unrelated classical factor search as fallback.
For N21 base4 order3 is odd and produces no factors; N15 base14 order2 gives
−1 at half-order and no factors. Both negative outcomes are retained, as are
low phase-resolution cases without order recovery.

Return tuple of 16 signed 64-bit integers:
0 N, 1 base, 2 phase width, 3 M, 4 smallest modal phase bin, 5 modal probability
ppb, 6 representative verified phase (-1 if unavailable), 7 its probability
ppb, 8 exact recovered order (0 if none), 9/10 factors (0/0 if unsuccessful),
11 total order-recovery probability ppb, 12 total factor-recovery probability
ppb, 13 total probability ppb, 14 work register width, 15 numerically nonzero
phase-bin count (threshold1e-14). ppb=rounded probability×1e9, not percent.
One argument count/type refusal code1; out-of-scope value code2; code3
normalization failure. Three arguments mandatory. The host harness is
for independent testing only; guest integrates algorithm.rs directly.

Example `[15,2,4]` returns verified r=4, factors3×5, factor-recovery
probability0.5. Example `[21,2,6]` returns verified r=6, factors3×7,
factor-recovery probability0.289109048. Factor extraction is not hardcoded.

Validation: 3 Rust unit tests; compiled native x86_64-unknown-none staticlib.
Independent dense complex work-register controlled permutations and NumPy FFT
plus exact Fraction reconstruction, actual modular-order oracle, independently
derived factors; all54 allowed inputs exhaustive over both composites and
all supported coprime bases/phase widths,2016 individual bins, max absolute
probability error2.22e−16; all16 output fields matched in all cases.32
factor-bearing runs,16 order-only runs,6 unresolved; 9 hostile argument
controls refused without altering result bytes. There is no hardware,
cryptographic-scale factoring, speedup, or universal Shor claim.

Reproduce:
```sh
rustc --edition=2021 --test algorithm.rs -o /tmp/shor-tests
/tmp/shor-tests
rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes harness.rs -o /tmp/libshor.so
python reference.py /tmp/libshor.so /tmp/shor-receipt.json
rustc --edition=2021 --target x86_64-unknown-none --crate-type staticlib -C opt-level=3 -C overflow-checks=yes -C panic=abort harness.rs -o /tmp/shor-guest.a
```

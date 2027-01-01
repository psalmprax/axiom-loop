# Shor R13 coherent residue-class reuse (bounded simulator)

Preserves R12 exact output ABI and error rules, calling
`shor_opt(&[N, a, phase_bits])` (N∈{15,21}, coprime a, phase bits4..6).
The frozen R12 source and independent dense oracle were downloaded at exact
GitHub commit 200e90e, matching SHA256 bc7e00e31b2d7f180a28aaef3c2e92553a29f65554390ede5b41424aaaaef630
and 50e6aa1424f4cb9cae26aea1e90fc8d06cffe97b0194b7446d4fade85200803c.
Neither is modified in this work.

The actual controlled modular multiplication sparse state is retained.
For each nonempty work register basis w, its coherent support positions
in the phase register M=2^t are checked to form an arithmetic progression
x_j=b_w+j*s_w, j=0..l_w−1. For each phase y, the full inverse-QFT
contribution has squared magnitude

    |Σ_j exp(-2πiy(b_w+j s_w)/M)|²
      = |Σ_j exp(-2πiyj s_w/M)|².

This identity cancels only a unit phase in an individual orthogonal
work basis contribution after coherent interference. It does not discard
relative phase between distinct phase rows within that basis. Distinct
work states are traced out by summing their squared amplitudes. Reuse
the root-of-unity sum across all groups with identical (s_w,l_w);
singleton stride is zero. Exact support checks ensure no original row
is omitted; any progression inconsistency refuses rather than quietly
drops support. Continued fractions, order proof and factor extraction
are unchanged from R12. Output fields documented directly in algorithm.rs.

Validation: 54/54 supported inputs, 2,016 individual probabilities, all
16 returned integer fields matched R12 and independent dense permutation,
FFT, Fraction reconstruction and modular-order oracle. Maximum absolute
difference 2.22e−16 from independent oracle; 5.55e−17 from R12.32
factor-bearing,16 order-only,6 unresolved runs preserved. Nine invalid
cases refused by both arms without output mutation. Three Rust unit tests
and x86_64-unknown-none static library compilation pass.

Repeated Fourier summation terms decreased from 96,768 to39,360 across
the 54 complete inputs (59.33%; every case reduced), not total FLOPs.
Group construction, root generation and classical post-processing still
have cost. Actual full matched Rust benchmark includes all those costs,
using black-box inputs and outputs, alternating arm order. Median of
21 first-sweep fresh-process pairs (54 calls per process) was
7,246ns→4,269ns per call (1.70x). Median of nine repeated-process
pairs (10,800 calls/process) was 7,162ns→4,030ns (1.78x).
The first sweep includes no prior warm-up but does not measure OS process
startup. Wall-clock timings are machine/load specific, not a guarantee.
All checksums and timing samples recorded in receipt.json.

This is a numerical software simulator optimization of phase-record
probabilities; no cryptographic-scale factoring, hardware speedup or
actual quantum gate reduction claim. It does not reconstruct the full
joint phase/work amplitude state, and cannot be substituted for an
arbitrary composed coherent unitary.

Reproduce with Rust1.85+ and NumPy:
```sh
rustc --edition=2021 --test algorithm.rs -o /tmp/shor13
/tmp/shor13
rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes harness.rs -o /tmp/libshor13.so
rustc --edition=2021 --target x86_64-unknown-none --crate-type staticlib -C opt-level=3 -C overflow-checks=yes -C panic=abort harness.rs -o /tmp/shor13.a
rustc --edition=2021 -C opt-level=3 -C overflow-checks=yes bench.rs -o /tmp/bench13
python reference.py /tmp/libshor13.so /tmp/bench13 /tmp/shor13-receipt.json
```

# AXIOM-Q R2: Exact minimum-bond chart for the same phase workloads

R2 takes the frozen 100k and 10M tensor circuits and changes their representation, not their target state. Previous 10M uses exact MPO gate applications with max bond four; this chart is exactly bond two, and all contiguous cuts are genuinely entangled. No approximation, numerical SVD, or unrestricted simulation claim.

## Exact geometric reduction

Write a triplet as bits (a,b,c), and p as preceding triplet's c bit. With ζ=exp(iπ/4), the prepared phase state is uniform in modulus, and has phase exponent c XOR (a b) +4(ab+bc+pa) mod 8. Source CCX changes the original T-phase index by XOR. At each triplet, the rank-two tensor chart is

- A(p,a,u) = 2^(-1/2) (-1)^(pa) δ(u,a);
- B(u,b,v) = 2^(-1/2) ζ^(v XOR (u b)) (-1)^(u b+b v);
- C(v,c,w) = 2^(-1/2) δ(v,c)δ(c,w).

The incoming leg at first site is scalar p=0; the final tail A absorbs last c and has scalar outgoing leg. The two virtual indices select physical bits, so contraction reproduces source amplitude exactly. Apply the same final local H only on C. All source gates (including 3,333,333 CCX) are represented by exact local chart fusion, not claimed physically removed. Independent local identities on incoming/outgoing bit pairs cover the entire repeated circuit. Source gates represented in 10M: 29,999,998; actual R2 updates: 10,000,000 pre-chart sites, then 3,333,333 post-H site updates.

Rank-two chart is optimal in maximum contiguous bond: every cut has exact rank-≥2 Gram witness and explicit chart has max bond2. This does not give a general Toffoli lower bound. One conservative obstruction applies only to diagonal affine parity-phase circuits on original bits: c XOR ab = c + ab -2abc has cubic coefficient -2 mod8, whereas integer weighted parity phases have cubic coefficients divisible by4. Such circuits alone cannot reproduce it, absent extra non-diagonal operations, nonlinear controls, alternate ancilla/interference or other resources.

## Actual results

| Metric | Frozen 10M MPO (bond4) | New 10M chart (bond2) |
|---|---:|---:|
| Max representational bond |4|**2**|
| Uninterned logical local tensor array bytes|6,826,665,856|**2,559,999,744**|
| Tensor templates |15|**7**|
| Environmental templates |13|**10**|
| Source logical gates (same state)|29,999,998|29,999,998|
| Entangled contiguous cuts|9,999,999|9,999,999|
| Peak native RSS bytes|31,719,424|31,719,424|
| Measured nonuniform conditionals|3,333,333|3,333,333|
| Actual sampled bits|10,000,000|10,000,000|
| Sample digest|534f428d...|**identical**|

The R2 native chart has about 62.5% fewer logical coefficient bytes and half the maximum bond. In the actual already-interned 10M executor the peak RSS is unchanged; do not equate logical array storage with observed process memory. Native build and conditional sampling are faster; all timed stages and old/new wall clock totals are in the source-bound receipt. R2's exact conditional comparison precomputes the first 60 binary digits of (2±√2)/4 using integer square root bounds, then consumes exactly the first differentiating RNG bit, matching the old interval comparator. Uniform conditional probabilities consume one bit. Other probability classes or failure to resolve within cap are refused, not approximated.

The 100k original pre-H circuit and local-H-at-50000 circuit were independently replayed. Both original archived Python Random SHA256 transcripts match, and native SplitMix runs validate a fresh interference seed. The 10M sample is independently regenerated from the original phase formula and compared across all ten million actual bytes.

Independent cyclotomic checks: 100 fused block basis identities (including H), 173 transfer entries, 42 conditional weights, three local Gram witnesses and 20 amplitude entries. Fresh small dense verification checks 3,120 full amplitudes over all three H-placement cases. Actual native chart tests all 9,999,999 contiguous cuts at 10M and every cut on the two original 100k forms. The full 10M amplitude contraction checks the same two pre-H amplitudes and the post-H all-zero amplitude as frozen run.

## Reproduction (from this directory)

This directory intentionally reuses previously tested arithmetic/transfer compiler, dense oracle and transcript oracle in qos100k/tensor. No modification to frozen sources.

    python compile_rank2.py
    g++ -O3 -std=c++17 rank2_stream.cpp -o rank2_stream
    ./rank2_stream tables.txt 10000000 20261231155123 sample10m.bin all layout.txt >run10m.log
    ./rank2_stream tables.txt 100000 20261231155123 sample100k.bin none layout.txt >run100k.log
    ./rank2_stream tables.txt 100000 20261231155123 sample100k-single.bin single layout.txt >run100k-single.log
    ./rank2_stream tables.txt 100000 9 sample100k-fresh.bin single layout.txt >run100k-fresh.log
    python verify_rank2.py
    python replay_100k.py
    python receipt.py

Specialized native chart supports this exact connected phase-state family and terminal all/none/single H mode; unsupported width or missing local table entry refuses. Generic prior MPS remains available for other admitted circuits. Raw samples/state arrays and compiled binary are not required in GitHub; validation archive can preserve them separately.

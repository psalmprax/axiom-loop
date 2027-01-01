# Exact binary CSS BCH endpoint-memory rate bound

Campaign `6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116`.
Custom exact construction in this adapter, not an upstream AXIOM-GTC
algorithm. Comparison imports actual earlier LOOP QOS graph-memory source
and binds its exact source/receipt SHA. Independent APEDP field, root-space,
distance and logical pairing audit is separate.

## Matched model and limitations

The earlier d13 model has 13 independent X and Z data-error mechanisms at
p=1/1000 per physical data wire and one terminal readout flip in the
measured basis. Actual pinned prior generated Stim circuits confirm 14
relevant error mechanisms on **every** final data wire (13 data rounds
plus one terminal measurement flip), plus 13 rounds of noisy syndrome
ancilla readouts. Both use ideal encoded-state preparation, gates and
reset. This alternative ignores all intermediate syndrome readouts; under
the ideal Pauli memory model, no classical readout flip changes the
stored data state, and no syndrome-conditioned correction is performed.
The destructive endpoint error therefore has exact independent probability
`p0=(1-(998/1000)^14)/2`. Opposite basis faults do not change the particular
basis readout. Both tests separately consider X or Z memory, exactly as
the comparison does. **Not active fault-tolerant repeated correction,
arbitrary live quantum state processing, correlated/gate noise, or
hardware deployment evidence.**

## Construction and exact proofs

Construct primitive binary BCH parity checks over GF(2^m) from odd
root exponents 1,3,...,2t-1. Verify all nonzero field powers are distinct,
all field inverses, and exact row-space coverage of consecutive roots
1..2t using Frobenius. Exact H H^T=0, rank r, k=n-2r; logical X/Z
basis complements have full dual pairing. Native exhaustive syndrome
table for all masks weight≤t proves unique correctable syndromes and
replays every packed mask. Any nonzero kernel word of weight≤2t would
be XOR of two such masks with identical syndrome, impossible. Each
native weight-(2t+1) kernel witness is independently checked outside H's
row span, so code CSS distance exactly 2t+1 for these component codes.

The native n127,t4 table has 10,676,129 entries, no duplicate syndromes,
85,409,044 bytes. Deliberate duplicate-column mutation refused. All seven
matrices and distance receipts persisted; tables can be regenerated.

Concatenate an n-outer code across n disjoint inner blocks, independently
for each corresponding inner logical coordinate. Total n and k multiply.
The inner check count n_outer*(n_inner-k_inner) plus encoded outer check
count k_inner*(n_outer-k_outer) equals total n-k. Exact dual pairing
proves commuting independent encoded outer generators modulo the inner
stabilizers. A nontrivial outer logical support has ≥d_outer nonzero
inner logical blocks, each of weight ≥d_inner, yielding the inductive
distance product lower bound (not exact concatenated distance).
For each chosen logical output coordinate, outer input errors across
separate physical inner blocks are independent, even when different
logical lanes inside one block are correlated. Minimum syndrome lookup
corrects all ≤t errors, so mark any higher weight as failure for that
logical coordinate. If each input marginal ≤q, couple to independent
Bernoulli q to bound failure by the monotone Binomial(n,q) tail >t.
Exact integer numerator/denominator arithmetic, complement and direct
tail independently compared, upward rounding to scale 10^80 at every
level. Union over target logical lanes and two bases assumes no
independence between output logical lanes.

## Exact bounds and actual selected endpoint simulation

| 10M logical target | Modeled data + all syndrome ancillas | Both-basis upper (probability, not %) |
|---|---:|---:|
| Campaign d13 baseline | 3,370,000,000 | 0.0003637945117333623 |
| Mixed BCH31/63/127/127 | 367,244,874 | 0.00001902788732091224… |
| Steane + BCH127 twice | 437,997,760 | 0.00029033072819744968… |

Mixed code six aggregate blocks, each n=31,499,937 and k=1,792,395,
capacity10,754,370 including padding, 188,999,622 data and178,245,252
syndrome ancillas. Full padded capacity union bound 0.000020463294056739897…
also passes. Component codes [[31,11,5]], [[63,27,7]], [[127,71,9]],
[[127,85,7]], aggregate distance lower product2205. The simpler Steane
profile uses 1,984 blocks n112,903/k5041 and capacity10,001,344.

Actual C++ per-data-bit effective parity draws and recursive final
CSS syndrome lookup decoded all logical capacity, target10,000,000,
separately in X and Z. Each basis actually sampled188,999,622 bits,
2,611,823/2,612,618 raw parity errors; zero observed final target or
unused logical errors. Intermediate noisy checks are correctly
marginalized because unused; sampling quantizes p0 downward by <2^-64,
but exact bound uses rational p0. One adverse tile at p_eff=0.05
had897,337/1,792,395 logical errors. Zero observed is not evidence of
the tiny claimed error bound; rigorous tail proof is the evidence.
No independent-lane simulation assumption is used inside a tile.

## Important cost tradeoff

All independent syndrome ancillas counted conservatively even though
decoder ignores intermediate outcomes. If actually extracting every
stabilizer with one ancilla and direct CX gates per round (no routing,
no optimization), mixed profile's exact constructed check weights
imply 25,974,530,344,152 CX over13 rounds, max check weight1,632,960.
Simpler profile 586,355,328,000 CX, max check weight12,096. Earlier
surface d13 source has8,112 CX/logical duration =81,120,000,000 CX
for10M. Thus the qubit/error bound is strictly better, but naive active
syndrome extraction would be much worse. Since intermediate readouts
are unused, they need not be executed for this fixed-duration ideal
endpoint benchmark; the overhead allocation remains conservative.
Encoded preparation cost, routing, arbitrary gates, high-weight check
scheduling and circuit-noise faults unpriced. **Do not promote this as
a universal live quantum memory replacement.**

## Reproduce

```sh
python qos-nexus-qec/rate-bound/bch_codes.py
g++ -O3 -std=c++17 qos-nexus-qec/rate-bound/bch_native.cpp -o qos-nexus-qec/rate-bound/bch_native
# Generate decoder text from matrix JSON with export_decoder.py:
python qos-nexus-qec/rate-bound/export_decoder.py
for tag in n7-t1 n31-t2 n63-t2 n63-t3 n127-t2 n127-t3 n127-t4; do
  qos-nexus-qec/rate-bound/bch_native build qos-nexus-qec/rate-bound/output/$tag-cols.txt qos-nexus-qec/rate-bound/output/$tag-table.bin >qos-nexus-qec/rate-bound/output/$tag-distance.json
done
# Exact p parity sampling threshold:
for b in x z; do
  seed=2027010101; [ "$b" = z ] && seed=2027010102
  qos-nexus-qec/rate-bound/bch_native run qos-nexus-qec/rate-bound/output mixed "$b" 6 254923820937480855 "$seed" 10000000 >qos-nexus-qec/rate-bound/output/mixed-10m-$b.json
done
qos-nexus-qec/rate-bound/bch_native run qos-nexus-qec/rate-bound/output mixed x 1 922337203685477580 2027010103 1792395 >qos-nexus-qec/rate-bound/output/mixed-adverse-x.json
qos-nexus-qec/rate-bound/bch_native build qos-nexus-qec/rate-bound/output/duplicate-column-negative.txt /tmp/bch-negative-table.bin >qos-nexus-qec/rate-bound/output/duplicate-column-negative.json
# Expected negative control exit 2.
MPLCONFIGDIR=/tmp/mpl-qec-bch python qos-nexus-qec/rate-bound/rate_bound.py
qos100k/venv/bin/python -m pytest -q qos-nexus-qec/rate-bound/test_rate.py
```
Binary lookup tables are reproducible and omitted from lightweight bundle
if desired; table SHA256 and exact entry counts are in final receipt.

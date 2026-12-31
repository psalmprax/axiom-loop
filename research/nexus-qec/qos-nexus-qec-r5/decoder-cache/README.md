# Exact sparse order3 dispatch and persistent unlabeled cache
Separate R5 performance extension, campaign
f98df877d33d4c09769c70c07ba445105d7e71d52ca947d010db630be5d1b588.
Original sealed decoder and its 2M-shot receipts unchanged. Same exact
categorical 0/1/2/3 physical-location masses, not new inference accuracy
or a physical noise guarantee.

## Exact parity partition
In XOR group ring, A=Σf_i, B=Σf_i², C=Σf_i³. Original E3=(A³−3AB+2C)/6.
For a nonzero query q, choose any bit h where q_h=1; split A=A0+A1
by that bit (and B=B0+B1). Because the XOR parity is odd,
A³(q)=3(A1 A0²)(q)+(A1³)(q).
For each a in A1, q xor a has bit h zero, so
A0²(q xor a)=A²(q xor a)−A1²(q xor a) (mixed product has odd bit).
Thus A³(q)=Σ_{a∈A1}A(a)[3A²(q xor a)−2A1²(q xor a)].
Also AB(q)=Σ_{a∈A1} A(a)B(q xor a)+Σ_{b∈B1} B(b)A(q xor b).
Precompute sparse per-bit lists and A1²; choose set bit minimizing list
work, based solely on signature structure. Query0 uses full convolution;
original exact popcount-zero shortcut preserved. Algebraic identity,
not fitted ranker, no dropped support. Exact masses verified against
original on every holdout unique query, including both logical classes.

## Persistent cache
Cache constructed from 100k fresh warmup packed syndrome rows; observed
logical values discarded and never used by mass construction or key selection.
Stores exact order2/3 masses in canonical JSON, model ID binds actual
circuit SHA, exact physical categorical catalogue SHA, denominator/order,
and fast source SHA. External SHA256 pins content; mutated cache refused
and mismatched circuit refused. This is hash integrity with trusted
external anchor, not signed or adversarially secure if attacker controls
both anchor and all artifacts. Cache misses compute exact same masses
with sparse kernel; no unverified fallback if mass lookup fails.
Original correlated fallback still applies only if both logical masses
zero (same as R5). Optional cache not required for fast kernel.

## Fresh matched performance
125k holdout d5 stressed Z full noisy circuit, fresh independent seeds.
102,547 unique syndromes, all integer mass rows identical original/fast/
cache; 82,794 warmup entries, 5,075 distinct holdout hits and 25,084 shot
hits; 3,696,100-byte cache. Cache misses97,472, high novelty limits cache
benefit. Exact sparse work14,168,484 probes vs original313,740,694 full
signature iterations (different units, not identical FLOPs).
Actual observed failures: correlated647, order2 646, order3 645;
order3 vs correlated p=.4278, vs order2 p=.5: not significant; old/new
order3 prediction bytes exactly identical.

| Same holdout posterior evaluation | Wall seconds |
|---|---:|
| Original query (native+process overhead) | 34.0383 |
| Sparse cold query | 2.9380 |
| Sparse cached query | 3.0144 |
| Original incl catalogue/group/classify | 34.8035 |
| Sparse cold incl catalogue/group/classify | 3.7032 |
| Cache first warmup+load+holdout | 8.2803 |
| Cache amortized holdout, preloaded catalogue/cache | 3.6008 |

Exact sparse dispatch is 11.59× faster for the query stage, 9.40×
including catalogue/group/classify on this actual matched local run.
Correlated MWPM fallback separately .7546s, common to original and fast;
including fallback makes actual comparison35.5581s→4.4577s (~7.98×).
Fast exact posterior remains slower than correlated alone, and no new
accuracy gain over prior exact order3. Cache query is slightly slower
than sparse cold query on this high-novelty panel; warmup makes first
request worse. Do not promote persistent cache as default. The sparse
kernel is a verified same-result local acceleration candidate, timing
not universal.

Run:
```
g++ -O3 -std=c++17 qos-nexus-qec-r5/decoder-cache/fast_order3.cpp -o qos-nexus-qec-r5/decoder-cache/fast_order3
PYTHONPATH="$PWD/qos-nexus-qec-r3/circuit/deps" python qos-nexus-qec-r5/decoder-cache/cache_study.py
PYTHONPATH="$PWD/qos-nexus-qec-r3/circuit/deps" python -m unittest discover -s qos-nexus-qec-r5/decoder-cache -p test_cache.py -v
```
Independent brute distinct-location polynomial tests, exhaustive parity
partition tests, actual model/cache miss and tamper checks, and exact
API comparison. Optional callable `api_fast.decode_fast(c,ds,cache_path,
cache_sha256)` requires same supported circuit contract as frozen
original; omit cache path/pin for cold sparse exact inference.

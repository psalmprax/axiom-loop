# R3: exact GF(4096) chart uniqueness and tensor quotient

R2 analytically enumerated nonzero scales, 12 Frobenius powers and all 12!
coordinate orders. Its 23,538,138,624,000 labels were not proven distinct as
maps. R3 proves that they are distinct **linear maps in the supported field
basis**, and then constructs a genuinely smaller exact quotient for a new
ordered two-input tensor space.

## Linear-map theorem

Work in GF(2^12) with polynomial 0x1053 and polynomial-coordinate basis
(1,x,...,x^11). Let C(k,a)(u)=a*u^(2^k), with nonzero a, and let P be a
coordinate permutation. The semilinear charts form a group. If
P1 C(k1,a1) = P2 C(k2,a2), then C(k1,a1) C(k2,a2)^(-1) is a coordinate
permutation. Such a chart must send 1 to a one-hot vector, leaving exactly
12x12=144 possible charts. Testing every basis image proves that the
intersection contains only the identity. Thus equality forces the chart and
permutation to agree.

Independent confirmation enumerates all 49,140 charts and finds distinct
unordered row signatures and unordered column signatures. The latter also
supports exact inverse decoding for permutations applied before a chart.
All 589,680 basis images were separately computed with carryless polynomial
multiplication followed by polynomial long division, then compared to R2.

The theorem concerns maps, not native circuit equivalence, gate counts or
optimal hardware implementations.

## Bilinear-map quotient

Consider the ordered-input function

    B(u,v) = a*b * (P u)^(2^k) * (Q v)^(2^l).

The order acts before the exponentiation and is the order of the input basis
vectors; output coordinates are fixed. Let c=a*b. There are exactly 4095
scale splits (a,b) for each nonzero c, and every split produces the same
bilinear map. Conversely, if two maps are equal, restricting each leg to a
nonzero basis element shows that the other leg agrees up to nonzero scale.
The preceding group intersection proof forces equal Frobenius powers and
permutations, and one nonzero entry then forces equal c. The recovered
representative is unique for ordered input roles.

    raw pair labels = (4095*12*12!)^2
                    = 554,043,969,882,640,613,376,000,000
    quotient maps   = 4095*(12*12!)^2
                    = 135,297,672,743,013,580,800,000

The quotient reduces duplicates by exactly 4095-fold, **not** by merging
left/right argument roles, or by claiming every mathematical map has a
distinct physical circuit cost. A commutative swap generally transposes the
tensor and is not identified under the ordered contract.

The implementation has random access to the quotient rank space using mixed
radices and exact Lehmer permutation ranks. To recover a representative from
a given tensor, recover both chart/ordering signatures from its first row and
column, solve the nonzero product scale, then validate all 144 coefficients.
Interior tampering that leaves both recovery slices unchanged is rejected.

## Executed verification

* 20,000 distinct full linear-map rank/matrix roundtrips.
* 100,000 distinct full quotient rank roundtrips.
* 2,050 full bilinear tensor rank extractions and 295,200 independent raw
  tensor coefficient comparisons.
* 16,380 scale splits, exhausting all 4095 splits of four representatives.
* 2,050 interior tamper controls rejected; role swap preserved.
* 1,000,000 actual shard boundary checks over the analytical quotient space:
  no gaps or overlaps. This is a count of boundaries, **not** evaluated maps.
* 12 separate local processes contended for four disjoint intervals. Four
  leases won, eight duplicate claims were refused, and 32 actual full tensor
  evaluations were committed and independently replayed.
* Deterministic resume after ledger reopen: seven additional tensors after
  checkpoint cursor five; 12 distinct tensors total; exactly the same digest
  as uninterrupted work. Three stale actions and a corrupt checkpoint were
  refused.

This is local SQLite fencing and exact rank-space mutual exclusion, not a
claim that remote multi-host workers are deployed or physical execution
cannot repeat after a crash. No complete decoder or competition result is
claimed.

## Replay

From repository root:

```sh
python -m axiom_loop.nexus.partition_upgrade > partition-receipt.json
NEXUS_R3_PARTITION_RECEIPT=partition-receipt.json python -m unittest discover -s tests -p test_nexus_r3_partition.py -v
```

All result fields distinguish analytically covered maps from actually
evaluated labels, matrices, tensors and shard boundaries.

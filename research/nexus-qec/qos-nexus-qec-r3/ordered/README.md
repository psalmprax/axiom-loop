# R3 existing-catalog ordered endpoint-memory fallbacks

Campaign `c4fcff248e1556737a49b9c2fec4b21dc46d56c57b142f15199d270af68b3339`.
Exactly the existing 37 component dimensions in the restored R2 extended
catalog, m3..9, matching its source-derived cyclotomic root sets. No new
shortened/asymmetric code families. Selected actual components instantiated
using frozen R1 BCH generator and R2 primitive polynomials, logical fixture
format and algebraic Berlekamp-Massey/Chien decoder. Existing component files
reproduced byte-identically wherever available. All newly instantiated
matrices from already listed catalog dimensions, not a new code family.

## Stronger whole-block tail proof

An inner aggregate block is bad if **any** logical readout bit is wrong in
the given basis. These block events are independent across disjoint physical
child blocks, although logical lanes within a child may be correlated. If
at most t child blocks are bad, each corresponding logical coordinate of
the outer BCH code sees at most t bit errors. Every lane is then corrected,
so the entire parent block is good. Inductively the parent bad-event
probability is bounded by the monotone Binomial(n,q) tail >t. The memory
uses 13 independent physical data-error windows plus final noisy readout,
p=1/1000; intermediate syndrome outcomes ignored, ideal prep/gates/reset.
Union over the aggregate tiles and two separately measured bases, **not
the number of logical lanes**. This includes all padding. The earlier
per-lane union is valid but far looser; its inability to reach target at
the old footprint is not a no-go under this stronger proof.

## Certified homogeneous ordering

Exact interval DP over (n,k,depth) products of all 37 R2 code dimensions:
monotonic tail recurrence makes the smallest child q dominate larger q for
the same product. Separate directed lower/upper rounding brackets the
exact minimum q over all orderings. Partial aggregate cost 2n−k and
continuous footprint lower bound N(2n−k)/k can only increase with further
components, giving exact safe prunes. All feasible lengths exhausted
(depth5 empty under cap88,489,917). Actual13,449 DP transitions represent
27,293 feasible ordered prefixes; 982,585 ordered prefixes rigorously
cost-pruned (not individually executed). Exact lower bounds prove the
minimum homogeneous whole-tile footprint meeting the whole-block target.

Selected 511t15→511t12→63t1. Three tiles n16,450,623/k3,625,845,
capacity10,877,535, data49,351,869 plus modeled ancilla38,474,334 =
**87,826,203**, savings663,714 vs R2. Exact joint target plus padded
upper **6.3854601784712839305571163381457647e−15**. Revised R2 whole-block
bound is smaller, but this meets target with a lower footprint: a
tradeoff, not domination in both metrics. Actual native 9,300 correctable
sampled controls and1,800 overcapacity controls. Full 10M logical readout
each basis, every49,351,869 effective physical sample, zero target/padding
errors. Adverse p_eff=.05 gives1,810,992 errors in one tile.

Sealed receipt:
`output/whole/ordered-whole-receipt.json`
SHA `2cc9bff26739b3222fd7ffe5547e47a22984a527f7c590bcd6a2f7b9545795ac`.

## Heterogeneous packing of pure ordered profiles

Exploratory floating MILP proposes disjoint whole tiles; exact rational
verification validates this selected packing, **not a proof of global
mixed optimality**.

| Tiles | Component sequence | Capacity per tile |
|---:|---|---:|
|21|127t7→511t10|9,599|
|20|127t7→511t11|9,077|
|1|511t15→511t11→31t1|1,584,093|
|1|511t15→511t12→127t1|8,033,735|

Capacity10,000,947; data43,917,895 and modeled independent check ancillas
33,916,948 = **77,834,843** total. Exact whole-block union (target and all
padding) **9.9177669101992216294843342890863e−14**, meets 1e−13 target.
Actual native all four groups ×both bases, every43,917,895 data sample
per basis, target10M each, no final target or padding errors. Independently
sampled native correctable and overcapacity controls and adverse-noise
replay persisted. Sealed receipt:
`output/mix/ordered-mix-receipt.json`
SHA `c2c536321019bec814ecabc7c40d663d93412981ec0349e2eb00e12cb8a7562e`.

## Conservative earlier result retained

`output/search-exact.json` used the old per-lane union. It proves no
homogeneous ordering met that *conservative recurrence/union* under
88,489,917, and minimum117,106,891 under relaxed cap120M, with actual
native fallback evidence in output root. Superseded as an admission
criterion by the whole-block induction above.

All memory bounds are destructive endpoint scope only; no live active
fault-tolerant correction, arbitrary coherent computation, circuit-level
gate/readout/reset faults, correlated noise, or hardware claims. Full
syndrome ancillas included conservatively even though intermediate
readouts ignored; high-weight check extraction, preparation and routing
remain impractical/unpriced. Receipts include naive direct stabilizer
extraction counts and max check weights. Zero observed errors is not
the mathematical proof of the tiny certified probabilities.

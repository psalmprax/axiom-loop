# R5: exact physical layout rank space and native compiler reuse

R4 prunes identical sorted rank-one decomposition multisets under an exact
autotopism stabilizer. R5 additionally handles **three independent 12-wire
permutations** on the two input legs and output leg of the actual
GF(4096) tensor, under the explicitly unweighted all-to-all gate count
and wire dependency-depth cost contract.

## Layout injectivity

The pinned physical tensor is T(u,v)=(L u)*v, where L is the actual
invertible left coordinate basis and the right/output legs use polynomial
coordinates. A layout (P,Q,R) gives R^-1 T(Pu,Qv). Suppose two ordered
layout triples give the same physical tensor. Conjugating the relative
left permutation by L gives additive bijections A,B,C over GF(4096)
satisfying A(x)B(y)=C(xy), with B,C polynomial coordinate permutations.

Let a=A(1), b=B(1). Restrict x and y to 1 to obtain

    A=aσ, B=bσ, C=abσ,

where σ is an additive multiplicative unital field automorphism, hence a
Frobenius map. The R3/R5 exhaustive 144-chart intersection certificate
proves that the polynomial coordinate permutation group intersects the
semilinear group only in the identity. B and C being identities force
a=b=1 and σ=id; A is also identity. Therefore all relative permutations
are identities. The three layout orders are injective as ordered physical
tensors.

For each fixed layout, sorted decomposition term multisets are distinct
exactly modulo the R4 stabilizer H. Mixed-radix random access over

    (H\G) × S12 × S12 × S12

is a disjoint rank space of physical tensor/decomposition states. It is
not an enumeration of distinct optimized gate lists. Individual plan
cardinalities are exact; aggregates are tagged by immutable physical
source plans and do not claim cross-plan uniqueness.

## Covariant compilation

The native compiler is invoked on a canonical physical basis and exact
autotopism representative. Apply the inverse of the requested wire
permutation to every emitted wire index, then independently certify the
requested tensor, complete dirty-target ANF, and unchanged width,
unweighted gate counts and wire dependency depth.

The cache key includes the physical base tensor, exact rank-one factors,
recomputed stabilizer, native executable SHA-256, seed, trial budget, and
cost contract. Each cache receipt binds the canonical term multiset and
exact gate artifact hash/resources. A fenced local SQLite ledger admits
one canonical native compilation per key; duplicate layout claimants
cannot run another copy. Tampered receipts, stale factor stabilizers,
wrong layouts, and hardware-specific cost contracts are refused.

Crucially, the conventional native heuristic run *directly* on permuted
coordinates is not assumed to be equivariant. Its output resource costs
are evaluated separately; canonical reuse can win, lose or be mixed.
No physical topology, weighted cost, scheduling or universal speed claim
is made.

## Executed study

- 100,000 actual rank roundtrips; 2,048 actual full physical pairs;
  294,912 independent coefficient comparisons; 512 distinct chart term
  states at the fixed layout; 2,000,000 actual shard-boundary checks.
- Exact plan-tagged raw label space:
  44,231,324,674,022,777,672,014,233,600,000,000.
- Exact plan-tagged physical tensor/decomposition quotient:
  29,487,549,782,681,851,781,342,822,400,000,000.
- Canonical compiler search space: 268,304,400 across the two plans.
  Each layout orbit has (12!)^3 = 109,903,340,320,478,724,096,000,000
  labels. These analytical counts are not actual evaluations or agents.
- 96 actual concurrent labelled cache requests: 12 fenced winners,
  84 duplicate claims refused. Reference equivariant arm repeats all
  96 canonical invocations; cache arm executes only 12 with 8,064 native
  trials avoided at equal labelled coverage.
- 96 exact lifted gate digest matches and 38,400 literal gate replays.
  All dirty-target ANFs verified.
- 48 direct physical native calls: the equivariant arm was Pareto better
  on 16, worse on 16, and mixed on 16. Thus the cache avoids redundant
  compilation but does not establish a universally better gate schedule.
- Changed actual rank42 label1 factor list recomputed H=1 rather than
  previous H=3; previously aliased states separate and old cache rejected.

Replay from repository root:

```sh
python -m axiom_loop.nexus.partition_r5 > partition-r5-receipt.json
NEXUS_R5_PARTITION_RECEIPT=partition-r5-receipt.json python -m unittest discover -s tests -p test_nexus_r5_partition.py -v
```

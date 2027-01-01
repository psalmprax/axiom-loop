# R6: two exterior directions, exact Grassmannian and supported-pair pruning

The actual R5 GF(4) outer rank-14 multiplication decomposition provides a
14-dimensional rank-one matrix span W within 36-dimensional matrix space.
R6 studies the 22-dimensional residual quotient after W. The pinned outer
seed is independently regenerated from the existing SCIENTIA-X source in
the integrated entry point, and the 36 GF4 multiplication basis pairs are
verified by that prior exact source adapter.

## Two-plane rank and mutual exclusion

For each increasing pivot pair i<j, a unique two-row RREF has n-i-2 free
GF4 coefficients in the first row and n-j-1 free coefficients in the second.
Enumerate pivot blocks and base-four digits; this is a bijection with

    [22 choose 2]_4 = 1,719,361,165,673,650,598,858,661

two-dimensional subspaces. There are exactly 180 ordered vector bases per
plane (the order of GL(2,4)). Exhaustive small dimensions 2,3,4 verify all
180 aliases per plane; 50,000 full-space rank/unrank samples and one million
actual partition boundaries provide bounded implementation evidence.

In the actual residual catalog there are 1,820,943 nonzero projective
directions, after a complete independent native enumeration of all
1,863,225 rank-one factor pairs (20 internal points). There are
1,657,915,794,153 unordered supported direction-pair labels, or
29,842,484,294,754 ordered nonzero-scaled labels. These label counts do
**not** equal unique supported planes or executed agents.

Every two-plane over GF4 has exactly five projective points. Intersect
with the full actual residual catalog, and assign the plane to the
lexicographically least occupied pair. This map is independent of which
alias discovered the plane. The same proof holds relative to an explicitly
declared subset; arbitrary subset restrictions are not assumed universal.
Actual pair rank/unrank uses a triangular indexing bijection. One million
pair partition boundaries were checked, with zero omissions or overlap.
Actual 2,075 supported aliases and 37,350 ordered scaled aliases were
separately verified.

The complete native residual catalog uses a compact 22-coordinate
representation and exact normalized W tags. A full record digest is
independently reproduced. All 20 internal records and 4,096 sampled
external records were compared to a separate Python matrix reduction
implementation.

## Sound per-plane lower bound

For a fixed plane choose any two independent reference exterior lifts.
Subtract their exact GF4 residual coefficients from every other actual
external rank-one lift in the five supported buckets. These differences
span exactly

    K = span(all available exterior rank-one lifts) ∩ W.

Any selected exterior set spanning two quotient directions contributes a
kernel K' contained in K. The actual internal W rank-one points belong to
eight disjoint blocks (five singleton blocks and three 3-dimensional
blocks). For each block, project every target output slice and projected K
into that block. Exhaust all local internal point spans and find the
minimum number required to cover the local projected targets modulo
projected K. This is a relaxation because internal cover of every block
is necessary but not sufficient globally. Their sum L lower-bounds the
internal term count. Two exterior terms are necessary, hence L+2≥14
excludes rank≤13 in this particular two-plane. If K=0 the bound is 16.

Actual sampled results, **not an exhaustive global rank claim**:

| Panel | Distinct evaluated planes | Soundly pruned |
|---|---:|---:|
| Uniform supported pair | 100,000 | 99,958 |
| Shared/shared residual pairs | 11,999 | 10,300 |
| Structured fixed-factor rank-one lines | 1,999 | 1,984 |

A separate complete selected workflow uses the 358 directions having at
least five actual rank-one lifts. All 63,903 selected unordered pairs
were visited; exactly 62,906 owned planes and 997 redundant pair aliases
were identified. All 933,781 actual external lift records were accounted
for. The simple relaxed lower bound rules out 130 of these deliberately
rich lines; remaining planes require the independent geometry rank
feasibility solver. Lower-multiplicity supported pairs outside the selected
subset remain outstanding.

## Dependent geometry completeness

The separate dependent wrapper consumes exact 602 and 603 results and
the actual 603 two-lines artifact. It verifies the artifact commitment,
regenerates the full catalog, checks all 62,906 owners and all 933,781
point records against the independent catalog, and recomputes every
kernel rank and block support. It also compares the ordered complete owner
sequence commitment against 602. This independently verifies that the
selected geometry solver was given every distinct selected plane and all
its available rank-one points; the rank feasibility work itself is owned
by the geometry worker.

No full decoder, universal tensor-rank optimum, physical-speed claim or
exhaustive enumeration of the analytical search space is established.

Standalone replay (from repository root, pinned companion checkouts):

```sh
python -m axiom_loop.nexus.partition_r6 --repo-root /path/to/companions > part-r6.json
NEXUS_R6_PARTITION_RECEIPT=part-r6.json python -m unittest discover -s tests -p test_nexus_r6_partition.py -v
```

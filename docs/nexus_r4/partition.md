# R4: exact autotopism orbit reduction of real decompositions

R3 proved uniqueness of chart maps and a scale quotient on ordered bilinear
maps. R4 instead prunes **actual decomposition search**, because mathematical
function equivalence alone cannot establish equal compiler resource costs.

Use the prior GX42 rank-one decomposition payloads from the immutable
geometry R2 baseline fixture used by R3. Convert left coordinate masks to
the polynomial field basis and then both parity masks to absolute-trace
coefficients. The field table confirms that 2 generates the 4095 nonzero
elements and that the trace pairing is bijective. Each rank-one term is now
a triple (l,r,o) of logarithmic coefficients.

Let a group element (a,b,k) encode multiplication by 2^a, 2^b on the two
input charts followed by Frobenius k; its output chart uses product scale
and the same Frobenius. Transport a decomposition by precomposing both
input charts and applying the inverse output chart. With q=2^k modulo 4095,
the logarithmic triple becomes

    (q^(-1)(l+a), q^(-1)(r+b), q^(-1)(o-a-b)) mod 4095.

Every transformation preserves the original bilinear map, but the terms
and compiler costs may vary. Equality of **sorted full rank-one term
multisets** is stronger. Fix one anchor triple (l,r,o). To match a target
(L,R,O) and Frobenius k, solve a=q L-l and b=q R-r. This covers every group
element stabilizing the term multiset; verify all terms after the anchor
output check. Only 12*42=504 candidate mappings need consideration instead
of enumerating 201,228,300 transformations.

Actual stabilizers:

- Label 0: identity; 201,228,300 distinct term multisets.
- Label 1: diagonal scales 2^0, 2^1365, 2^2730 at k=0;
  67,076,100 distinct term multisets.

The group acts on the right, so equal decomposition multisets correspond
exactly to the same left coset H*g. For these diagonal subgroups, normalize
the first scale exponent modulo 4095/|H|, shifting the second by the same
scale increment, then use mixed-radix random access over Frobenius and both
ordered scales. This quotient refuses unsupported subgroup structures.
The two stabilizer sizes differ, so their two polynomial-coordinate orbits
are disjoint.

Practical native compiler pruning uses the fixed physical coordinate chart,
sorted terms, trial count and seed. Never merge merely equal functions,
different physical charts, or distinct search parameter values. The actual
native R3 planner was invoked 96 times without pruning and 48 times with
pruning at equal labelled coverage, 96 trials per invocation. All corresponding
gate lists had identical SHA-256 and exact resource counts; all circuits
passed arbitrary-dirty-target ANF checks and 25,344 literal held-out replays.
Label 1 uses 72→24 calls/trials, while Label 0 has no duplicate savings.

The exact analytic aggregate is 402,456,600 raw transformations and
268,304,400 distinct decomposition states (134,152,200 duplications).
This is not a count of executed maps, agents, distinct circuits or a claim
of a complete decoder improvement.

Replay:

```sh
python -m axiom_loop.nexus.partition_r4 > partition-r4-receipt.json
NEXUS_R4_PARTITION_RECEIPT=partition-r4-receipt.json python -m unittest discover -s tests -p test_nexus_r4_partition.py -v
```

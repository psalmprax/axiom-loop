# R4 circuit-level projected QEC bound: locally simple four-edge blocks

This is a finite **certificate tightening**, not a new code, hardware experiment, or proof of a 10-million-logical-qubit active-memory target. The unchanged R1/R2/R3 noise model is Stim rotated memory X/Z, d rounds, independent categorical physical locations at p=0.001: one/two-qubit gate depolarization, basis-specific reset/readout flips and idle depolarization per TICK. The decoder remains R2 projected integer weighted MWPM. Full correlated hypergraph decoding, interlocation correlations, leakage and coherent noise are excluded.

The same exact projected graph and physical circuit SHA must match the pinned R2 graph receipts. R3 used a negatively-associated occupancy Markov bound, grouping neighboring edges into disjoint pairs, then summed weighted nonbacktracking walks (overcounting any simple opposite-boundary witness). R4 restricts those walks further: each consecutive four-edge block must have no repeated vertex. Previous-edge nonbacktracking remains in force across blocks. This admits every simple witness; walks that revisit vertices across blocks still overcount.

In a four-edge block, with no immediate reversal and no self-loops, the only forbidden patterns are a triangle in positions 1–3, a triangle in 2–4, or a quadrangle in 1–4. The two triangles overlap exactly when the first equals the fourth directed arc. A four-cycle cannot intersect either triangle (that would require a self-loop). Each directed triangle/quadruple is enumerated from actual graph adjacency, not from a guessed lattice template.

Let (W(i,j)) be the upward fixed-point pair factor at denominator (S^2), (S=10^9). At the start of block, pending mass (m_i) is represented at denominator (A=10^{40}). The pair transition sums (m_iW(i,j)) and rounds up. After the third arc (k), subtract (lfloor m_iW(i,j)/S^2floor) for each forbidden first triangle, retaining rounding slack. For the second triangle (j,k,l) subtract from the fourth-arc numerator ((m'_j-lfloor m_lW(l,j)/S^2floor)W(k,l)), where (m'_j) is the rounded second-stage mass. The floor term restores exactly the contribution already removed by the first triangle in their intersection. For a forbidden four-cycle (i,j,k,l), subtract (lfloor m_iW(i,j)/S^2floor W(k,l)), disjoint from both triangles. The removal is from the identical upper-factor recurrence generating the contributions, not subtraction of an unrelated probability bound. Round up once more. This invariant keeps a nonnegative overestimate of every remaining admissible walk mass. The 16-step exact R3 single-factor norm contraction supplies a positive dominating infinite tail, regardless of partial block restrictions.

Independent direct occupancy-state probability calculations and explicit short-walk enumeration at distance 3 test both X/Z bases. Tampered R2 graph is refused. Larger distance results are finite exact-rational checks of this unchanged model and bound, not physical measurements. The per-basis per-memory target for a union bound of 1e-23 over 10M logical memories and both bases is 5e-31. The resulting 10M circuit union upper remains 1.

Prior art: weighted nonbacktracking path bounds and local labelled-path exclusions are established, including Tejasvi Singh Tomar, *A matching threshold of 2×10⁻³ for the rotated surface code under circuit-level noise* (Oct 2026 preprint, https://hexagonmath.org/2610.00530v2). Its local memory machinery is motivation, not an independently verified reproduction of its complete theorem. R4 implements the bounded four-edge block variant with R3 categorical paired occupancy accounting; no foundational priority claim.

Run with Python, Stim 1.16.0 and numpy 2.3.5:
```
python block_simple_bound.py --basis x --distance 13 --steps 256 --prior ../../qos-nexus-qec-r2/circuit/graph-x13.json --out block-x13.json
python test_block_bound.py
```
The report also retains the intermediate single- and double-triangle variants and their exact receipts. No new logical error sampling is needed or claimed: the underlying circuit and decoder are unchanged.

## Frozen outcomes
- X d13: R3 0.010554354523246894 to full block 0.007410087405748892.
- Z d13: R3 0.010506541155783282 to full block 0.0073787887367049105.
- X d31: R3 0.000053341747004364944 to single-triangle 0.00003250706185470223 and double-triangle 0.000021146721928624053.
- Full quadrangle d31 was attempted but intentionally interrupted at the release deadline; no result admitted. The graph contains 3,502,064 directed four-cycles, making Python arbitrary-precision correction more expensive.
- The independent direct exact six-edge census and graph tamper test complete (four passing test groups in test-block.log). An optional serialization of the exact census fractions hit Python's 4300 decimal-digit threshold; the exact comparison itself had already passed. No census receipt is claimed beyond the existing test output.

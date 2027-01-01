# SCIENTIA-X exact transfer recurrence discovery
Campaign `dea7b8386f11fca637b6f82559c279273157a7432e8396e21fb9b89d354c68c8`.
Frozen SCIENTIA-X stage e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7,
actual source `src/scientia_x/linear_discovery.py` (non-neural Berlekamp–Massey
over GF(1,000,003)). No repository code modified. The discovery script checks
the actual source file digest before importing; the native phase receipt,
R3 parent state, R2 chart and R2 transfer implementation are also pinned.

For an ideal all-zero-prepared chain of n=3m+1 wires, the local phase is
f(a,b,c,d)=ab+bc+cd + I[i<k]ab(c+d) modulo 2. A transfer matrix indexes the
two endpoint bits a,d; sum the sixteen signed phase-difference truth table
entries with x-mask (four bits) and z-mask (three non-shared bits). Divide out
the common factor 2^e to form integer matrix A. Across the complete partition
of 256 local charts (cubic bit, 16 x masks, 8 z masks), SCIENTIA-X proposes
a scalar recurrence from the eight powers A¹..A⁸ modulo the prime, separately
for each matrix entry. Exact integer admission then checks A²=lambda A;
all proposed nonzero scalar multipliers are signed powers of two or zero.
A zero matrix has canonical multiplier zero. This proves for every positive
run length r, A^r=lambda^(r−1) A, including nilpotence for lambda=0,r>1.
The four further powers are exact held-out checks, not the proof.
This is established linear algebra discovered and applied by the actual
software, not a new foundational theorem.

The mask partition is exact: j=3i+offset has fixed residue in each tile
slot; exceptional endpoints and tail corrections only change first/last
tile. Cubic membership and query-7 inequalities change at k or k+1.
Thus cuts 0,1,k,k+1,m−1,m (clipped/deduplicated) contain all breakpoints.
The final endpoint Z and Y phase correction are separate. The scope
contains sum_{m=1}^{3,333,333} m = 5,555,556,111,111 valid compact descriptors,
analytically covered by the finite chart/run identities; these are neither
actual agents nor individually executed jobs.

Actual discovery: 1,024 SCIENTIA-X scalar calls, 8,192 training values,
4,096 disjoint exact heldout values, 256 changed-lambda tamper refusals,
738 descriptor comparisons with R2, independent direct dense tiny-state
checks and full chart power tests. At the pinned10M/k50K parent all nine
observables equal R2 and the original native receipt. Matrix/vector product
count 558→25 (20 zero runs, no matrix-matrix multiplications); no expanded
gate rows, new native shots, physical error measurements or CCZ reductions.
The 25 operations are run-level vector products, not a hardware timing
or FLOP equivalence to the prior mixed count.

Cold-cache 40 alternated paired timings in receipt: prior R2; candidate
after one-time full certificate admission; candidate including all256 cold
re-certifications; candidate with 15 used charts cold-verified per request
(the complete chart key partition is checked first). Full re-certification
and offline discovery are slower than a single R2 request; amortized
or used-only certified evaluation is the candidate, not blanket promotion.
Used-only mode must still bind the pre-existing certificate content ID;
unused records are not asserted freshly checked. A changed used chart is
refused. Immutable full verified table can be reused across requests.
Trust the independent campaign admission to pin artifacts, not arbitrary
caller-supplied Python objects. This implementation addresses analytical
observables only; native execution, noise, arbitrary states and universal
circuit optimization remain separate.

Reproduce from workspace root with pinned repository checkout and frozen
qOS sources present:
```
python qos-nexus/scientia/phase_recurrence.py
python -m unittest discover -s qos-nexus/scientia -v
```

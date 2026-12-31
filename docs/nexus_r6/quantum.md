# AXIOM-NEXUS R6: native conditional shared-bank local head replacement

R5 conditionally retired both endpoint scale words (24 bits), leaving a nominal bank of 71 head/polynomial words, two dirty carry words and two flags (878 bits): 9 clean helpers at 887Q or 11 at 889Q. R6 implements a zero-safe complete **local** map Y=qN+PD with exact inverse on the native packed bank at three head positions (0,15,31). It does not claim successful full 32-head decoder integration.

## New arithmetic
For nonzero field a, the three controlled shears S_a = E12(a) E21(a^-1) E12(a) exchange (x,y) into (a*y,a^-1*x), an involution. Applying S_a, inverse Frobenius on y, S_a, Frobenius on x gives (a*x,y), preserving arbitrary dirty balancing word y. A virtual affine scalar (e.g. t²+t+c) is evaluated without materializing another 12-bit word; inverse uses independently synthesized quadratic tower norms, a 3-bit in-place inverse and dirty parity cancellation. At 889Q clean branch flag and extra inverse phase-paid HMR helper are actual resources, not padding.

When R=r0+r1*z is a nonzero residue modulo irreducible q=z²+z+c, if r1!=0 set t=r0/r1, replace u←u+(t+1)v, scale u by r1, scale v by r1*(t²+t+c), add t*u into v, swap, and restore r0. If r1=0,r0!=0, scale both by r0. Zero R or rejected selector gives identity. At 887Q dirty branch-control sandwiches apply involutive suboperations exactly once iff the predicate is true, independent of initial dirty bit. Optimizing Frobenius into two normal-basis permutation involutions rather than individually marked CNOTs reduced the expensive dirty branch cost.

Native head replacement: divide D by monic q in-place (constant linear reversible), D=qQ+R. Under selected/nonzero-R flag, update N+=P*Q+floor(P*R/q), map head P→P*R mod q, then inverse constant division converts old head and old N slots into Y; restore D. Explicit zero-unit selected refusal and rejected selector are both identity. Exact inverse restores head P using inverse residue transformation, then reverses quotient updates and packing. No unit flag is retained across the quadratic update.

## Validation
At each width, 3 actual packed bank windows, each with 48 selected actual prefix-derived inputs and 256 synthetic control/dirty inputs, two native simulation seeds: 1,824 lanes including forward+inverse. Each window/seed includes 32 selected-zero unit refusals and 32 scalar-only residue cases, plus explicitly rejected selector controls. All observed value, ancilla, and signed-phase discrepancies zero. These are native local bank steps, not complete decoder lanes.

Normal basis improvement at 887Q: head31 107,938→52,338T, head15 111,943→56,343T. 889Q: head31 17,198→16,960T, head15 21,203→20,965T. Exact per-window circuit hashes and gate counts in local receipts. Both widths have the same polynomial map, with actual 889Q resource specialization.

All 32 unrolled local steps are separately generated and statically counted (validated against the three native measured windows). 887Q forward/inverse each 1,798,955T; 889Q each 666,859T. Including scoped R5 retirement setup, shared reconstruction roundtrip: 3,625,650T at 887Q and 1,359,946T at 889Q, before actual amplitude scan/closing. Far below R5 unrolled per-point scan accounting (39,889,956T/36,760,620T), but still above incumbent and not a verified full architecture.

Experimental last-three composed native probe refused: first native local step agrees, second diverges in D and final numerator differs from literal host recurrence; the literal host result does match independent support computation. Exact failing counterexample retained. Do not promote composition or claim full decoder. The default executable runs verified local steps and static schedule only; optional compose flag is experimental and may refuse.

## Reproduce
Python 3.13 + NumPy for original native simulator, Python 3.12+ adapter.
    python quantum_r6.py /private/assets /path/to/output
All 22 pins match prior R5 authorized inputs, validated before import. Original native kit, donor and private data remain in private workspace and are not redistributed. The adapter returns scoped canonical JSON with exact local binary hashes and schedule receipts. New generated KMBs are private evidence only. No official score or stage benchmark changed.

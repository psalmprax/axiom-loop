# AXIOM-NEXUS R3 native terminal-to-locator point study

The R2 native 887Q joint selector/endpoint/terminal decoder seam was restored from hash-pinned private Library assets. This R3 query uses the exact resulting denominator coefficients and **one clean 12-bit word** to evaluate the homogeneous numerator/denominator at a public field point, then emits a selected root-membership phase and reverses the complete schedule. It does not evaluate the physical amplitude or replace the old scan/closing.

## Exact chart and circuit

Let q_i(x)=x²+x+c_i, and P_i(x)=p_i0+p_i1*x. The terminal pair is N=q_16, D=d0+d1*x+d2*x²+d3*x³. Since the q_i are irreducible, their values are nonzero over GF(4096); the two-word transformation at each inverse head

    (n,d) -> (d, q_i(x)n + P_i(x)d)

is reversible. The original d0 word is converted into D(x) by linear XORs of the other three saved coefficients. The clean word q865..876 holds N(x); after each step logical roles exchange. The P_i0 word temporarily becomes P_i(x), then is restored. The GF multiplication uses the existing 42-term tensor, independently reproduced on all 144 polynomial-basis pairs. A dirty-borrowed 12-input zero predicate and selected CZ mark D(x)=0, then the whole query and R2 component reverse. No additional quantum wires beyond 887.

**A crucial negative control:** the initial independent oracle incorrectly used the unsquared public support. It produced (308,3632) instead of native (3030,538) for lane 0 at x=0 and was immediately rejected. The actual native seam is in the Frobenius-squared chart; compare exponent 2(j+shift) mod4095 and amplitude e². This correction was independently confirmed by the exact reconstructed head model and direct support-product expressions. It changes no circuit gate or selection, only the correct independent coordinate transport.

Actual native tests: four point choices (0,1,4,3238), 8,624 signed lanes across 48 archived selected traps + 6 archived regular controls and 1,024 seeded synthetic dirty inputs, two simulator seeds. All observed value/ancilla/phase discrepancies zero. 384 independently checked actual N,D pairs; 48 positive root checks, 48 omitted-phase discrepancies. Points 0 and 1 predetermined; other two selected from archived supports to exercise positive roots, not fresh blind support generalization.

Each point adds 2,768 Toffoli-like gates roundtrip; the R2 combined roundtrip becomes 22,640T. A naive unrolled 4,095-point diagnostic scan (one selector setup) costs 11,354,832T before actual amplitude/calculation/closing. Do **not** promote this path to competition decoder.

## Conditional polynomial head retirement (host proof)

Let q=z²+z+c be monic irreducible. At fixed retained D (degree k+1), replace the input pair (N of degree≤k, P of degree≤1) by Y=qN+PD (degree≤k+2). The map is injective exactly when D mod q≠0. Proof: in the field GF(4096)[z]/(q), recover P=(Y mod q)*(D mod q)^(-1), then recover N=(Y+PD)/q. Conversely if D=qR, then (N+delta*R, P+delta) gives the same Y for every deg(delta)≤1: 2 field words, or 24 bits, of local ambiguity.

All 1,536 actual selected seam steps across 48 traps were units; exact inverse recovered both head coefficients and old N on every step, and all final locators matched independently multiplied support factors. 51 explicit singular collision controls demonstrate loss of injectivity when reservation condition fails. This establishes a conditional in-place alternative to retaining all old heads, not a native gate schedule. Final locator/evaluator bank has 71 field words=852 bits, plus four preserved endpoint and carry words would reach 900 bits before flags. A true 887Q implementation must retire or recompute those words; no proof of that liveness yet.

## Reproduce

Python 3.13 + NumPy; run:

    python3.13 terminal_point.py /path/to/assets --out /path/to/output

Private inputs, exact hash pins in source and receipt:
- contest/contest/kickmix/kickmix.so, contest/contest/verifiers/dqi/verify_submission_dqi.py and remaining DQI source package from user-authorized archived pinned kit (do not redistribute).
- f1cost52.kmb: original gz decompressed from retained F1+52 889Q decoder.
- narrow/narrow-delivery/chart/frozen.npz and frozen.json from narrower research archive.
- components/trillion2-native/arithmetic.zip from Trillion2 campaign.
- strict-native-fixture-receipt.json from Trillion2 terminal selector nested archive.
- r2/native-component/joint887-full-selector-forward.kmb and joint887-full-selector-roundtrip.kmb from R2 validation archive.

This standalone runner reads these exact private inputs, generates four private native KMBs and separate JSON receipts. The published source, receipts and proof omit input binaries. No full decoder, QEC or hybrid LLM claim; no benchmark change.

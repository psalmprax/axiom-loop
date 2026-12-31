# Narrow decoder collective chart research

**Scope:** actual 887/889 native reconstruction from host-packed terminal
coefficients of the original pinned Cost52 extractor, plus actual complete
4095-point native readout from a separately host-preweighted evaluator.
This is not a complete competition decoder. The native seam packing, universal
selector/extractor coverage and preprocessing E=N/(D') mod D are unresolved.

## Architecture and exact semantics

1. Across a polynomial quotient, cache selector × independent scalar forms
   once for all coefficient products (batch variant). Because all input P
   and D words are read-only and all target N updates XOR, the shears commute.
2. Global reversible packing permits the rejected path to use a changed
   coordinate representation; final phase is selector-masked, and the
   inverse restores every original bit. This eliminates controlled packing.
3. Pivot on selected high-zero residual: temporarily complement BANK_SEL,
   which is then known zero on selected lanes, and toggle by r1==0. When
   marked, swap residual coordinates: for selected nonzero R=r0 with r1=0,
   this is multiplication by z. Run a single unconditional quadratic
   multiplier, compensate selected z chart on output, restore residual and
   BANK_SEL. Rejected forward values deliberately unspecified, all inverse
   states exact. Selected zero-residue inputs are invertibility controls,
   not decoded outputs. For a correct final split locator, no nonunit can
   occur: an irreducible q dividing D at a reconstruction step divides both
   D and qN+PD, and remains a common factor throughout the rest of the
   recurrence; a product of linear factors cannot have it.
4. Conditional linear charts are factored into exactly rank(M-I) GF2
   transvections. Choose x not fixed by M, u=Mx+x and v annihilating the
   fixed space with v(x)=v(Mx)=1. Then v(u)=0, T=I+uv^T fixes prior fixed
   space and makes x fixed in TM. Iterating reduces rank by one. Ordinary
   parity/fanout conjugation implements each controlled transvection with
   one CCX. The controlled 24-bit z chart uses 24 CCX.
5. Degree-one times m-word quotient multiplication uses m+1 exact GF4096
   interpolation products, block size 8. P(t) and Q(t) formed in reversible
   in-place charts; each rank-one field product distributes directly into
   the dual Lagrange output vector over N, no materialized field buffer.
6. Carry-frame change: S_a maps (x,y) to (a y,a^-1 x), so SWAP then S_a
   scales x by a while the arbitrary dirty balance evolves by a^-1.
   A zero-safe conditional swap makes the zero scalar identity. These
   carry words are fixed outside all 71 semantic N/D/head words throughout
   the entire 32-head mapping; they only need restoration after inverse.
   Shared inverse-XOR cache across two independent x/balance pairs borrows
   N1 reversibly and restores it before leaving local operation.
7. Independent STEM worker inverse-core kernel integrated with exact
   dirty-word/clean-extra phase accounting. It accepts ctrl=None truly
   unconditional and restores all borrowed words.

## Actual measured native results

| Reconstruction roundtrip including prior retirement | 887Q | 889Q |
|---|---:|---:|
| R1 | 2,340,924 | 683,812 |
| Strict batch | not run separately | 629,412 |
| Masked global packing | 2,260,540 | 603,428 |
| Pivot | 409,642 | 360,258 |
| Shared cache/rank transvection | not run separately | 326,260 |
| Toom interpolation | 311,084 | 271,300 |
| Evolving carry + Gray | **234,284** | **225,220** |

Final reconstruction forward T categories: 887 quotient 28,392,
quadratic multiplier 74,880; 889 quotient 28,392, quadratic multiplier
71,104. No T in division/packing. Static schedule counts actual emitted
parts; every local position 0/15/31 and whole 32-head forward/inverse
tested in original native simulator. Per width 1,824 local signed lanes
and 1,120 full-chain lane pairs (frozen and 256 independently chosen
fresh shift-orbits, two seeds). Selected N/D compared with independent
direct root-product polynomial oracle; rejected arbitrary dirty lanes
get masked diagonal phase and all input bits restored by inverse. No
full amplitude phase claimed in this bank test.

## Actual all-point readout

Given E=N/(D') mod D already supplied, the root amplitude is recovered
by the public linear transform sqrt(E(x)/(xU(x))). A Chien chart scales
E,D coefficient words by successive field powers in place and updates
their constant words into evaluation accumulators. After full 4095-cycle
chart restores exactly. Root AND includes selector and 12 D(x)==0 bits,
uses clean helper prefix chain, retires early helpers via HMR with exact
CZ debt repayment, applies physical mask bits and erases flag, then
uncomputes. 887 uses 15 T/point =61,425 total, 27,094,731 ops; 889 uses
13 T/point =53,235 total, 27,070,161 ops. Full 4095 point native execution
on 80 lanes per seed (48 actual frozen supports,16 independently chosen
fresh shift supports,16 rejected controls), two seeds, zero phase/value/
mask errors. Input E host-interpolated from known support; native preweight
is outstanding. Do not equate complete readout with complete decoder.

Pinned Cost52 extractor prefix before terminal seam has 56,609 static
T-like gates. Its mirrored roundtrip would account 113,218, yielding
subtotal 408,927 (887) or 391,673 (889) with reconstruction and readout,
before native E conversion or seam packing. This is not a competitive
complete score. Actual selected prefix still has to be integrated to
canonical bank on every legal support.

## Reproduce

Private input paths are checked against exact SHA-256 pins in entrypoints.
Run the final source:
```
python3.13 carry/bank_r6.py /authorized/assets --width 887 --out output887 --compose --global-chart --gray-inverse --emit-chain
python3.13 carry/bank_r6.py /authorized/assets --width 889 --out output889 --compose --global-chart --gray-inverse --emit-chain
python3.13 readout/preweighted_scan.py /authorized/assets --width 887 --out readout887
python3.13 readout/preweighted_scan.py /authorized/assets --width 889 --out readout889
python3.13 carry/rank_transvections.py
```
The original donor/kit files are private inputs, not redistributed.
Generated reconstruction and scan components may be preserved separately.

# R3 exact n511/t15 leading-weight logical-lane bound
Campaign c4fcff248e1556737a49b9c2fec4b21dc46d56c57b142f15199d270af68b3339.
Unchanged R2 extended decoder [511,241,31]→[511,277,27]→[63,51,3],
88,489,917 modeled data/check qubits. Same 13 independent data-noise windows
plus terminal readout, p=1/1000, ideal preparation/control/reset, destructive
separate X/Z readout. No live circuit-level, physical gate or arbitrary
quantum-state claim. No new native memory shots; only finite native controls.

## Exact leading-weight miscorr bound
Frozen native Berlekamp–Massey repair returns a correction of weight≤15
with equal syndrome or empty correction on failure. All ≤15 faults
correct by BCH Vandermonde: for w≤30 distinct nonzero support s_i, the
first w equations p_j=sum s_i^j=0 imply impossible invertible Vandermonde.
For weight16 errors E, a nonzero accepted correction C yields residual
support R=E symmetric-difference C of weight≥31 and ≤31. Thus C has weight15,
is disjoint from E, and R is a weight31 BCH kernel support. Any distinct
such weight31 supports intersect in ≤15 by the same distance. For a fixed
15-subset S, their 16-point additions are disjoint, hence ≤(511−15)/16=31.

For a weight31 BCH support, Newton identities and p1..30=0 force
e1,e3,...,e29=0; p31=e31 nonzero because support nonzero. Root 33 is in
actual BCH Frobenius closure, as 17*2^5=33 mod511, so p33=0. Newton at 33
uses p31 and p32=0 and gives p33=e2*p31, forcing e2=0.
The support polynomial is F(z)=z Q(z)^2+c, c≠0, Q monic degree15 with
coefficient z14 zero. At each root s, Q(s)=u/sqrt(s), u=sqrt(c)≠0.

**First proof:** for 15 preassigned roots solve linear equations in
q0..q13,u (15 unknowns). For fixed14 distinct nonzero points, the
coefficient block q0..q13 has rank14 (ordinary Vandermonde).
Squaring determinant and multiplying by product of all s yields generalized
Vandermonde with exponents 1,3,...,27,0. With 14 fixed rows rank14, the
polynomial in last point has degree≤27 and is nonzero (distinct powers,
nonzero cofactor), already has14 fixed roots. At most13 remaining singular
choices among497. Thus a random S15 has singular fraction≤13/497; outside
singular set at most one completion; inside at most31.

**APEDP normalization refinement (separate challenger):** Set B=Q/u,
degree15 with absent z14, B(s)=1/sqrt(s). Any two completions fitting S15
differ by lambda*prod(z+s), whose z14 coefficient is lambda*sum(S).
If sum(S) nonzero, lambda=0, B uniquely determines its actual monic Q and
u. Thus at most one completion unless sum(S)=0. Given fixed14 points
there is at most one additional nonzero unused point giving zero sum,
so exceptional fraction≤1/497. This is completion uniqueness, NOT the
assertion that the first proof's linear system is nonsingular outside
sum-zero cases. Indeed observed original singular extension count can be4.

Double count pairs (S15,R31). If exception fraction≤f, A31*C(31,15)≤
C(511,15)*(1+30f). Each miscorr weight16 error belongs to an R31 support;
at most A31*C(31,16) such errors. C(31,16)=C(31,15), and
C(511,15)/C(511,16)=1/31. Uniform weight16 miscorr fraction ≤
(1+30f)/31: 0.05757123 in first proof and 0.03420523 normalized refinement.
Neither requires actual enumeration of all supports.

## Per-lane propagation
For actual logical observable weight W, raw parity among uniform weight16
errors has exact hypergeometric probability P_odd(W)=sum odd j
C(W,j)C(511-W,16-j)/C(511,16). If no correction, residual parity equals raw
parity. If correction, union bound any miscorr regardless of parity, giving
conditional failure≤min(1,P_odd+miscorr_bound). All ≥17 faults charged in full,
all ≤15 correct. Exact rational stage1 q(W) is sum of these weighted terms.
Each corresponding lane across disjoint inner blocks is independent; no
assumption of independence between different output lanes. Propagate
unchanged monotone binomial tail bounds at next two levels and upward-round
at scale 10^100. Sum per actual lane order j*k_out+l through first 10M
outputs, or take per-basis worst lane. All ordinary probabilities calculated
exactly before outward rounding.

| Same frozen 88,489,917-qubit design | Joint probability upper |
|---|---:|
| R2 whole-block | 1.5742371485667252e−10 |
| First proof, worst lane | 4.593135927606374e−14 |
| First proof, selected lanes | 4.483033334687137e−14 |
| Normalized refinement, worst lane | 2.744401580073410e−14 |
| Normalized refinement, selected lanes | 2.677294147064544e−14 |
| Normalized refinement, padded full capacity | 2.803082649098698e−14 |
| Requested target | 1e−13 |

## Reproduction and limits
Actual frozen H row space independently confirms first30 and extra33 root
coefficient rows, native logical text decoder columns checked exactly.
129 fixed14 panels×497 possible extensions tested for interpolation identity,
maximum observed4 singular extensions. Independent normalized sum-zero
control runs separate129×497. Model proof covers all C(511,15) and
C(511,16) respective supports analytically; not actual jobs or agents.
Native adverse weight31 subspace codeword causes expected weight16→15
miscorrection; 1,000 fresh weight16 random native controls all misses.
These are not a statistical risk estimate. R2 samples and code unchanged.

```
g++ -O3 -std=c++17 qos-nexus-qec-r3/lane/native_control.cpp -o qos-nexus-qec-r3/lane/native_control
qos-nexus-qec-r3/lane/native_control qos-nexus-qec-r2/extended/n511-t15-decoder.txt > qos-nexus-qec-r3/lane/native-control.json
python qos-nexus-qec-r3/lane/lane_bound.py
python qos-nexus-qec-r3/lane/normalized.py
python -m unittest discover -s qos-nexus-qec-r3/lane -v
```
Pins bind R2 matrices, certificate, native decoder code and text mapping;
normalized certificate also binds the prior conservative lane receipt.
Five tests on first proof and two on normalized refinement.

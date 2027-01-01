# R4 flagged errors-and-erasures decoding
Campaign b1f6415c6dd91f52c1754d85baa402defb389dda36a4a821666e0aac3bc8b19d.
Same R3 33-tile mixed endpoint profile (30 of 511/t15→2047/t31,
3 of 127/t6→2047/t29), same 54,270,123 modeled data/check qubits,
10M target/10,050,711 capacity. Same 13 independent data-noise windows
plus terminal readout, p0=(1−.998^14)/2, ideal preparation/control/reset,
destructive separate X/Z readouts. Erasure metadata is classical:
one flag per inner block, 33×2047=67,551 flags per full basis,
reused locally. No new modeled quantum wires or physical gate guarantee.

## Exact leading two weights
Keep the frozen inner bounded-distance decoder and expose only its actual
success/reject status. On reject, retain raw residual observables and mark
the corresponding outer position erased for all lanes. On accept, any
wrong residual is conservatively considered a silent block error, even if
all logical lanes happen to be correct. The actual decoder never receives
hidden true-error labels. They are used only for diagnostics/scoring.

For any primitive narrow-sense binary BCH with t correction radius and
minimum distance d=2t+1, the parity extension adds field coordinate zero
and has even weight, so p0=0. Translation preserves p_j=0 for j=1..2t
by binomial expansion (all lower powers including j=0 vanish). Extended
weight d+1 supports therefore have uniform incidence of coordinates. The
fraction containing zero is (d+1)/(n+1), yielding exact relation
A_(d+1)=((n−d)/(d+1))A_d for the punctured weight counts.
At weight t+1, a wrong accepted correction must leave a weight d residual
with disjoint support; count A_d*C(d,t+1). At weight t+2, residual can only
have weight d or d+1, with disjoint correction; count
A_d*C(d,t+2)+A_(d+1)*C(d+1,t+2). Different residual codewords cannot
share any accepted error pattern because radius-t balls are disjoint.
Divide each by the appropriate C(n,w); the two ratios are algebraically
equal. This transfers a rigorous leading miscorr bound unchanged to
the second weight, not to all higher weights.

### Inner n511/t15
Frozen normalized proof verifies leading miscorr fraction≤17/497,
based on root33, Newton e2=0 and fixed15 sum-zero support counting.
Its receipt is pinned; weight16 and17 both inherit this bound.

### Inner n127/t6, new finite scoped bound
Actual root set contains1..12 and17. For weight13 support, Newton identities
give odd e_i=0 for i<13, p13=e13≠0, p15=e2*p13, p17=e4*p13+e2*p15=0.
Thus e4=e2². Write monic support polynomial z Q(z)^2+c, c≠0,
Q monic degree6, q4=q5². Normalize B=Q/u, u=sqrt(c), so B has coefficients
b4*b6=b5², b6≠0 and B(s)=1/sqrt(s) at every support point.
Given fixed6 roots S, degree≤6 interpolants form B0+λ P_S, where
P_S=product(z+s). Coefficient constraint becomes quadratic in λ whose
leading term is e2(S)+e1(S)^2. Fix5 distinct points: this is a monic
quadratic in the last x (x²+e1_old*x+e1_old²+e2_old); at most2 out of122
possible extra points are exceptional. Thus nonexceptional S permits
at most2 completions. Exceptional S permits at most floor(121/7)=17
by distance13, since weight13 supports intersect in ≤6 and each addition
has7 distinct points. Double count S within completed supports;
C(13,6)=C(13,7) and C(127,6)/C(127,7)=7/121. Conditional miscorr bound
≤(2+15*2/122)*7/121=959/7381≈0.12993 for weights7 and8.

No combinatorial count above is an actual enumeration or a world-first
claim; construction uses established BCH/Newton/interpolation methods.
All needed root rows independently verified in pinned H spaces.

## Rigorous stochastic domination
Let T=P(inner raw weight>t), and S_bound the weighted two-leading miscorr
bound plus all raw probability of weight≥t+3. Inner correct all weight≤t.
Define actual block cost0 if correct unflagged, cost1 if actual decoder
reject (erasure), cost2 if accepts wrong (silent). Then P(cost≥1)≤T and
P(cost≥2)≤S_bound. Use common Uniform coupling with dominating three-valued
variable probabilities (1−T, T−S_bound, S_bound), independently per
disjoint child block. Upward-round both threshold probabilities at
10^50 and preserve order. Every corresponding outer lane is corrected
when total cost≤2t_outer, by standard errors-and-erasures distance theorem.
No independence between logical lanes within a block needed.
Exact integer trinomial complement, factor common (1−T)^(n−2t_outer),
then outward-round at10^50; union over all tiles and both bases.

| Same-profile model | Joint upper probability |
|---|---:|
| R3 frozen BDD | 3.114105512651756e−14 |
| R4 actual reject flags + erasure-aware decode | 3.451386008243005e−28 |
| Requested target | 1e−23 |

n511 inner any-bad upper .00242719059289; silent .000427959871947;
outer block5.56277938e−30. n127 inner any-bad .00203498419913;
silent .000329908503410; outer block1.89530631e−30.
This is a rigorous model bound, not an observed hardware error rate.

## Actual C++ decoder
`erasure.cpp` uses the actual R3 algebraic BDD to generate flags. The
outer decoder builds erasure locator Λ_s, multiplies syndrome sequence
by Λ_s and drops s leading coefficients. For remaining syndrome terms
all known erased locations vanish; BM locates unknown errors from the
2t−s coefficients. Solve known erased amplitudes via square Vandermonde
linear system over the field, require binary amplitudes, validate full
original syndrome, and refuse unsupported/bad correction. Clean erased
positions are not blindly flipped. Within distance guarantee, modified
sequence has nonzero scaled amplitudes at unknown distinct locators,
and enough moments to recover them; known-erasure Vandermonde invertible.

Native 976 actual controls at exact 2e+s boundary over all erasure sizes,
14,682 clean erased positions, all repaired; 4 malformed/overbudget controls
refused. Two fresh full 10M endpoint replays each sample32,160,417 data bits,
target read10,000,000, flags161 X/171 Z, zero outer rejections, zero final
target or padded errors. Diagnostic silent counts zero; not used by decoder.
No empirical extrapolation to tiny bound; proof is evidence.
The implementation generalizes to other manifest-declared component tags.
No routing, preparation, active check scheduling, physical readout of
flags or correlated/circuit fault guarantee is claimed.

Reproduce with frozen R3 block inputs:
```
g++ -O3 -std=c++17 qos-nexus-qec-r4/erasure/erasure.cpp -o qos-nexus-qec-r4/erasure/erasure
qos-nexus-qec-r4/erasure/erasure qos-nexus-qec-r3/block test
qos-nexus-qec-r4/erasure/erasure qos-nexus-qec-r3/block x 254923820937480855 20261231961 qos-nexus-qec-r3/block/manifest.txt
qos-nexus-qec-r4/erasure/erasure qos-nexus-qec-r3/block z 254923820937480855 20261231962 qos-nexus-qec-r3/block/manifest.txt
python qos-nexus-qec-r4/erasure/bound.py
python -m unittest discover -s qos-nexus-qec-r4/erasure -p test_erasure.py -v
```
Optional native `test <outer_tag> ...` checks specifically named outer
component codes, e.g. future n2047-t28. Source pins and receipt digests
recorded. Four focused exact arithmetic and receipt tests passed.

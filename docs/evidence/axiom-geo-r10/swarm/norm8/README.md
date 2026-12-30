# GF(8) inverse norm: independent 8-AND search

Domain: all 64 possible ordered pairs `(a,b)` of GF(8) elements, modulus `x^3+x+1` (decimal 11). Target `inverse(a²+ab+5b²)` with inverse(0)=0. Product counts are irreversible XOR/AND chart counts, not native CCX or qubit measurements. No candidate below the nine-AND incumbent has been admitted by these searches.

## Reproduction
From this directory within the R10 workspace:

```sh
g++ -O3 -std=c++17 norm8_quartic.cpp -o norm8_quartic
./norm8_quartic quartic_seed1.json 12000000 7331
./norm8_quartic quartic_seed2.json 15000 9827
./norm8_quartic quartic_seed3.json 500000 54322
python norm8_quartic_dual.py > quartic_dual.json
# Install z3-solver separately (tested 5.5-compatible interface), then:
python norm8_smt.py 8 7331 smt8_seed1.json
```
The C++ code reuses the parent R10 exact product-space closure in `../../../../../scripts/native/axiom_geo_hyperplane_closure.cpp`. It enumerates all 651 decomposable homogeneous quadratic forms up to affine additions, finds five-dimensional independent supports stochastically (deterministic seeds), and checks full degree-four span. Only supports spanning all three target quartic directions are passed to exhaustive available-product closure in the candidate chart space. Each terminal stall exhausts all 2,047 nonconstant left forms; the right multiplier kernel is computed by GF(2) elimination. The sampled support family does not cover every circuit with five pure quadratic gates, much less interleaved nonlinear gate orders.

The SMT search uses CEGIS; the 30s solver timeout returned UNKNOWN on the 37-row subset. SAT on incomplete subsets is not a valid network. No UNSAT or provable eight-AND lower bound is claimed.

The dual script proves an exact finite obstruction: every nonzero linear combination of output degree-four homogeneous components has full-rank alternating dual matrix, confirmed by explicitly testing its wedge with every nonzero linear form. Therefore none has a linear exterior divisor. In particular a candidate chart producing its first target-quartic direction as affine×cubic modulo lower-degree terms cannot succeed. This is a property of the target and does not rule out general products of nonlinear forms.

A second exact obstruction: all seven nonzero output combinations of the norm itself have polar rank six. A pure-quadratic affine/AND norm chart using \(r\) product gates would require the three output-mask rows (on the products only) to generate a binary length-r dimension-3 code of distance at least three. Indeed each product contributes at most rank two. For r=5 the radius-one Hamming balls must be disjoint, requiring 8(5+1)=48 words in a space of 32. This is impossible (and padding smaller charts to five products handles r<5). Therefore six affine product gates are necessary for the norm layer. Since inverse-norm has three independent quartic directions, a subsequent chart using those six gates requires at least three additional products to obtain the output space. The nine-AND incumbent is optimal **within this two-stage norm-materializing architecture**; a sub-nine candidate must change that architecture. This does not establish a lower bound for arbitrary nonlinear circuits that do not materialize the norm, or for architectures that interleave nonlinear products before a norm layer.

Mixed-prefix experiments deliberately bypass the five-pure-quadratic restriction: four affine-product gates, followed by one arbitrary product of the available ten nonconstant basis functions, then the three target directions. The first random run tested 29,948 independent charts from 30,000 proposals and did 61,303,556 exhaustive actual-product probes, all stalling at dimension 12. The second run tested 99,849 independent charts from 100,000 proposals; a conservative multiplication-span relaxation admitted 113, whose exact closures then stalled at dimension 12 (231,311 probes). Neither run proves an impossibility outside the sampled charts.

```sh
g++ -O3 -std=c++17 norm8_mixed.cpp -o norm8_mixed
./norm8_mixed mixed_seed1.json 30000 54455
g++ -O3 -std=c++17 norm8_mixed_screen.cpp -o norm8_mixed_screen
./norm8_mixed_screen mixed_screen_seed2.json 100000 7831
```

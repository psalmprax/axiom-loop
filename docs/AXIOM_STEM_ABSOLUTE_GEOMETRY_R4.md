# AXIOM Absolute Geometry R4 — stronger structural bridge

## What advanced beyond R3

R3's rank-one encoding has been replaced, in a restricted finite characteristic source category, by an exact higher-rank tensor equivalence with inverse descent, morphism recovery, direct sums and duals. It is not merely matching traces. The extension to characteristic-zero absolute geometry is explicitly obstructed if one demands additive strong monoidality with the usual tensor unit: the induced ring map from a positive-characteristic endomorphism field to the characteristic-zero endomorphism algebra cannot be unital. This tells us which compatibility assumptions must change, rather than disguising a mismatch with an arbitrary encoding.

The all-prime arithmetic-height model now proves an exact decomposition of subspace height slack into a prime-dependent intersection defect and a real angular defect. A separately implemented multichart complex diagnoses obstructions invisible to pairwise overlaps and to rational rank. Nonlinear mixed-characteristic decision certificates, global topology/PDE bounds, cyclic probability and exact nonmonomial quantum compilation extend several major R3 limitations.

## Verified results

| Workstream | Verified R4 outcome |
|---|---|
| Higher-rank algebra | 32,400 exhaustive GL2(F4) gauge pair comparisons, 90 further round trips, 180 tensor/direct-sum, 90 dual, 180 Hom-space checks. Constant-matrix zero-leg category only. |
| Moving legs | 140,625 norm comparisons, 3,825 same-norm rational gauge witnesses; 2,700 same-norm pairs rejected under regular gauge, showing divisor data must survive. |
| All-prime height and defects | 180 complete certificates; 180 independent gcd-minor index and HNF checks, 1,087 prime-field intersections, 364 small brute modular depth checks, 900 variable-depth inequalities, 720 certificate corruptions rejected; 24 designed deep-prime controls. Fresh independent review also verified 300 local-depth intersection sizes. |
| Compatible all-prime anchors | 230 finite cyclotomic transition maps, 1,587 cylinder mass checks, 180 intersecting cylinder checks. All-prime product-measure model and finite-support integral identity proved; not an actual geometric place system. |
| More than two charts | 96 families, 408 standalone homology certificates, 72 triple reference quotient checks, 1,248 independent mod-p ranks, 192 altered certificates refused; 300 additional exact composite-modulus homology quotient checks in independent review. Nontrivial free/torsion/higher relation defects shown. |
| Nonlinear p-adic gluing | 216 finite polynomial lift panels vs brute references, 148 bounded-Jacobian decisions, 79 SAT root certificates and 69 UNSAT decisions. 72 exact local fiber checks and 108 nonlinear graph comparisons; 96 automatic univariate root decisions, 108 distinct certified p-adic roots; classical polynomial with local root at all primes but no rational root. 84 automatic multivariate smooth identity/decision cases and 10 singular refusals; 71 independently replayed certificates, 142 corruptions refused. |
| Continuous geometry/PDE | Two nontriangular stereographic charts of S², 227 symbolic identities, 768 exact rational point comparisons, 455 independent integration oracles, 12 certified Poisson error bounds, 42 negative controls; 40 additional exact unlabeled polynomial Poisson solves/residual recoveries through degree8 with 20 independent quotient-linear references. Expanded follow-on chart controls were stopped and are explicitly unverified. |
| Rational/transcendental STEM proof | 376 stored proofs =179 exact rational identities +197 rigorous enclosures, 306 heldout (template/parameter scope), 1,504 corruptions and nine domain/partition controls rejected. Exact bounded real-box semantics. |
| Cyclic probability | 64 sharp extrema match full-joint LP, 128 local/global certificates; seven Farkas obstruction controls. Exact binary cycle solver wins 112/112 matched sparse-LP+certificate tests; 1,080 exhaustive parity-grid cases. 39/40 conditional extrema certified under positive evidence floor (one refused), 64-node cycle 752 optimization variables rather than full joint enumeration. |
| Quantum arithmetic | GF(4) optimized to 17 T /20 CX, versus matched direct 18 T /24 CX and rank3 21 T /22 CX; same six qubits/four H, no extra local diagonal Clifford or CZ. GF(8) 30 T /65 CX-equivalent vs 42 T /54 CX: Pareto tradeoff. 13,312 exact amplitude comparisons pass. |
| Production-relevant local compiler transfer | Actual pinned R46 rank84 local projected multiplier: CX 1,764→670 and PCX 4,032→2,040, same 84 CCX/61 local wires. Full 889Q R45/R46 extraction/restoration 64 paired cases: CX 10,971,080→10,895,594, PCX 278,208→140,760, CCX unchanged at 187,362, zero phase/restoration errors. Second copied-source replay reproduced all counts and zero errors. This is not a complete decoder. |
| Actual cross-domain replay | 53 nonlinear Jacobian identity claims translated into independent generic STEM proof checker; all 53 altered constants refused. |

Standalone checkers cover 1,279 certificate replays across the core, nonlinear p-adic, adelic, multichart, statistical, and cross-domain identity tracks (some are cross-checks of the same underlying claims). Counts are heterogeneous exact tests/observables/certificates, not independent scientific discoveries. All tests are in bounded mathematical settings, without real experimental validation or external physical devices.

### The strongest new height result

For saturated lattices of rational V,W, let d_i be invariant factors of the sum in its saturation, D_p(r)=#{i:p^r divides d_i}. Then the height slack decomposes as

    h(V)+h(W)−h(V∩W)−h(V+W)
      = Σ_p log(p) Σ_{r>=1} D_p(r) + log(E), E>=1.

For independently chosen positive integer depths r_p, Σ_p r_p log(p) D_p(r_p) is bounded by the same height slack. The sum is **provably supported** on the prime divisors of the integer index; it does not extrapolate a finite prime sample. It is a useful exact lattice analogue of a real-scale Liouville-type budget, not the actual HeightedPlaceSystem axiom.

Triple charts have an additional relation quotient ((A+B)∩C)/((A∩C)+(B∩C)). Three rational lines in a plane already show pairwise information can miss a global linear relation, and a family of integral planes yields Z/p torsion invisible to rational rank. This new layer is why representation must preserve prime, overlap and relation data.

### Important limitations and promotion rules

- The finite-field tensor equivalence is for constant semilinear zero-leg matrices and constant morphisms, not arbitrary bundles. Moving-leg scalar result distinguishes gauge categories and does not solve general moving-leg matrix geometry.
- The absolute-shtuka candidate demands a specific all-prime measured place space, common flag objects and real-scale reductions, continuity/height/Liouville compatibility, ultrafilter asymptotics and cohomology. The product-space construction in this package only realizes a measure model, with anchors in a compatible cyclotomic quotient; it does not build the actual geometric data. See [the precise challenge](https://math.mit.edu/~drew/gln/challenge/Challenge.lean); do not conflate this anonymous formalization with Scholze's preliminary program.
- A p-adic infinite solution theorem requires its explicit hypotheses. Local solutions at every prime and at the real place need not yield a rational nonlinear solution. The included intersective polynomial is a rigorous counterexample.
- Exact finite polynomial or bounded analytic proofs do not establish physical truth. Synthetic probability and differential examples are not claims about biological, chemical or physical systems.
- Quantum phase polynomial T gates are not native CCX counts. GF4 optimality is limited to the ancilla-free diagonal phase polynomial model, not arbitrary circuits. GF8 has higher CX cost. No complete DQI decoder, 889/887-qubit circuit or R39+/R13 matched-score benchmark was promoted. No change to competition submission.

## Integration roadmap

AXIOM-GTC: retain exact gate algebra, geometry tags and independent phase checks; only promote local changes after actual target circuit integration and matched score. SCIENTIA-X: use exact morphism, nonlinear ideal identity, interval domain and multichart obstruction witnesses. AXIOM-LOOP: use constructive recovery and counterexamples as training/verification labels, with hidden-domain evaluation. APEDP: use exact PDE chart transport and error envelopes plus independent causal/identifiability limits. MAG-GRAV: generic metrology and conservation verification only; no gravity control, propulsion or levitation claim.

Python 3, SymPy exact algebra and optional NumPy/SciPy for LP proposals. Retain the full archive's sibling directories (integration and multichart reference neighboring independent checkers). Every module's README/PROOF describes reproduction. No standard user repo runtime, stage merge, production circuits or official leaderboard changes are part of this package. The mathematical tools are established or newly combined within this project; no world-priority claim is made.

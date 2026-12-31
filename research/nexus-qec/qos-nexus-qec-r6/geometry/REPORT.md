# R6 twisted periodic geometry: matched capacity, distance and circuit-noise evidence

## Geometry and exact distance

Take the checkerboard square surface-check lattice modulo HNF generators `(w,0),(s,h)` where w even and s+h even, so X/Z plaquette coloring is well defined. Data on vertices; one ancilla on every check, including the two redundant checks. Each nondegenerate tested quotient has n=wh data, n ancilla, k=2, rank n/2−1 on X and Z, exact commutation, two independent normalizer logical representatives derived from seam winding and invertible X/Z pairing matrix. This is a tilted/rotated toric code geometry, not a foundational new code. Periodic connectivity including quotient wraparound bonds is a real hardware requirement and is **not** free routing on a planar device.

For odd d, HNF `(d²+1,1,d)` has equivalent lattice basis `(d,1),(-1,d)`, determinant d²+1. For a nonzero lattice vector `(ad−b,a+bd)`, squared norm `(d²+1)(a²+b²)`. If both a,b nonzero, its infinity norm is >d; otherwise it is ≥d. Any diagonal-edge path with nonzero winding has length≥its infinity norm. Vector `(d,1)` is realized in d diagonal steps. Thus systolic distance d for this odd family; exact independent rank, commutation, logical pairing and four-fold homology-cover syndrome-graph distance checks on tested sizes. Actual 1,981 valid HNF cases and99 rejected under w*h≤101 and parity constraints; minimum observed areas d=3,5,7,9 are10,26,50,82. This is a bounded catalogue, not a universal code-distance or quantum-optimality theorem. The family formula is a geometric construction, not a novelty/priority claim.

## Matched actual native circuit experiment

Freeze two logical output lanes, both terminal X/Z bases, exactly 8 extraction rounds, each p=.001/.005 independent categorical Pauli fault per gate, idle tick, reset and readout. Use frozen R5 `extraction/schedule.py` scheduler for both. Native X reset/readout availability assumed. Periodic canonical 4 CX ticks; planar baseline uses R5 canonical native optimizer. Compare two independently sampled planar blocks (each one logical) with one twisted periodic block (two logical); report block ANY failure, no independence assumption on periodic's two lanes. Both dimensions same exact CSS distance and both actual full-circuit graphlike distances equal d in tested arms. Stim1.16 and correlated PyMatching2.4. No hardware observation or rigorous extreme-tail claim.

Fresh frozen seed 777606, 32,000 actual two-lane block shots per basis/p/geometry, total512,000 block shots and1,024,000 logical outcomes. Same seed derivation, exact transcript commitments. The two independent planar blocks use distinct child seeds; periodic block uses one. Not a paired same-shot noise replay; comparisons are equal settings and sample counts.

|d|Two logical planar→twisted physical|Block failures/128k planar→twisted|p=.001 X/Z failures|p=.005 X/Z failures|
|---:|---:|---:|---:|---:|
|5|98→52 (46.94% lower)|2923→1692 (42.11% lower)|8/16→7/8|1489/1410→860/817|
|7|194→100 (48.45% lower)|1140→516 (54.74% lower)|0/0→0/0|603/537→258/258|

Every nonzero tested panel improved, two zero panels tie. Low-p counts do not establish significance or zero true error. Resource counts per two logicals: gate2q d5 1280→832; idle locations926→182; d7 gate2q2688→1600 and idle1518→350. Actual R5 native schedule unchanged; benefits here from geometry and shared checks/boundaries, not silently replacing decoder. d5 and d7 are distinct from R5 square even d6/d8 periodic baselines; no promotion that lowers an incumbent's distance is claimed.

## Actual optimization adapter

`baseline_config()` supplies two-planar d5; `generate(round_index, incumbent_config)` deterministic exclusive bounded proposal menu; `evaluate(config,seed,output_dir)` runs exact geometry validation, native noisy circuit sampling, both logical bits, actual correlated decoder and writes JSON evidence/artifact hash. `verify(...)` reruns deterministic actual experiment and checks exact artifact bytes and result. Metric is total observed block failure count over equal-sized strata; each stratum separately exposed. Resources and static source pins are explicit. Source paths include actual imported frozen R5/R4/R2 sources and installed native dependencies. Four unit tests include exact odd-distance family, invalid geometry rejection, actual native detector validation, adapter re-execution and changed artifact refusal. The optimizer's own independent holdout/promotion is separate.

Reproduce from repository root with PYTHONPATH=qos-nexus-qec-r3/surface/deps:qos-nexus-qec-r6/geometry:qos-nexus-qec-r5/core and writable MPLCONFIGDIR. Run `python qos-nexus-qec-r6/geometry/study.py`, `python -m unittest -v qos-nexus-qec-r6/geometry/test_geometry.py`, `python qos-nexus-qec-r6/geometry/receipt.py`. No new remote changes; earlier R5 frozen artifacts preserved.

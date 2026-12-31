# R4 repeated surface memory: separate 10M logical target of 1e-23

Unchanged independent phenomenological X/Z data and readout faults p=.001 per relevant opportunity, ideal gates/reset, d rounds, cardinality-first randomized secondary MWPM; separate X and Z logical memories. No gate-level fault tolerance or hardware claim. No endpoint-only replacement.

|Distance|Physical data+syndrome per logical block|10M modeled footprint|Both-basis joint probability upper|Target|
|---:|---:|---:|---:|---|
|37|2737|27.37B|4.173417315049739e-22|fail|
|39|3041|30.41B|9.752156303808124e-24|pass|
|41|3361|33.61B|2.266307284432808e-25|pass|
|43|3697|36.97B|5.240478761042699e-27|pass|

The first passing tested distance is 39, not a proof of absolute minimal distance. R3 d25 footprint 12.49B and bound 8.703145801431364e-14 referred to prior weaker target 1e-13.

## Proof
Retain the graphlike independent edge DEM and cardinality-first failure argument: the symmetric difference between actual fault and minimum-cardinality correction includes an opposite-logical-boundary distinct-edge trail, at least half of whose edges were faulty. For fixed trail P, Chernoff with t=30 bounds this event by product of w_e=(1-p_e)/30+30p_e. Overcount with all nonbacktracking walks (distinct-edge trails are a subset), using rational upward-rounded weights for both summands and *no* tie discount. Aggregate only the total tilted mass, rather than tracking each number of faults as in R3; this is a deliberate relaxation. For each basis, independent BFS establishes shortest opposite-boundary path d; all path lengths d..90 counted, remaining paths bounded through geometric tail from terminal aggregate mass and maximal continuation weight r<1. Union bound over both basis memory experiments and 10M blocks. No independence between logical blocks is needed for the final union bound; the per-block model requires the independent edge mechanisms.

Five radix-1e12 integer limbs give exact outward state quantization scale 1e60. Rational edge weights quantized outward at 1e4. Integer scatter, divide, round and sum are exact with overflow/degree checks. Independent scalar Python big-int recurrence compares equal on both bases for d3 and d5, and 1000 independent division cases pass. Both bases generated and computed at all four larger distances. No fresh native shots in this increment.

## Reproduce
From this directory, set PYTHONPATH to ../../qos-nexus-qec-r3/surface/frozen-r2:../../qos-nexus-qec-r3/surface/deps (Stim1.16, PyMatching2.4 and NumPy), then:
    python precision_walk.py --distances 37 39 --out smaller.json
    python precision_walk.py --distances 41 43 --out runs.json
    python -m unittest -v test_precision
    python finalize.py --campaign ../campaign.json

Receipt records exact fractions and graph fingerprints; finalizer independently reconstructs Stim circuit qubit count and checks summed exact path/tail arithmetic. Decimal values in this markdown are rounded upward.

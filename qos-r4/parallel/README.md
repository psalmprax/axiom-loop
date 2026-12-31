# R4 independent support-exclusive optimizer

Parallelizes optimization of arbitrary-dirty classical circuit regions, not arbitrary coherent circuit simulation. Within each maximal classical segment, a union-find partitions gate supports into connected components. Each source gate index belongs to exactly one exclusive owner; owners in one segment have disjoint support, so their classical permutation unitaries commute even on entangled inputs. Every nonclassical gate (H, T, Z, CZ, CCZ etc.) is an opaque barrier, preserved literally. Ordered terminal readout, width and ancilla semantics are unchanged.

Each worker receives a deterministic exclusive set of owners (longest-first balancing), uses previously verified rank and inverse-cancellation repertoire and new dependency-safe commuting involution cancellation, and keeps only strict Pareto candidates. Components beyond 512 wires or 20,000 gates are retained unchanged. Parent reconstructs the plan, verifies exact source coverage and disjoint ownership, checks worker source hash and legal output support, checks each changed owner's arbitrary-dirty ANF, and independently verifies the complete merged circuit per opaque barrier. Duplicates, missing owners, overlap, unknown policy, source drift, cross-owner gates, unsafe ANF or cost regression refuse; worker exceptions never commit partial output. Deterministic identity results preserve source exactly. Stronger nonlinear/linear passes can be added independently. No arbitrary claim of speedup or gate reduction.

## Actual frozen R3 template results

| Template | Owners | Gates before/after | CCX before/after | Serial wall | 4-process wall |
|---|---:|---:|---:|---:|---:|
| Primary 100k |1,171|412,066 /412,066|10,786 /10,786|42.431s|18.132s|
| Held-out 100k |1,159|475,532 /475,532|12,142 /12,142|53.292s|17.782s|

Each run actually optimizes every owner once, with four actual worker PIDs for the parallel runs. Whole-pass speed gains 2.34× and 3.00× respectively; worker-stage 2.85× and 3.58×. All 2,330 exclusive owner candidates retain identical gates: this is a measured optimizer throughput improvement, not a gate-count breakthrough. Serial/parallel candidate and proof digests match. Per-worker process peak RSS is reported separately (not added as simultaneous peak). Measurements are not isolated hardware guarantees. The timing benchmark launched before metadata-only hardening (canonical plan identity and policy whitelist), whose final checker is independently rerun on actual unchanged outputs; source note explicitly distinguishes those results.

The 10M repeated tile program has 100 nonoverlapping offset tiles and exactly two independently optimized native templates. Source/candidate compact program gate counts equal 44,379,900; CCX 1,146,400. Offsets and source identities checked, no huge expanded gate list or new quantum sample. This is verified compact disjoint composition, not a literal 10M simulator run.

## Use

Run from the module directory (process-spawn guard required on platforms using spawn):

    python -m unittest -v test_parallel.py
    python benchmark.py
    python reverify.py

Registry entry: parallel_pass.transform(circuit), default bounded up to four workers. Direct call run(circuit, workers=1..4) returns circuit and receipt. The source-pinned arithmetic verifier and optimizer files are in sibling qos-r3/optimizer, qos-r3/local and qos-r2/compiler. Dependency hashes checked at import and worker startup. The independent small-system mixed/entangled test suite is under qos-r4/audit.

Source tests include exact dirty-state commutation identities, barrier identity, duplicate and missing owners, overlap, wrong source, arbitrary policy, forged rehashed ownership, unproved/overcost result, and worker exception. No persistent shared source writes are performed.

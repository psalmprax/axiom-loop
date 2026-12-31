# AXIOM-QOS R3 — checkpointed, proof-gated self-improvement

The frozen R2 code and benchmark candidates are retained. R3 makes optimization a persistent process, not a series of independent searches from the unoptimized circuit.

## Behavior

- Stable original circuit identity, exact semantics version, resource budgets and individual pass fingerprints.
- Atomic SQLite checkpoint records each attempted pass and its decision, current best circuit, exact proof and monotonic cost tuple. Stop/resume starts from the saved best. A previously completed pass is skipped at the same incumbent and proof budget. A new or changed pass can run against the saved incumbent in the same mathematically compatible lineage.
- Only a strict non-worsening total-gate and Toffoli-like tuple can replace a generic arithmetic incumbent; width and ordered measurements do not change. Independent sparse Boolean ANF verifies exact unitary permutation on arbitrary coherent inputs inside classical segments; nonclassical gate positions are conservative barriers. Unsupported proofs and resource limits do not imply convergence.
- Runtime automation before dispatch is a separate, verified OS workflow; it does not dispatch an unverified candidate. Explicit job identity/version and namespace boundaries remain important. A pause is a resumable state, not a failed run.
- Structured state preparation, tensor chart, and QEC model selection use their own typed contracts and proof-specific admission. Distinct resource policies remain separate. This does not constitute a universal arbitrary-circuit optimizer or physical quantum hardware.
- Exact checkpoint integrity protects against accidental corruption and many mutations; authenticated external anchors and OS-level security boundaries are not supplied by an internal hash chain alone.

## Real 100K/10M continuation

Starting with the already optimized R2 V3 primary and heldout artifacts, the primary campaign stopped after one pass and then resumed inside the 10M tiled program. Both 100K templates exhaust the three-pass bounded portfolio without a strict win; R2 remains best at 412,066 operations / 10,786 Toffoli-like gates (primary) and 475,532 / 12,142 (heldout). Across 100 disjoint offsets, the frozen 10M repeated program retains 44,379,900 total operations and 1,146,400 Toffoli-like gates. The 10M restart adds zero attempts and retains identical candidate hashes, journal chain and tile layout. The 100K checkpoint is reused by the 10M program. The two original unoptimized R1 sources also have separate journals with exact R2 adoption proofs and unchanged incumbents, so adoption does not require rerunning the historical compiler. Independent full-width native replay executes 256 actual dirty bitplanes per arm, comparing 25.6 million and 2.56 billion output bits respectively, with zero mismatches against the archived direct arithmetic oracle.

No assertion of universally minimal quantum circuit or independent 10M-wide discovery: 100 disjoint arithmetic blocks are two independently optimized templates repeated at separate offsets.

## Structured and modeled-memory continuation

- Six GHZ/phase preparations at 100K and 10M use descriptor-level checkpointing, not expanded gate lists. Strict Pareto keeps depth-5 10M chart; separately explicitly selected weighted policy offers depth-6 complement with fewer multiwire gates. Previously recorded attempts skip on resume.
- Three frozen MPS workloads retain exact rank-two state representation, with a new exact bond-one obstruction for their fixed contiguous ordering. Archived measurement receipts and local algebra are revalidated rather than falsely reporting fresh samples.
- The scoped QEC memory contracts preserve the frozen admitted resource footprint and can test another proof-parameter choice without repeating previously completed trials. Fresh tilt-30 exact proof tightens the 100K bound from 0.01280319768% to 0.01275550597%, and the 10M bound from 0.03654150128% to 0.03637945117%; these are independent phenomenological data/readout noise p=0.001, ideal gates/reset, including randomized tie weights. No new physical gate-noise evidence or shot claim.

## Reproduction

Python 3.12 with R1 pinned dependencies. Keep sibling qos100k / qos-r2 / qos-r3 directories.

- [Core checkpoint optimizer](optimizer/README.md). Run `python qos-r3/optimizer/checkpoint_optimizer.py INPUT.json --db checkpoint.sqlite --output output.json --max-new-passes 1`, then rerun the same input and DB with more passes. Resume from stored best, not a newly created DB. To resume without the original source file, use `python qos-r3/program/resume_existing.py --db checkpoint.sqlite --source-sha ORIGINAL_SHA --passes 8` (omit the source hash if there is exactly one compatible lineage). A local pass can be installed into the explicit trusted registry; no user-supplied executable code is run just because a circuit names it.
- [Automatic runtime](oslayer/README.md) for verified measured jobs.
- [Structured adapter](structured/README.md), [tensor chart](tensor/README.md), [QEC selection](qec/README.md).
- Compact disjoint program: `python qos-r3/program/tile_program.py --template qos-r2/compiler/output/primary-v3-optimized.json.gz --template qos-r2/compiler/output/heldout-v3-optimized.json.gz --pattern 0,1 --repeat 50 --db checkpoint.sqlite --output program-out --passes 1`. Re-execute with more passes using the same checkpoint. Assumes complete R2 artifact archive; raw circuit fixtures omitted from source GitHub commits can be regenerated per R2 compiler instructions.
- Native proof replay: `python qos-r3/program/native_verify.py program-out/program.json --out native.json`, with R2 compiler fixtures prepared first. This replays the actual checkpointed candidates at all offsets, not just analytical counts.
- Independently verify each candidate and journal with core `verify_selection`; the normal job runtime seals/verifies before dispatch.

The default optimization trigger is a job/explicit pass request or resume command, not a time-scheduled background agent.

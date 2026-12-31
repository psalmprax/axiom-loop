# R3 proof-carrying tensor representation selection

Continues directly from frozen R1 and R2 exact MPS state preparation, without re-running identical samples. The only admitted descriptors are 100,000 wires with no final H or one H on the center T target, and 10,000,000 wires with final H on all T targets. The original source uses all-wire H, T on disjoint triplet targets, CCX on disjoint triples, and every adjacent CZ path edge. Initial state is all-zero, no noise, ordered full terminal Z readout. Unknown topology, order, width, state, noise, readout, or descriptor fields are refused.

The R1->R2 promotion binds all prior source files and receipt hashes, independently checks the archived measurement hashes, and re-derives 100 local exact fused tensor basis identities in independent cyclotomic polynomial coordinates (not importing original compiler). The 10M source/archive proves identical raw sample digest across ten million actual bytes; 100k source/archive binds the two original independently verified sample digests. These are replayed receipt and algebraic checks, not new quantum executions.

Every campaign retains the prior R1 max-bond-four origin and the exact R2 max-bond-two incumbent. The new pass attempts bond one and proves it impossible for this fixed physical cut ordering: before final H, two rows/columns of the first contiguous bipartition amplitude matrix have entries 1,1;1,-ζ up to common normalization. Its determinant is -1-ζ≠0, and every final H lies on the right of that cut, so Schmidt rank is unchanged. This certifies a lower bound two on maximum bond for these workloads; the rank-two incumbent is retained. It does not imply a lower bound on all possible computational representations or circuit/CCX counts.

Checkpoint events record checker/source/pass fingerprints, incumbent identity, deterministic replayed result, and hash-linked event chain. Advisory lock serializes independent writers and atomic rename saves each update. Reopening checks every event, rejects even a rehashed altered proof, and skips an identical attempt keyed by incumbent and pass identity. The trust boundary is the pinned checker and source tree plus checkpoint path; this hash chain does not defend rollback or attacker who controls both checker and storage. Changed checker identity requires explicit new campaign migration; no transparent reinterpretation of obsolete proof. Raw artifacts are intentionally not required to recover a pinned archived result.

Run:

    python -m unittest -v test_selector.py
    python demo.py

Three persisted campaigns have one promotion and one new lower-bound rejection each. Each repeated incumbent/pass key is skipped on reopen, with identical checkpoint bytes and no new sample. The six regression tests include wrong topology/stages, stale pin, malicious rehashed proof, local tensor corruption, unknown pass and concurrent duplicate attempts.

Public interface:

    from selector import Checkpoint, descriptor
    c = Checkpoint("my-checkpoint.json", descriptor(10000000, "all"))
    c.attempt("tensor.rank2.v1")
    c.attempt("tensor.bond1.obstruction.v1")
    c.status()

The R1/R2 source and audit directories must remain sibling trees (qos100k, qos-r2, qos-r3) with their frozen files; their hashes are checked. Do not copy raw sample arrays or native executables to GitHub just to replay R3.

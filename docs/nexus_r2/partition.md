# AXIOM-NEXUS R2: exact scale-space partition and local transactional allocator

Source: axiom_loop/nexus/partition.py. Public entry point run_study(repos:dict) returns strictly JSON-only metrics, with passed/scope/sources. It imports the actual R1 ledger beside the module or accepts an explicit ledger_path to pinned R1 source for isolated reproduction. No repository write. Tested with the actual R1 ledger SHA256 in study-receipt.json.

## Analytic space, not executions

A design label specifies k in [0,12), a nonzero scale a in GF(2^12) (coordinate integer 1..4095), and a lexicographic permutation pi of twelve coordinate indices. The chart map is x -> a*x^(2^k), a GF(2)-linear invertible map. Polynomial reduction uses x^12+x^6+x^4+x+1 (0x1053), the existing quantum research field. The generator 2 has exact order 4095: power 4095 is one and powers 4095/p for all prime factors 3,5,7,13 are not one. Thus all 4095 nonzero field labels are units and the ring is a field. Two chart maps agree only if their values at 1 agree (same a) and at primitive 2 agree (same k); actual 49,140 distinct signatures verified.

Lehmer code gives an exact bijection S12 <-> [0,12!). Mixed-radix encoding
rank = ((k*4095)+(a-1))*12! + lex_rank(pi)
is bijective onto [0,23,538,138,624,000). There are **23.538 trillion distinct labeled designs**, not necessarily distinct composed circuits (a coordinate reordering can coincide with a chart action or an equivalent implementation). No claim that every label was physically executed or evaluated as a quantum circuit.

For N labels, K virtual shards, write N=qK+r, 0<=r<K. Shard i is half-open [iq+min(i,r),(i+1)q+min(i+1,r)). By adjacent equal endpoints, initial zero and final N, the union is exact, with no gaps or overlap. Lengths differ by at most one; empty shards are permitted when testing small domains but cannot allocate actual work. partition_owner implements the exact inverse using the threshold (q+1)r. One million boundaries in the full partition are actually checked: min23,538,138/max23,538,139 labels, zero overlap/gap. This is a boundary/coverage test, not one million independent computation jobs.

## Deterministic execution and allocation

Sample rank i within a shard is start + (offset+i*step) mod length, with hash-derived offset/step and step advanced until coprime to length. Therefore it traverses a full cycle without replacement; all samples remain within the shard. Resume uses cursor and rolling SHA256 digest of canonical rank labels; corrupted checkpoint digests are refused. Each rank label is independently decoded and re-ranked, and its chart signature attached. This verifies label semantics and replay identity, not decoder performance.

AllocationPlan binds an immutable plan at reserved R1 ledger unit0 in a unique run-local SQLite database. Every executable shard unit_id=shard+1, fixed interval, sample count, plan digest, exclusion key. The wrapper validates plan and exact expected shard spec before claim; another overlapping partition plan and a raw mislabeled interval are refused. All partition-aware workers must use this wrapper; arbitrary callers to the raw ledger are not constrained by these mathematical interval rules.

The tested worker processes claim through R1's transactional allocator, charge before evaluating batches, checkpoint cursor/digest and atomically finish with claim-bound evidence. Completion is not approval; a distinct parent auditor recomputes rank sequence and digest before verification. R1's conservative expiry forfeits unused reservation to prevent double accounting. A stale process cannot commit after fence expiration. Retries may physically recompute uncheckpointed work, so exactly-once physical execution is not claimed. SQLite coordinates independent processes on one host/shared filesystem, not a remote distributed-worker deployment.

## Actual acceptance results

- 292,339 distinct exhaustive small-space ranks (degrees1..6), 100,000 distinct sampled full-space ranks, 5,914 independent lexicographic permutation oracle cases.
- 49,140 exact distinct GF chart signatures; 10,000 independent input-pair linearity/inverse checks; 1,000,000 actual interval boundaries; 4,160 complete small partition configurations; 32,896 small affine-cycle samples.
- 12 real subprocesses contend on four selected virtual shards: four claim winners, eight duplicate-claim refusals, 32 distinct sampled rank labels, four committed evidence records, four separate digest approvals, spent32/reserved0. The remaining analytic shards were not executed.
- Crash/lease simulation closes/reopens actual DB, advances trusted test clock, restores 5 checkpointed ranks and completes remaining7 under higher fence; digest exactly matches uninterrupted12-rank run. Three stale actions refused; corrupt checkpoint and mislabeled interval refused without mutation. Conservative expiry forfeits7; spent19/reserved0/available5 out of24 budget.
- No decoder score, hardware usage, scientific superiority, actual 23T worker launch or general distributed process execution is claimed.

Reproduce standalone:
python3.13 axiom_loop/nexus/partition.py /path/to/actual-R1/axiom_loop/nexus/ledger.py
Or import run_study from integrated axiom_loop.nexus.partition beside ledger.py.

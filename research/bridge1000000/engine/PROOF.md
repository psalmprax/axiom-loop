# Exact dependency-bound incremental contraction (finite commutative semirings)

## Scope and reproducibility
This is an opt-in extension of the earlier finite local proof-carrying
contraction engine, not a foundational absolute shtuka theorem or universal
quantum/software performance claim. base_local_trace.py is an unchanged copy
of the prior local proof engine. incremental_trace.py implements the
additional fixed-schedule dependency DAG, validated cache and exact updates.
The six coefficient systems are Boolean, counting, nonnegative rational
probability potentials, signed rational, complex rational Q(i) amplitudes
and min-plus rational extended costs. Each has the same typed semantics and
resource bounds as the previous proof engine, including coherent amplitude
addition, no premature Born transformation, and one optional final
probability normalization.

Public API:
- prepare(spec,order,local_cap) generates and independently checks a full
  baseline local certificate; constructs fixed dependency nodes and
  content-bound receipts.
- validate_cache(cache,local_cap) independently checks the full baseline
  proof (no global enumeration), regenerates the actual dependency DAG
  and all receipts from the verified tables, and checks the cache binding.
- apply_update(cache,edit,local_cap) verifies baseline cache first, then
  applies exact factor table replacement. It rebuilds dependent nodes only.
- verify_transition(cache,edit,delta,local_cap) independently checks
  baseline cache and affected local computations and verifies reuse of every
  unaffected receipt.
- commit_update(cache,edit,delta,local_cap) issues a new cache only after
  checking the transition; subsequent edits bind the new input content.

An edit specifies the input factor ID, SHA-256 digest of its exact old
raw table/scope, and replacement values. An optional expected_cache_sha256
provides strict whole-cache version locking, including intervening edits of
unrelated factors. Without it, the edit is intentionally per-factor optimistic
locking: another valid change to a different factor does not invalidate this
otherwise exact replacement. Scope and shape are fixed. Unknown
fields, invalid IDs, malformed/inexact values, old hash mismatch and no
actual semantic change are refused. Structural changes, domain/axis order
changes, factor insertion/deletion or elimination-order changes require a
fresh plan. The module does not silently adapt an incompatible cache.

## Dependency and reuse theorem
Let a validated baseline contraction use the fixed order v_1,…,v_n,
where each local elimination replaces its complete live bucket of factors
containing v_i with a new factor. The previous six-semiring local proof
establishes each such replacement by finite distributivity. In the fixed
scope graph, the factor IDs consumed at each step are determined solely
by the scopes and fixed order, not by their coefficient values.
Consequently replacing one input table while keeping scope and shape fixed
preserves the DAG of dependencies.

Treat each original factor as a leaf node. Each local bucket contraction is
one derived node with directed dependencies on every factor ID consumed;
the final pointwise product is likewise a node. Their IDs are fresh and
evaluation order topological. A node is a deterministic function of its
fixed scope, variable domains, coefficient semantics and dependency tables.

Let C be the edited original factor ID. Traverse nodes topologically.
The affected set consists of C and every derived node with at least one
dependency already affected. This is exactly the transitive forward closure
in that fixed dependency DAG. All other derived nodes are unaffected.
Induction establishes:
- each unchanged leaf has precisely its old table;
- each unaffected derived node has every dependency unchanged, so its
  deterministic output is exactly its previously verified table;
- each affected derived node is recomputed using all current dependency
  tables, hence matches the corresponding fresh contraction node.

Therefore the incremental tables coincide with the complete fresh local
proof, including final product. Optional final probability normalization
is recomputed from the updated raw final tensor, and zero partition is
refused. All descendants are invalidated even if arithmetic cancellations or
zero factors happen to make certain final values unchanged. No numerical
equality guess is used to reuse a structurally affected node.

## Content binding and independent verification
Each derived-node receipt binds the entire plan digest, node structural
digest (ID, dependency list, eliminated axis, output scope, local assignment
count), exact canonical SHA-256 of every dependency table and exact output
table SHA-256. A cache additionally binds the old input specification,
complete baseline certificate, actual DAG and all receipts.
The public API regenerates and checks the baseline proof and content
bindings before accepting any cache; a digest alone is not taken as a
proof of mathematical correctness, nor a secret authentication token.
The edit's expected old raw factor digest protects against applying an
old patch to a newer version; canonical table comparison also refuses
representation-only no-op edits.

The update producer computes affected local tables using explicit coordinate
environment and scalar Ring loops. The independent transition checker
recomputes those affected tables using the previous checker’s dense stride
enumeration and direct product/aggregation. It derives the affected set from
the validated plan, not from caller-provided invalidation flags. For
unaffected nodes it reconstructs the receipt from the updated dependency
hashes and the old verified table, requiring equality to the old receipt.
The checker compares the complete expected transition (including certificate,
all receipts and metrics) to the supplied one. The resulting full certificate
is compatible with the original independent local checker. Thus reuse of
unaffected proof content does not require recomputing that local arithmetic;
baseline verification is an explicit separate cost and never bypassed for an
untrusted cache.

For mass positive tests, prepare has already proved a newly created local
baseline within the same process, and no untrusted cache mutation occurs
before invoking the internal producer and independent affected-node checker.
This avoids repeating the *same* baseline validation twice in the test
harness. A deterministic subset exercises both public guarded functions
and complete updated ordinary local verification. Every hostile supplied
cache is evaluated through the public validator/transition verifier.
Every positive transition is compared to the full fresh local certificate,
and additionally to the independent small full-assignment oracle or
independent large graph transfer/message recurrence. No unchecked
incremental result is counted as a pass.

## Cost metric
For each derived node, work is its exact local assignment volume multiplied
by (number of dependencies + 1), equal to previous engine's counted
matrix-free semiring multiplication/addition calls. A fresh local
recomputation charges every node; incremental rebuild charges only the
affected nodes. The reported difference is arithmetic rebuild work saved by
reusing known valid receipts after baseline validation. It excludes
one-time baseline proof construction/check, hashing/serialization,
dependency-closure scan, deliberate full fresh comparator and independent
oracle checks. The public validator performed for an untrusted cache is
not free. No elapsed-time, memory, energy, hardware, Toffoli or quantum
advantage claim follows from these node and arithmetic counts. This is a
bounded representation-level repeated-edit opportunity, not an end-to-end
runtime benchmark.

## Experimental design
Exactly 180,000 assigned graph/edit inputs, 30,000 in each of six domains.
Actual factor values, scopes and proposed replacements are substantive input;
unique graph/edit digests are checked, not an ID nonce. Each domain:
- 12,000 positive small graphs with exact complete direct assignment oracle;
- 3,000 positive large chain/tree graphs (14–18 binary variables,
  global oracle limit exceeded), checked by independent direct transfer
  or leaf-to-root message recurrence;
- 6,000 hostile stale-cache counterexamples: forged receipt, changed old
  input without corresponding proof, omitted DAG dependency, omitted
  invalidation, stale dependency binding in transition, altered final output;
- 4,500 malformed/unsupported edits refused;
- 4,500 stale input-content edits refused.

Additional representative repeated edits commit an accepted transition,
validate the new baseline and prove reusing the old version's input edit
is refused. There are no extra numbered cases for these supplemental
checks. Results are saved as compact gzip JSONL (actual input graph/edit,
result disposition and compact digests/costs); selected complete cache,
delta and fresh proof examples are retained for independent replay.

## Reproduce
From this directory, standard Python3:
    python3 run_cases.py
Each domain can also be replayed as a standalone worker with index0..5.
All six workers use deterministic actual semantic inputs, and gzip members
are concatenated in increasing ID order. audit.py separately validates
the resulting compressed case records and replays selected actual inputs
and complete transition examples. No external API or solver is necessary.

## Measured final evidence
All 180,000 assigned records completed with no unexpected failure:
90,000 pass (72,000 small exact global-oracle positives, 9,000 large chain,
9,000 large tree), 36,000 hostile-cache/transition counterexamples correctly
refused and 54,000 ordinary refusals (27,000 malformed, 27,000 stale version).
The streaming audit counted all actual graph/edit digests distinct. Every
positive checked a full fresh certificate and independent direct or transfer
oracle in the primary execution. The separate audit replays 748 selected
actual serialized inputs through public guarded APIs, all42 complete proof
examples, 12 additional consecutive accepted edits, and stale old edits
after every commit. An additional unrelated-factor edit verifies strict
whole-cache version lock. The compressed file SHA pins the specific gzip
artifact; the uncompressed JSONL SHA separately binds deterministic semantic
case records regardless of gzip header timestamp.

| positive input class | fresh local work | rebuilt local work | saved local work |
|---|---:|---:|---:|
| small | 6,436,800 | 3,236,675 | 3,200,125 |
| large chain | 1,620,000 | 514,524 | 1,105,476 |
| large tree | 1,602,000 | 431,624 | 1,170,376 |
| all positives | 9,658,800 | 4,182,823 | 5,475,977 |

Aggregate saved local rebuild arithmetic 56.6942%. Actual reuse:
324,259 of 558,000 derived nodes; 233,741 rebuilt. 77,935 of 90,000
positive inputs save strictly positive local work; the remaining12,065
require full rebuild with no reused node. The figures exclude initial
baseline validation, content hashing, dependency scan, fresh comparator
and oracle checks; they do not establish end-to-end speedup or cost savings.
Primary execution and audit elapsed times are test execution receipts only,
not fair runtime benchmarks.

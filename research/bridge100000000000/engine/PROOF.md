# Exact structural replan with content-bound semantic node reuse

## Scope and advances
This is an opt-in general finite six-semiring structural-edit proof engine
(structural_replan.py) and a native conservative specialization
(native.cpp). It advances fixed-schedule input-table increments to atomic
factor insertion, deletion, and replacement with changed scopes and
changed elimination order. Fixed variables, domain sizes, retained axes,
semiring and normalization policy are preserved during a transaction.
No foundational absolute shtuka theorem, arbitrary graph solver,
unrestricted operator geometry, or physical quantum advantage is claimed.

The general implementation supports the finite commutative semirings
Boolean, counting, nonnegative rational probability potentials, signed
rational, complex rational Q(i) coherent amplitudes, and min-plus
extended rational costs. It uses exact Fraction coefficients and finite
local assignment tables, with explicit graph size, factor/table,
local cap4096, total work2 million and encoded scalar resource limits.
Probabilities are normalized only after completion, zero partition refused.
Complex amplitudes are added coherently, not converted to probability
inside contraction. No full hidden-variable enumeration is needed by
the local proof engine. An independent direct oracle has joint
assignment cap8192 for testing.

## Exact structural transaction
A baseline cache includes exact original spec, old independently verified
local proof and a SHA-256 binding of both. An atomic transaction contains
the expected whole cache version, list of insert/delete/replace ops, and
new hidden elimination order. Each delete or replace names an original
factor index and exact old raw content digest. Targets cannot repeat;
insertions refer to original positions (multiple insertions retain list
order). All edits apply to that one baseline, in a temporary new graph.
A replacement must actually contain a valid factor dict; deletion is a
distinct operation. New factor scope and values are validated against
the fixed original domains. A replacement of data representation only
with unchanged semantic tables and order is refused as a no-op. No
successful new cache is issued until the proof of the complete transaction
is verified. Public update checks old baseline from scratch locally;
public verification reconstructs and checks the expected complete
transition. Public commit verifies it, removes obsolete reuse metadata
to form a fresh baseline certificate, and independently checks that
baseline before issuing it. This supports a sequence of structural
transactions and rejects transactions intended for an old cache version.

## Replanning and exact semantic reuse theorem
For a local elimination of hidden variable v, finite distributivity yields

    ⊕_(x_v) [(⊗_(f∈T) f) ⊗ (⊗_(f∈U) f)]
      = [⊕_(x_v) ⊗_(f∈T) f] ⊗ (⊗_(f∈U) f),

where T is precisely every current live factor containing v, and U
the rest. This identity is valid for each selected commutative semiring.
If T is empty the product is the multiplicative identity and the sum
contributes one identity per state of v. The resulting factor has scope
union(T) minus v, and is consumed as a new live factor with a fresh ID.
Induction over a complete hidden-axis order proves the final retained
tensor. The new planner recomputes each complete bucket and current
live factor set; it does not assume the old IDs or dependencies survive
an insertion/deletion or scope/order change.

For a bucket, define the exact semantic key:
    (semiring tag, local variable cardinalities,
     eliminated axis or final marker, ordered output axes,
     sorted multiset of literal dependency tables).

Each literal table includes its ordered scope and exact canonical
typed values. Sorting the dependency multiset is justified by
commutativity; multiplicity is retained. The key is stored as exact
canonical JSON TEXT, not a hash-only comparison. Two buckets sharing the
same semantic key produce the same table, because they evaluate the
same finite expression and aggregate over identical states. Different
numerical factor IDs or unrelated graph ancestors are immaterial.
This remains valid if a changed ancestry is independently proved to
produce the same actual dependency table. A node is reused only when
its key matches a baseline proved node's literal key and output table.
A mismatch is not a proof of impossibility of other valid reuse;
it triggers exact local arithmetic rebuild. The baseline lookup rejects
inconsistent old signatures. This conservative equality criterion
avoids an unsafe heuristic that would reuse by ID, shape, approximate
value, or support alone.

A new certificate lists each new bucket and IDs, exact semantic key,
literal output table, reused old node ID if any, local work and final
output. The independent verification path re-derives every new bucket,
recomputes unmatched tables by independent dense-stride direct product
and aggregation, matches every reused literal old proof, and checks
complete expected transition. A baseline proof is re-derived without
reuse using the independent arithmetic path. Metadata and value
comparisons also require canonical type-sensitive digest equality;
Python numerical equality alone is insufficient (e.g. True=1).
Hostile supplied caches are never authenticated merely by a recomputed
hash. This is bounded exact replay, not an asymptotically succinct
cryptographic proof. Complete fresh local tables and direct small
global oracle are separately compared in the actual general tests.

## Analytical finite domain: exactly 18,000,000,000 distinct inputs
Fix eight binary hidden variables x0,…,x7 and one binary retained y.
For j=0,1,2,3 define old branch factors

    A_j(x_(2j), x_(2j+1)),  B_j(x_(2j+1), y).

There are eight 2×2 literal input tables, hence32 entries. For each of six
semantic domains fix TWO DISTINCT allowed typed values at each position:
Boolean false/true, integer counts1 or2, positive rational probabilities
1/2 or1, signed rational values with different magnitudes1/2 or1,
complex rational pairs (two distinct exact choices), and half-integer
min-plus costs or infinity. The explicit mapping is implemented in both
general_cases.py and native.cpp. For parameter integer i∈[0,3,000,000,000),
its32 binary digits select these actual matrix entries. Since
3,000,000,000<2^32 and choices are distinct at every slot, different i
give different actual mathematical old input tables, not just metadata.
The six coefficient tags distinguish otherwise coincident representations.

The actual structural transaction for every parameter is:
- change old B0 scope (x1,y) to (x1,x3), same actual four entry values;
- delete A1(x2,x3);
- insert unary C(x2) whose two values are the first row of the old A1;
- replan the fixed hidden order x0,…,x7 (factor IDs shift after deletion).

The resulting new graph has branch x0–x1–x3–y, independent unary x2,
and the two unchanged branches x4–x5–y and x6–x7–y.
All scope changes are valid binary shapes. All transactions have exact
correct old version/content binding by construction, no duplicate
target, no malformed value, and genuinely changed structure for every i.
All original and new local bucket unions involve at most two binary
variables (peak4 local assignments); the final retained table has two
entries. Positive probability factors ensure strictly nonzero partition
for both graphs even after structural edits. The other domains allow all
their chosen typed values, including min-plus infinity and complex
cancellation. Arithmetic resource caps therefore hold for every input
of this bounded family.

Thus the general distributive proof and exact semantic-key theorem
apply to EVERY member, and every such defined valid transaction is
mathematically admitted within this bounded model. This is analytic
coverage, not a claim that every member was individually run.
Compressed cardinality certificate: partition the 32-bit parameter by
16-bit high prefix. Since

    3,000,000,000 = 45,776 × 65,536 + 24,064,

for each coefficient domain, high prefixes0…45,775 contain all65,536
low-bit assignments, prefix45,776 contains low0…24,063, disjoint and
complete. Six typed domains give274,656 complete prefix classes plus6
partial classes, exact total18,000,000,000. This arithmetic and the
interval endpoints were independently recomputed. It is not a count of
agents, repetitions, or synthetic IDs that do not alter data.

## Conservative native specialization and individual exact sample
Native execution samples distinct i=1000k, k=0…2,999,999, except the
last sample is i=2,999,999,999 (final analytical endpoint).
Six domains thus 18,000,000 individually executed actual inputs, spread
across the entire analytical interval. General Python adds600 analytical
inputs i=29,999 j ×1000+1, j=0…99 per domain, provably disjoint from native
sample. Analytically covered but not individually executed:
17,981,999,400. The remaining4,800 general test inputs are distinct
other structural, hostile and composable cases outside this count.

Native uses the same fixed graph and typed input mapping, with exact
integer numerator representations: rational/probability/complex each
original table denominator2, each derived product denominator known
from the number of original factors; minplus costs numerator over2
with explicit infinity sentinel, counting/Boolean exactly integral.
No floating point semantic arithmetic. Each full product has at most
eight original factor terms, each numerator L1 norm≤2, and each
retained output sums at most256 hidden assignments. Upper bound
2^8×256=65,536 on numerator L1 norm; signed64-bit safe. The unary
insertion remains an original factor denominator2. Finite minplus sums
bounded far below infinity sentinel. Source stores literal scope,
entry values and denominator scale in each table.

Native reuses precisely the guaranteed unchanged nodes x0 and x4,x5,x6,x7
by exact literal dependency/axis/scale comparisons with old baseline
receipts, even though leaf IDs shift. It conservatively rebuilds x1,x2,x3
and final output (a general content signature can sometimes also match
x3 numerically). It independently computes old branch direct path-sum
tables and new triple-path/unary/unchanged-branch sums, checking every
old/new derived table for EACH executed sample. Every1024th domain-local
sample runs a separate literal full256-hidden-assignment oracle on both
old/new graphs, and refuses a forged scope receipt. Native kernel is a
fixed structural family demonstration, not the general untrusted
transaction API; the standalone Python engine provides that API.

## Exact actual results and limits
Native 18,000,000 actual passes, zero failures; 35,160 literal full-graph
old/new sample checks and 17,580 supplementary hostile scope-refusals
(they are not new distinct analytical inputs). The nine derived nodes
have exactly five guaranteed reused and four rebuilt per instance. Count
native local producer operations: U0 sum2 calls, new x1 factor6 calls,
x2 unary sum1 call, x3 factor6 calls, unchanged two branches each8
calls, final4-factor product6 calls. Fresh new local37, rebuilt19.
Measured native aggregate666,000,000 fresh local work,342,000,000 rebuilt
(324,000,000 saved,48.6486%),90M reused nodes and72M rebuilt. These are
fixed exact local producer call counts and not wall-clock throughput;
baseline validation, semantic key processing, oracle, and receipt
costs are not included. Native and general work-count conventions
differ (general includes identity multiplies/adds); do not conflate.
Native actual block ledger has180 blocks with deterministic input/output
checksums and disjoint sample index ranges. Checksums are compact
diagnostics, not themselves exhaustive cryptographic proof.

General actual5,400 distinct graph/transaction cases:3,600 pass,
600 malformed/stale refused,1,200 hostile counterexamples refused,
0 failed. 600 analytical family disjoint samples,1,800 varied changed
structure,1,800 hostile,1,200 composable. Every accepted update matched
complete fresh independent local tables and direct full assignment oracle;
every composable case verifies second committed replan and refuses old
transaction reuse. Positive generic metrics:17,400 derived nodes,
4,483 reused,12,917 rebuilt; local work280,728 fresh /238,014 rebuilt.
Metadata tamper audit checks13 type-confusion substitutions (old proof with
recomputed cache digest, update and commit), including equal-by-Python
Boolean/int/float replacements, rejected. All18 complete general example
proofs independently replayed and committed.

Total actual distinct executed cases18,005,400 including general
extra cases. Analytical18B coverage and actual samples are reported
separately, not added together. The proofs do not establish end-to-end
speed, broad graph superiority, arbitrary noncommuting factor reorder,
variable-domain changes or complete absolute shtuka mathematics.

## Reproduce
From this directory (Python3 standard library; optional C++17/OpenMP):
    python3 general_cases.py
    g++ -std=c++17 -O3 -march=native -fopenmp native.cpp -o native
    ./native 3000000 100000 native-blocks.tsv 3 > native-run.log 2>&1
    python3 audit.py

Public general API: prepare, validate, update, verify_update, commit,
direct_oracle. Source, complete example certificates, per-case general
records, native block ledger, analytical cardinality and independent
audit are checksum-pinned. No external API or solver.

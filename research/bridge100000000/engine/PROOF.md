# Native fixed-DAG typed atomic batch contraction (18 million cases)

## New capability and explicit scope
This is a bounded native C++ continuation of the earlier exact incremental
six-semiring graph proof. A change to two distinct input factors is validated
atomically against one baseline version; their dependency closures are
united, and overlapping affected nodes are recomputed exactly once. It
compares against two successive single-factor updates and full fresh
recomputation. It is not a general dynamic graph, arbitrary-size tensor
runtime, absolute shtuka theorem, or universal software/quantum advantage.

The supported graph is fixed. Hidden variables x0,…,x5 and retained y are
binary. Original factors are A_j(x_(2j),x_(2j+1)) and
B_j(x_(2j+1),y) for j=0,1,2, plus center G(y). All factor tables are
explicit finite typed mathematical data. For each branch,

    U_j(z)=⊕_x A_j(x,z)
    V_j(y)=⊕_z U_j(z)⊗B_j(z,y)
    Z(y)=V_0(y)⊗V_1(y)⊗V_2(y)⊗G(y).

Seven derived nodes in topological order are U0,V0,U1,V1,U2,V2,Z.
Each leaf or node has a stable explicit ID. Every derived dependency
list is compiled into the bounded source and independently checked in
the audit by the mathematical branch graph.

## Typed exact arithmetic
Six semantic domains are separate compile-time tags and mandatory cache
AND batch tags: Boolean OR/AND; nonnegative integer counting; positive
rational probability potentials; signed rational; complex rational Q(i)
amplitudes; rational min-plus with infinity. No floating-point arithmetic
is used for semantics. Switching domain tag is refused. Two bounded
distinct values per original table position encode actual data:
Boolean false/true, counting 1/2, positive rational 1/2 or1,
signed rational numerators of magnitude1 or2 over2, complex Gaussian
integer pairs over2, and finite half-integer min-plus costs or infinity.
The counting notation 1/2 here denotes the two integer choices 1 and 2,
not rational division.

For rational, probability and complex domains, original factors have
denominator2, intermediate U_j denominator2, V_j denominator4, final
Z denominator2^7. Integer numerator products/sums therefore give exact
values with a known common denominator at each node, not an approximation.
Counting has denominator1. Boolean has its own add/multiply semantics.
Min-plus keeps all finite costs as integer numerators over2 throughout;
multiplication adds costs and infinity is absorbing. Sentinel1,000,000,000
is provably outside all possible finite costs (each factor cost numerator
between −2 and7; finite total between −14 and49).
Original complex L1 numerator norm≤2, as are absolute rational/count
numerators. Any full term numerator norm≤2^7 and there are 64 hidden
assignments, so all final numerator norms ≤8192. All intermediates are
smaller; signed 64-bit arithmetic has ample exact headroom.
No unbounded fraction inputs, arbitrary domains or other coefficient
encodings are admitted. Probability normalization is exactly the rational
pair Z(y)/Σ Z(y), checked after the complete raw contraction; all input
probability potentials in this fixture are positive. Complex amplitudes
are combined before any eventual Born rule, which is not performed here.

## Atomic batch admission and exact dependency theorem
A batch has mandatory same-domain tag, exact current graph version, exact
old table content and replacement values for each of two distinct input
factor IDs. The bounded API also allows one edit for sequential comparison.
It checks all edits against the same immutable old cache, rejects duplicate
factor ID, invalid index, stale expected old content, stale whole version,
invalid shape/value, no actual change or wrong domain. A proposed new graph
is built in a local temporary; there is no externally visible partial
success before every check. Failure leaves the existing cache and caller's
output object unchanged (explicit native sentinel checks).

Actual table encoding is injective within a declared domain: each slot
has two distinct allowed values, and the 26-bit content version is
reconstructed by comparing every actual leaf table entry against those
two values. Wrong shapes or unrecognized values cannot map to a version.
The domain tag disambiguates numerically coincident content across domains.

For a fixed factor DAG, each derived node is a deterministic function of
its dependency tables and declared semiring. Starting with both changed
leaf IDs, traverse topological nodes. Mark a derived node affected iff
one of its dependencies is marked. This is precisely the union of both
transitive forward dependency closures; recompute each marked node once.
For an unmarked node, all immediate dependencies are unchanged by induction,
so its previously proved output is unchanged. For marked nodes, using
current dependency tables recomputes exactly the fresh result.
Induction in topological order proves equality of all seven derived
tables, including final Z, with fresh contraction. If values coincide
by cancellation, structurally affected nodes are still rebuilt. Two
distinct accepted edits commute as simultaneous replacements; native
cases check reverse batch order and two successive single-edit order
against the same final complete cache. In the successive path, the
second edit's expected whole version is updated to the intermediate
version; its distinct target's original table is unchanged.

## Exact receipts and verification
Each derived receipt retains node ID, explicit dependency IDs, literal
complete input dependency tables and literal output table. The cache
has mandatory domain, full actual graph and exact content version.
Reusing a node requires exact literal receipt equality under its current
dependency tables and equality to the verified old cache. This is
collision-free equality on this bounded data, not a hash-only certificate.
Public apply and transition verification validate the baseline from an
independent fresh calculation and regenerate receipts. The runner's
internal fast route is invoked only after old baseline was independently
verified in the same process, before any untrusted mutation. Hostile
supplied-cache paths use the guarded API, not a trusted bypass.

The producer computes U as two-entry sum, V as two-entry multiplication
and sum over its already built U; final Z multiplies the three branch
messages and center. Independent fresh recomputation uses direct original
factor pair path sums (four (x,z) terms for each branch output), plus
separate U calculations, and a different final parenthesization.
Every one of 18 million cases compares complete old baseline and legitimate
new intended batch's seven derived tables to independent fresh results,
including control cases. Fresh verification independently computes expected
invalidation by directly examining branch leaf sets rather than the
producer's topological closure. It compares all literal receipts, tables,
domain/version and work. An additional deterministic sample at every1024th
domain-local index uses direct full64-hidden-assignment literal multiplication
for both old and new and exercises public guarded apply/verify entrypoints.

Four hostile cache/transition modes corrupt a cache node table, corrupt
cached dependency content, omit/invert an affected mask bit, or corrupt
a transition receipt. The native validator must reject, and failed apply
must preserve the sentinel result. Seven malformed batch modes: duplicate
factor ID, stale expected table, stale version, wrong shape, semantic
no-op, out-of-range factor ID, and wrong domain tag. Refused batch attempts
must leave the supplied output unchanged. Every control also computes and
verifies the associated legitimate fresh batch, rather than counting a
constructed outcome without executing the relevant mathematical input.
The Python witness audit directly verifies actual numerical inputs and
outputs; malicious mutation decisions themselves are the native verified
checks, not a Python reimplementation of every hostile receipt.

## Exact 18,000,000 input diversity and compact block ledger
Domain d contributes IDs 64,000,000 + 3,000,000 d … plus 2,999,999.
Each domain-local integer i∈[0,2,999,999] maps to the first22 actual
leaf table bits, since 3,000,000<2^22; four additional actual table bits
are a deterministic unsigned mixer of i. The two allowed values at
every slot are distinct. Consequently two different i yield different
actual old mathematical factor tables, not merely different metadata
IDs. Six mandatory coefficient domains separate the typed families.
The batch target IDs and toggled entries are determined reproducibly
from i/old content and are actual differing replacements. Controls
modify the proposed batch or cache as described; the old mathematical
table remains distinct. This is a finite deliberately bounded
two-choice data family, not representative evidence for arbitrary graphs.

Each domain uses the first1.8 million for valid atomic batches, next0.6
million for hostile cache/transition counterexamples, final0.6 million
for invalid/stale batches. All actual case outcomes are checked by the
native program. Each block100,000 consecutive executed inputs produces
an exact status/work/count receipt with rolling 64-bit input and result
checksums over actual typed tables, legitimate batch data, control mode
(and malformed batch), independent fresh tables and actual disposition.
The checksums are compact deterministic diagnostic checks, not a
collision-free per-case certificate; the actual equality checks are
literal content comparisons in the native loop. The per-block file is
SHA-256 pinned. The source completely regenerates any case and control;
witnesses.jsonl preserves selected full literal old/new graphs, edits,
all seven traces and expected disposition.

The independent Python audit checks all180 block ID ranges, counts,
full-old/fresh-new verification counts and full-assignment sample counts;
derives work and node aggregate independently from the batch target
period (lcm(28,192)=1344); and recomputes all witness traces using Python
Fraction or exact complex pair arithmetic and full64-assignment direct
enumeration. This separately checks the fixed denominator and coefficient
semantics, not simply the native checksum strings.

## Cost metric
The actual native producer uses two semiring additions per U node,
four multiplications plus two additions per V node, and six
multiplications at final Z. Fresh producer work is30 semiring calls
and seven derived nodes. Each batch or successive single edit charges
only nodes it actually recomputes, using exactly these call counts.
The metric excludes initial baseline creation/check, receipt equality
and copies, change admission, DAG traversal, independent fresh comparator,
full-assignment witness checks, normalization postprocess and ledger
generation. Atomic overlap removal is an algebra-operation count
advantage over repeated single edits and over complete producer rebuild
on this graph, not wall-clock throughput, memory, energy or Toffoli
improvement. No arbitrary treewidth, graph structure edit, variable-rank
operator domain, quantum hardware or absolute shtuka theorem is claimed.

## Reproduce
From this directory (C++17 compiler and OpenMP, Python3 standard library):

    g++ -std=c++17 -O3 -march=native -fopenmp batch.cpp -o batch
    ./batch 3000000 100000 blocks.tsv 3 > run.log 2>&1
    g++ -std=c++17 -O3 -march=native -fopenmp witness.cpp -o witness
    ./witness > witnesses.jsonl
    python3 audit.py > audit.log

The arguments are exact cases per domain, maximum block size, ledger
path and thread count. Full declared run is 3M/domain. No external
solver or service. Kernel source and final receipts are checksum-pinned.

## Final measured evidence
Typed-domain hardened run completed18,000,000 distinct cases, zero unexpected
failures. A preliminary same-input run also completed, but these cases are
NOT counted twice. Final unique corpus:
- 10,800,000 exact successful atomic batches, including strict batch
  work advantage over two successive edits and reverse-order equality;
- 3,600,000 hostile corrupted cache/transition controls correctly rejected;
- 3,600,000 malformed/stale/wrong-domain batch controls correctly refused;
- 18,000,000 independent old and 18,000,000 independent new complete
  fresh trace comparisons; 35,160 literal full-graph sampled checks.
All180 block ranges and exact arithmetic work/node aggregates independently
audited. 108 complete native witness records independently reconstructed
with exact Python arithmetic and direct full64-assignment enumeration,
216 old/new literal witness replays. No failed cases.

| positive workload | recomputed nodes | local semiring operation calls |
|---|---:|---:|
| fresh producer rebuild | 75,600,000 | 324,000,000 |
| two successive single edits | 49,371,504 | 259,200,288 |
| one atomic batch union | 37,028,640 | 185,143,104 |

Batch vs successive: −74,057,184 calls (28.5714%);
batch vs fresh: −138,856,896 calls (42.8571%). All counts arise from
actual native local recomputation, and independently from the structural
periodic audit. Final native session elapsed32.35 seconds under its
actual environment, recorded solely as an execution receipt, not a fair
speed comparison. The scoped cost metric excludes baseline verification,
fresh/oracle comparisons, receipt and other non-semiring overheads.

# Finite local proof-carrying contraction (six semirings, opt-in)

## Scope
This module advances the earlier finite scalar bridge, without changing its
source. It validates finite factor-graph contraction by local elimination
certificates without enumerating the complete graph assignment space. This
is a scoped computational proof mechanism, not a foundational absolute
shtuka theorem or universal computational/quantum advantage.

Supported coefficient systems: Boolean (OR/AND); nonnegative integer
counting (+,×); nonnegative rational probability potentials (+,×);
signed rational (+,×); exact complex rational Q(i) (+,×); min-plus
extended rationals (min,+, infinity). Probability input factors lie in
[0,1] but intermediate potentials need only be nonnegative; optional
normalization is applied exactly once to the complete retained output,
and zero partition is refused. Complex amplitudes aggregate coherently
before any eventual separate Born rule; the code never squares magnitudes
inside contraction. All six systems are commutative semirings.
The noncommutative ordered-operator engine from the previous round is
separate and not silently subjected to commutative regrouping.

## Theorem: local elimination suffices
Let finite variables V have domains D_v, with retained variables K and
scoped semiring factors f_j. The requested output is

    Z(x_K) = ⊕_(x_(V minus K)) ⊗_j f_j(x_(S_j)).

For hidden variable v, partition live factors into T (scope contains v)
and U (scope excludes v). Associativity, commutativity and finite
distributivity imply

    ⊕_(x_v) [(⊗_(f∈T) f) ⊗ (⊗_(f∈U) f)]
      = [⊕_(x_v) ⊗_(f∈T) f] ⊗ (⊗_(f∈U) f).

Replace exactly all T factors by one factor on the union of their scopes,
minus v. If T is empty, the product is the multiplicative identity and the
summation contributes the appropriate sum of identity once per v state.
No dependent factor may escape an elimination and no independent factor
may be deceptively dropped. Induct over an order covering every hidden
variable exactly once. Every elimination step preserves the full
retained tensor; the final pointwise product of remaining factors is
therefore the desired complete retained output. Optional probability
normalization is a separate final exact operation.

## Certificate and independent local checker
The producer uses explicit factor dictionaries and local environment
projection. The certificate binds the canonical input digest and
coefficient tag, exact hidden variable order, resource policy, and
for each step:
- eliminated variable and exactly the complete live bucket factor IDs;
- fresh new factor ID and exact new table scope and canonical values;
- exact number of local assignments needed to obtain that table.

It also contains every final live factor ID, unnormalized final table,
normalized (or unnormalized) output, peak local assignments and aggregate
operation accounting.

The independent checker reconstructs the original live factor list,
validates that the hidden order is a full permutation, derives the
complete bucket and expected scope by itself, and rejects omitted,
extraneous or reused IDs. It does NOT trust the producer's output
values or claimed assignment count. At each step it enumerates only
the local bucket union, calculating dense table strides independently,
computing direct per-assignment product and separate aggregation.
Its arithmetic is independently implemented from the producer's
Ring.add/Ring.mul methods. Equality of each full local table with the
claimed canonical typed table is required. The checker then updates
its own live factors from the independently computed values. It checks
all final IDs, exact final values/normalization, assignment budgets and
operation counts, and rejects malformed certificate schemas. Each
verified local table is a valid instance of the finite distributivity
identity; induction supplies global correctness with no full graph
enumeration. This is a replayable proof-carrying certificate, not a
cryptographically authenticated or universally succinct proof.

If q_i = product of domain sizes over the i-th bucket's union (including
the variable being eliminated), and m_i is the number of factors in
that bucket, the producer/checker arithmetic count is O(Σ q_i(m_i+1)),
plus final output product. A bound on induced width means q_i≤d^(w+1)
for maximum domain cardinality d and induced width w under that order.
Global assignment volume need not be visited. This statement concerns
counted algebra operations, not wall-clock asymptotics with unbounded
integer arithmetic or input/output overhead.

Resource policies are explicit: up to256 variables, domain size≤16,
up to1024 original factors, each original table≤4096 entries, local
assignment cap≤4096 (caller may request lower), total local work
≤2,000,000 counted calls; canonical scalar output and producer
intermediate arithmetic limited to4096 bits per numerator/denominator
or integer, and exact rational input strings≤256 characters. These
are admission limits, not mathematical impossibility results. The
checker re-derives table sizes, uses its own cap, and will not admit
a certificate that asks for a more permissive local policy. Bit
complexity beyond the stated bounded representation and resource
budgets is not proved.

The optional direct oracle rejects full joint assignment volume above
8,192. It instead enumerates every complete assignment for its small
admitted inputs, independently validates row-major addressing and
literal product/sum. It is not called for scalable proofs other than
checking its explicit refusal. The large graph fixtures additionally
use a separate chain/cycle transfer or leaf-to-root message recurrence
on the original graph and compare the complete output, rather than
relying on a second global enumeration or on producer trace metadata.

## Exact evidence and negative cases
18,000 unique actual input graphs (IDs64000–81999), no ID/nonsemantic
nonce in their factor payload. Each domain contributes:
- 1000 small positives, exact independent full assignment oracle;
- 500 large positives, exact separate transfer/message recurrence;
- 500 tampered certificate counterexamples to blind trace trust;
- 500 malformed typed input refusals;
- 500 resource bad-order refusals on otherwise valid stars, with
  same graph under leaf-first order exact certified.

Total 9,000 positives, 3,000 tamper counterexamples, 6,000 refusals,
zero unexpected failed outcomes. Large graphs have 18–32 binary
variables (chain, binary tree, cycle), full assignment upper volume
4,294,967,296 and verified maximum local assignment volume8. This
is not a fair runtime speed benchmark; it demonstrates actual
bounded local computation with full enumeration inadmissible. The
dangerous star order eliminates center first, requiring >64 local
assignments; safe leaf order is exact with peak≤4 and verified
under the same cap. Refusal therefore means resource-policy
rejection of the proposed order, not impossibility of contraction.
Tampered proofs alter a typed result, live bucket membership, new ID,
order step, final factor list, final output or claimed local cost;
each is independently refused. Cases store actual graph payload,
output/certificate digests and compact counts; 78 complete example
certificates preserved for transparent reproduction. Every serialized
case regenerates its certificate and rechecks its evidence exactly.

## Reproduce
Python3 standard library only, from this directory:

    python3 run_cases.py
    python3 replay_cases.py

Public API local_trace.py: build_certificate(spec,order,local_cap);
verify_certificate(spec,certificate,local_cap); certify; direct_oracle;
greedy_order. The six-domain input schema follows prior scalar bridge:
semiring, variables (finite cardinalities), factors (scope, row-major
values), keep axes and optional normalize for probability. No dependency
on older code and no external side effects. Exact mathematical scope
remains finite commutative semiring factor graphs and explicit finite
local order, not arbitrary graph/treewidth optimization or unknown
mathematical representations.

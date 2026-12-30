# Finite typed representation bridge (experimental)

## Statement and boundaries
This is an exact finite commutative-semiring factor-graph elimination and
coordinate-transport implementation, not a foundational absolute shtuka theorem,
not a new general algebra, and not a claim of quantum or STEM-wide superiority.
Its mathematical foundation is finite distributivity. The project artifact is
a reusable API with exact semantic tags, independent direct enumeration,
fail-closed bounded verification and explicit refusal evidence.

Let variables V have finite integer-labelled domains D_v, retained axes K, and
factors f_j depending on scopes S_j. For the selected coefficient system R,

    Z(x_K) = ⊕_{x_(V minus K)} ⊗_j f_j(x_(S_j)).

| semantics | coefficient carrier | ⊕ | ⊗ | zero | one |
|---|---|---|---|---|---|
| Boolean | {false,true} | OR | AND | false | true |
| counting | nonnegative integers | + | multiplication | 0 | 1 |
| probability potential | nonnegative rationals | + | multiplication | 0 | 1 |
| signed rational | rational field | + | multiplication | 0 | 1 |
| complex amplitude | Q(i) | complex addition | complex multiplication | (0,0) | (1,0) |
| min-plus | Q ∪ {∞} | min | extended addition | ∞ | 0 |

Probability inputs are individually constrained to [0,1] but intermediate
potentials live in Q≥0, because sums are not generally bounded by 1. Optional
normalization is applied once to the complete retained output, with zero
partition refused. Amplitude terms are added coherently before a separate
Born conversion |Z|²; optional normalized Born output refuses a zero norm.
A Q(i) representation is a restricted exact arithmetic model, **not** arbitrary
unitary quantum simulation (e.g. 1/√2 is not in Q(i)).

## Elimination proof
For variable v not retained, factor collection is partitioned into touched
T={j:v∈S_j} and untouched U. For every fixed assignment to other variables,

    ⊕_{x_v} ((⊗_{j∈T} f_j) ⊗ (⊗_{j∈U} f_j))
    = (⊕_{x_v} ⊗_{j∈T} f_j) ⊗ (⊗_{j∈U} f_j).

This follows by finite distributivity and commutativity. Replace T by the
summed factor on (union of T scopes) minus v. If T is empty, the product is
the multiplicative identity and the elimination still correctly contributes
the sum of one for every v state: domain cardinality for arithmetic counting,
true for Boolean and zero for min-plus. Induct over the full elimination order.
The retained output factors then multiply pointwise. Empty graph and empty
output axes are permitted, with single scalar entry. The exact normalizing
postprocess is defined above.

The elimination program uses actual local intermediate tables; the independent
oracle instead enumerates every full joint assignment, independently calculates
row-major strides and direct products/aggregation, then normalizes separately.
Every accepted certificate checks complete output equality with that oracle.
Finite direct enumeration and the bounded cap (200,000 assignments, factors
128, variable cardinalities at most64) prohibit a claim about scalable arbitrary
graphs. The verification function regenerates the certificate, checking graph,
order, trace, operation cost, output and oracle digest; this is a replayable
certificate, not a compact asymptotic proof or cryptographic authentication.

## Transport proof
Let a variable rename be injective and each state map π_v:D_v→D_v be a
bijection. Let each factor axis list be bijectively reordered, and define

    f'_j(π(x) indexed in new axis order) = f_j(x indexed in old axis order).

There is a bijection of full assignments, including one between all hidden
states for a fixed retained assignment x_K and its image π_K(x_K). Each term is
identical. Finite commutative aggregation therefore gives
Z'(π_K(x_K))=Z(x_K). Normalization is preserved because retained assignments
also have a bijection. The implementation rereads both charts using independent
full enumeration and pulls the target tensor back to the original axis order
and state labels, checking every retained cell exactly. Nonbijective state,
variable, and factor-axis maps are refused. This is coordinate transport,
not arbitrary changes of semiring or geometry.

## Results
IDs640–819: exactly 180 case records in cases.json. Each domain has
20 positive, 5 malformed refused, and 5 semantic counterexamples. There are
zero unanticipated failed cases. All120 positives independently reverified
from serialized input, reverse order, renamed/permuted axis and state chart,
and tampered certificates. Additional bounded scalar arithmetic laws: 1,706
checks over representative values; not used as a substitute for the
distributive derivation.

24/120 positive cases have strict lower measured add+multiply call counts,
4 per domain. Aggregate count14,916→6,084 (−8,832, 59.21%). These wins are
intentionally constructed poor-default star elimination orders; the other96
do not demonstrate a strict improvement. This is a bounded arithmetic
operation-count metric, not wall-clock speed, latency, memory bandwidth,
Toffoli/CNOT, quantum advantage or generalization to real workloads.

Five distinct controls per domain illustrate why domain tags matter:
Boolean existence is not multiplicity; counting is not Boolean support;
raw nonzero weights are not normalized probabilities; signed cancellation
must not become absolute-value summation; coherent complex amplitude
cancellation must happen before squared magnitude; independent min-cost factors
may attain minima at different shared assignments. Each erroneous result is
opposed to the exact certificate, and a nonbijective state map and tampered
output certificate are independently refused. No model-trained semantic
identification or cross-domain equivalence is inferred.

## Reproduce
From this directory, Python3 standard library only:

    python3 run_cases.py
    python3 test_engine.py

representation_bridge.py is the reusable API. evaluate, oracle, certify,
verify, transport, transport_certificate, optimize, and born_probability are
the public functions. Refused denotes bounded semantic/resource rejection
rather than a silently approximated result.
cases.json, summary.json, test.log, and unit-test.log are replay receipts.

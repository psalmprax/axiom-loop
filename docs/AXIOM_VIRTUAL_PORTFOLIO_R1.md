# AXIOM-VIRTUAL R1: cross-representation exact basis probability

## Scope and reproducible checkout

Implements a generic exact **classical virtual computation** entry point for an initial computational basis state |0…0>, supported Clifford+T, CCX/CCZ, CX/CZ, SWAP gate vocabulary, and a finite list of queried output basis probabilities. It does not expose a generic 64/128-qubit dense statevector, arbitrary input amplitudes, physical quantum speedup, or arbitrary-width execution guarantees. Resource caps and exact rejection are explicit. The R2.1 arithmetic and decoder evidence remains unchanged. This work concerns ordinary circuits and non-cryptanalytic scientific examples.

From the AXIOM-LOOP checkout, with cooperating source checkouts in adjacent directories:

```bash
export PYTHONPATH=.:../axiom-ir-gtc/src:../scientia-ir/src:../ap-ir-r1
python -m axiom_loop.quantum.virtual_portfolio \
  docs/examples/virtual-portfolio/product-rotation-128.json \
  /tmp/product-128-result.json
python -m axiom_loop.quantum.virtual_portfolio \
  docs/examples/virtual-portfolio/connected-magic-tail-64.json \
  /tmp/magic-tail-64-result.json
python -m axiom_loop.quantum.virtual_portfolio \
  docs/examples/virtual-portfolio/hard-mixed-24.json \
  /tmp/hard-mixed-result.json --path-branch-budget 8 --frame-support-cap 16 --dense-limit 12
```

The input JSON contains `n`, `circuit` (ordered gate arrays, e.g. `["H",0]`, `["CX",0,1]`), and `queries:{"basis_probabilities":[0,3]}`. Output contains status, exact probabilities as `[[a,b,c,d],e] = (a+b ζ8+c ζ8²+d ζ8³)/2^e`, source/candidate digests, independently checked rewrite/partition receipts, selected backend by factor, explicit resource failures, and cache accounting. Complex approximation is only a diagnostic. `BOUNDED_STOP` returns exit status 2 and no probabilities; invalid inputs raise. Maximum requested width is 256, gate cap 20,000, query count ≤64, dense fallback cap ≤16. The exact branch, frame support and compiler limits are independent bounds. See source for backend term/path caps.

## Implementation and independent proof gate

1. Virtualize SWAPs by relabeling subsequent gates and track an explicit logical-output→physical permutation. Use conservative exact commutation, inverse cancellation, phase fusion and H-CX/H-CZ color-change identities; no dropping global phases. Separate APEDP module `vqc_rewrite_verifier.verify_rewrite` replays each step with exact local cyclotomic unitary certificates and checks output permutation and digests. Candidate cannot execute before admission; no numerical equivalence or proposer-supplied verifier override.
2. Prove disconnected tensor factors after rewrite by independent APEDP partition and exact local relabel/order verification. Compute components in one stable source gate pass. Identical canonical local wire/gate tuples share execution: combine all unique local basis queries for each structure, compute once, multiply exact ring probabilities. Source-level support partition and GTC's factorized Clifford frame are complementary, not assumed equivalent.
3. Static route uses free Hadamard path-variable upper count after output-rank constraints, worst-case Clifford-frame support growth from non-Cliffords, and bounded dense width. If disconnected magic preparation precedes only a Clifford tail, try factored frame before an otherwise explosive Cartesian frame. Route selection was fixed before the measured panel; no seed, latency or returned probability used to choose it. Bounded fallback failures remain in ledger. Exact source circuit digest is bound to the query.
4. Runtime backends are SCIENTIA-X exact affine-support/mod-8 path solver; AXIOM-GTC exact Clifford frame and factored frame; bounded exact dense cyclotomic reference. Absolute global phase is not exposed by GTC; common query is probability, not amplitude. Independent complex128 dense reference is diagnostic only. Dense integer coefficients use int64 only under a conservative Hadamard-count bound, Python big integers otherwise.
5. `PreparedExactPortfolio` retains an immutable admitted source/plan snapshot and exact query cache. Key includes canonical local wire labels, gate tuples, semantic `basis_probability_after_zero` and local queried bits; value hash also binds source digest. No user-provided verifier override. Cache values are stored only after successful exact execution; mutation of source/seal/cache data is rejected. This is data-integrity validation, not a cryptographic signature against code tampering. Warm timings are for identical already-admitted circuit and repeated local queried bits; novel circuits or novel local outcomes may require real computation.

## Measured frozen-source + held-out algorithm panel

`docs/evidence/virtual-portfolio-r1.json` contains all 26 existing archived R4 circuit sources and 18 held-out algorithm/problem fixtures (GHZ routing, graph states, independent non-Clifford rotations, connected magic preparation + Clifford tail, deep connected Clifford, coherent parity check, adversarial hard mixed). Three sequential repetitions, full end-to-end compile + independent proof replay + all requested probabilities; VM CPU timings diagnostic and not hardware claims.

* **43/44 exact**, one adversarial mixed 24-qubit query explicitly bounded out. All 23 small ≤12-qubit dense exact comparisons match. All 26 numerical dense comparisons match within maximum probability error 8.05e-16. Successful cases did not consume failed-route fallback attempts. Full hard-case path branch, factor aggregate, frame support limits returned BOUNDED_STOP with no probabilities.
* Source 11,023 gates → 10,333 verified selected gates across all 44, including unchanged bounded case. Exact-success subset 9,595→8,905. Archived R4 source subset alone 2,185→1,607 (not comparison against prior R4 optimized candidate). No circuit-wide DQI score/width implications.
* **Small-workload negative result:** median speedup vs matched exact dense only 0.434 (7/23 wins), vs conventional numerical dense 0.246 (5/26 wins). Proof/planning overhead is real; do not claim universal speed improvement. A separate fresh-seed challenge supplied by the research coordinator also found GTC frame wins on certain initial 16q/6T and 20q/9T seeds (4.64×/5.27× against Aer dense), but losses on new 16q support32/64 and 20q support512, while support128 won. This challenge is not used to tune the frozen route. Future cost modeling should consider compiled active support, factor size, and query count, not T-count/width alone. External challenge is a separate benchmark, not an independently measured claim of this receipt.

| Structured case | Width | exact representation selected | Cold median end-to-end elapsed | Comparison |
|---|---:|---|---:|---|
| Independent H-T-H rotations | 64 | 64 single-wire factors, 1 execution, 63 reuses | 14.66 ms | 1.81× same-workload no-sharing baseline |
| Independent H-T-H rotations | 128 | 128 single-wire factors, 1 execution, 127 reuses | 27.10 ms | 1.66× same-workload no-sharing baseline |
| Connected magic tail | 64 | GTC factored frame: 128 active coefficient records, max factor support2, Cartesian support 2^64 | 722 ms | exact analytic probabilities, no dense wide comparator |
| Connected magic tail | 128 | GTC factored frame: 256 active records, max factor support2, Cartesian support 2^128 | 2,770 ms | exact analytic probabilities, no dense wide comparator |
| Deep connected Clifford | 64 | one GTC frame coefficient record | 154 ms | whole original circuit frame matches rewritten result |
| Deep connected Clifford | 128 | one GTC frame coefficient record | 279 ms | whole source frame equality; separate positive-support probe |
| Graph state | 128 | SCI affine-path proof | 45.7 ms | known exact each outcome 2^-128 |

Repeated *same* local prepared-query cache shows ~298×/582× warm vs full cold for connected magic tails 64/128, and ~13×/12× for connected Clifford 64/128. These are cache-hit speedups, not claims about fresh arbitrary outputs. The factor-sharing comparison includes the complete same cold planning/proof/query work on both arms. Coefficient records exclude Python overhead and tableau metadata; these are logical representation counts, not measured RSS or full density matrix sizes.

The frozen 128 deep Clifford basis queries happened to be zero. Supplement independently derives nonzero basis witnesses from APEDP signed tableau stabilizer Z constraints, not simulated query outcomes. For 128, deterministic basis index `2^127` has exactly `2^-126` probability; independent APEDP quadratic path-sum amplitude power −126 and phase0 agrees. 64 basis0 exact 2^-63, 12 basis0 exact 2^-12. See `docs/evidence/virtual-portfolio-clifford-witness.json`; frozen panel unchanged. Independent APEDP agent also challenged production cached route with 50 exact circuits/880 queries, 3032 complete small state amplitudes after permutation; all accepted exact; identical entangled block reuse checked and malformed projection/permutation, stale source and bounded-stop controls rejected. These independent receipts live in the APEDP checkout.

## Tests/replay

```bash
PYTHONPATH=.:../axiom-ir-gtc/src:../scientia-ir/src:../ap-ir-r1 python -m unittest discover -s tests -p test_virtual_portfolio.py -v
PYTHONPATH=.:../axiom-ir-gtc/src:../scientia-ir/src:../ap-ir-r1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/research/axiom_virtual_portfolio_benchmark.py docs/evidence/qdc-r4-portfolio.json.gz /tmp/portfolio.json --reps 3
PYTHONPATH=.:../axiom-ir-gtc/src:../scientia-ir/src:../ap-ir-r1 python scripts/research/axiom_virtual_clifford_support.py /tmp/witness.json
```

Six focused end-to-end integration tests pass: random exact small circuits including non-Clifford and explicit SWAP, rewrite/permutation and component projection negatives, cache tag/source binding, 128-wire analytic tensor factor, connected magic factored route, connected Clifford route and hard budget stop. No local or remote competition submission, published stage change, whole-decoder or arbitrary quantum advantage claim.

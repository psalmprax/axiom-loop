# AXIOM-VIRTUAL R4: exact query compilation and reusable backend admission

R4 is a new, optional exact **basis-probability** entry point. R3 source, tests and frozen evidence are unchanged. No physical quantum advantage, arbitrary dense 128-qubit simulation, competition result, new stabilizer code, or global decoder width reduction is claimed.

## Exact terminal monomial transformation

A final sequence of monomial unitary gates maps any computational-basis state to another with a unit-magnitude phase: `M |x> = omega(x) |pi(x)>`. For `U = M V`, `|<y|U|0>|² = |<pi^-1(y)|V|0>|²`. The compiler strips the maximal terminal subsequence of supported `X,Y,Z,S,SDG,T,TDG,CX,CZ,CCX,CCZ,SWAP` (CNOT normalized), **not H**, and moves the requested output label backwards through it. The prior exact SWAP frame permutation is applied before suffix inversion. This preserves neither the complete state nor the absolute amplitude phase; the API does not expose amplitude or Pauli queries through this transformation. APEDP's independent `verify_monomial_suffix` checks the complete original selected gate split, allowed gate set, every inverse label, and explicitly records its basis-only scope. Existing independently checked local unitary rewrite and prefix component projection are mandatory. No bypass or approximate output under exhausted budget.

The resulting prefix may be disconnected even when the complete physical circuit is highly connected. Identical factor structures are grouped by canonical local gates, and each unique projected local bitstring is queried once. Exact factor probabilities are multiplied in Z[zeta8]/2^e; repeated local outcomes use integer exponentiation by squaring. Terminal nonlinear Toffoli networks are supported because their inverse basis permutation is classical and exact, not because arbitrary nonlinear quantum circuits are cheap.

## Route cost model and prepared compilation

The model is structural and predeclared, not trained on measured validation times. It tracks affine path free rank, gate count, dense width, query count, inverse Clifford-frame X-mask support rank bound, estimated magic-mask grouping, and resident backend actual coefficient support. Every stored coefficient label lies in the span of recorded non-Clifford inverse-frame X masks, so `2^rank` is a valid monolithic support bound. Overlap groups are **heuristics**, not certified factor storage bounds: Z-dependent phases may couple separate X-mask groups. The route scores are integer work proxies; they are neither calibrated latency models nor resource proofs. They count compile and query work separately, zero compilation cost for an existing resident backend, and use actual stored support for resident frame query estimates. The independent certificate gate count is recorded, not silently omitted from measured cold time. R4 uses adjacent-window rewrite search to cap compilation overhead; it can miss longer R3 unitary simplifications. Underestimation is safe because the actual backend caps still apply; overestimation may choose a slower route.

Backend sessions retain compiled SCIENTIA path circuits, exact GTC monolithic/factored batch frame states, or bounded dense exact arrays. The resident-record count limits retained sessions; it is not a process-RSS cap and excludes transient workspace, Python overhead and backend-internal readout structures. Backend-specific caps still apply to branches, support, coefficient size, dense width and steps. The per-circuit local query cache and exact final batch cache have bounded entries; previous exact results and sealed admission certificate are source/query/budget-bound. Immutable tuples/bytes prevent accidental source mutation and returned probability arrays are copies. This is not a hardened in-process security boundary against arbitrary private-object modification.

The R4 full certificate is recoverable separately; the compact answer contains its SHA-256 ID and the per-query independent suffix receipt. R3 returns bulky full proof/execution data on every call; this compact-vs-full difference is part of the honest end-to-end envelope, not a pure backend speed comparison. Warm repeated results use the stored exact query receipt; a novel batch independently validates suffix transport and uses resident backend or local cache if available.

Related prior work includes adaptive multi-backend spatial stabilizer-frame partitioning/cost-model selection ([García, arXiv:2607.27075](https://arxiv.org/abs/2607.27075)) and classical permutation tracking in code-compiled MPS ([arXiv:2607.08396](https://arxiv.org/abs/2607.08396)). R4's contribution is a bounded implementation and independent basis-query certificate, not invention of monomial permutation tracking or adaptive simulation.

## Frozen holdout results

`virtual-portfolio-r4.json`, seed **93704637**, three repetitions with alternating order, one CPU thread. R3 and R4 use the same local GTC/SCI/APEDP dependencies; exact agreement is verified before speed comparison. Cold = prepare certificate + first batch. Novel = new labels on same prepared circuit. Warm = same previously resolved label list. R3 and R4 both return exact results for 18 cases; the hard mixed 24-wire test stops under low configured budgets with no probabilities. Ten 4–12-wire circuits compared with dense exact arithmetic, and four large product-prefix cases independently replay the terminal label transformation and exact analytic product. Other deep cases compare exact R3/R4 backends; independently coded APEDP challenge documented separately. No validation results used to fit route constants.

| Workload | R3 cold ms | R4 cold ms | Speedup |
|---|---:|---:|---:|
| connected magic affine 64 | 785.08 | 13.29 | 59.07× |
| connected magic affine 128 | 2804.25 | 22.22 | 126.19× |
| connected magic nonlinear 64 | 31.24 | 7.98 | 3.91× |
| connected magic nonlinear 128 | 152.95 | 26.11 | 5.86× |
| connected deep 16 | 27.39 | 10.16 | 2.70× |
| connected deep 20 | 26.09 | 11.25 | 2.32× |
| connected deep Clifford 64 | 78.03 | 31.91 | 2.44× |
| connected deep Clifford 128 | 120.49 | 45.79 | 2.63× |

Across the 18 successful rows: cold median **2.14×** (range 1.08–126.19×), novel median **3.20×** (1.71–437.33×), warm median **23.51×** (8.04–147.09×). All 18 held-out rows improve in each of the three measured envelopes. But exact dense arithmetic without separate proof overhead wins 8/10 small cases: R4's median speedup relative to unverified dense reference is only **0.412×** for preparing and completing both batches. This is an important remaining crossover. Earlier development seed 93704621 is retained raw in `virtual-portfolio-r4-development.json`, including a 12-wire cold regression to 0.52× R3. That development run preceded adding resident actual-state cost discount and clarifying group proxies, so it is not the final code's holdout receipt. No universal improvement claim.

A separate predeclared 1024-distinct-label cold batch fixture (seed 721150) includes preparation and all exact results, R3 chunks at its documented 64-label call cap, R4 single call. The identical label lists and independently checked result digests are recorded in `virtual-portfolio-r4-batch.json`. At 12-wire connected case, 844.47→48.22ms (**17.51×**), 64-wire product 677.37→175.71ms (**3.86×**), 128-wire product 1163.65→335.93ms (**3.46×**). These are improvements over our R3 software, not external simulator or physical QC speed claims.

## Usage

From the LOOP checkout, with matched R4 GTC, SCI and APEDP checkouts installed:

```sh
export PYTHONPATH=.:../axiom-ir-gtc/src:../scientia-ir/src:../ap-ir-r1
python -m axiom_loop.quantum.virtual_portfolio_r4 \
  docs/examples/virtual-portfolio/connected-magic-tail-64.json /tmp/result.json \
  --certificate /tmp/admission.json
python -m axiom_loop.quantum.virtual_portfolio_r4 \
  docs/examples/virtual-portfolio/hard-mixed-24.json /tmp/hard.json \
  --path-branch-budget 1 --frame-support-cap 4
# second command exits 2 and returns BOUNDED_STOP with no probabilities
python -m unittest discover -s tests -p test_virtual_portfolio_r4.py -v
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/research/axiom_virtual_portfolio_r4_benchmark.py /tmp/r4.json --reps 3
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/research/axiom_virtual_portfolio_r4_batch.py /tmp/batch.json --reps 3
```

Python prepared API: `PreparedPortfolioR4(n,circuit).query(labels)` supports up to 4096 labels per global/local request; `.certificate()` returns copy of exact admission receipt. CLI tests recorded in `virtual-portfolio-r4-cli.json` / `virtual-portfolio-r4-hard.json`. Current source is locally committed only. Remaining: faster small-circuit certificate/checker path, affine suffix batch map with independent precompiled certificate, actual calibrated routing under strict independent holdouts, adversarial resource memory stress, exact broader observable APIs without the basis-only shortcut, and practical external simulator comparison.

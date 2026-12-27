# AXIOM-Q / LOOP R5: blind reversible circuit designer

This research compiler was constructed from finite Boolean algebra and independently verified, with no external paper used in the algorithm design. It does not claim general quantum speedup, new physical QEC code, global minimum synthesis, or full decoder improvement. Scope: bounded exact phase-free X/CX/CCX/SWAP regions (1–8 active wires), embedded in larger generic circuits without moving phaseful gates. No ancillary wires or output relabeling are free.

## Derive the circuit from its semantics, not gate pattern matches

Given a reversible Boolean permutation `F : GF(2)^n -> GF(2)^n`, the compiler evaluates the entire finite truth table and applies the Möbius transform to obtain vector-valued algebraic normal form. It computes the translation radical

`K = {k : F(x+k)+F(x) = F(k)+F(0) for every x}`.

For quadratic maps this equals the common kernel of the component alternating bilinear polarizations, independently checked by the proposer. `K` is a linear subspace: two translations with constant increments have a sum with constant increment. Its output translation map `D(k)=F(k)+F(0)` is linear on `K` and injective because `F` is bijective. Therefore a basis with the first `r = n-dim(K)` directions complementing K and the remaining directions spanning K separates nonlinear dependence from radical translations. The source order is not used to invent candidate coordinates.

For coordinate columns `C`, transform input `x=C y`, and uniquely expand `F(Cy)=b+A y+Q(y_0,...,y_(r-1))`. The compiler requires `A` invertible and `A^-1 Q` supported only on target coordinates `r..n-1`; if either fails, no invariant-control candidate is admitted. Then

`F(x)=b+A [C^-1 x + A^-1 Q((C^-1 x)_controls)]`.

The nonlinear part toggles targets by functions of invariant controls, so independent monomial updates commute once fully evaluated. Basis proposals align high-frequency nonlinear output coefficient vectors with their radical preimages under D, in addition to deterministic sparse and randomized complement choices seeded solely by the truth table. Each candidate uses exact linear circuit synthesis via dual row/column elimination, forward/reversed pivots, SWAP or row-add pivots. There are no free ancillas: even SWAP materialization is counted.

Higher-degree monomial toggles use a borrowed original wire b not among the monomial controls or target. Let A toggle b by the first d−1 controls; B toggles t by b times the last control c. `A B A B` restores b and toggles t by the full product, regardless of b's original value. Recursion emits only X/CX/CCX/SWAP and refuses cases with insufficient borrowed wires. This is algebraic reasoning about reversible gate semantics, not an assertion that all higher-degree maps admit this invariant-control form.

## Admission and evidence

Strongest available local baseline is the best of original source, R4 adjacent-window rewrite and R3 lookback-64 rewrite, each with tracked virtual SWAP output permutation materialized as exact linear gates. Candidate admitted only if weighted gate proxy strictly improves (`7*CCX + 3*SWAP + CX + X`) with no increase in CCX count. This is a fixed engineering cost proxy, not a physical hardware resource or T-depth estimate. Raw gates and logical depth are reported separately. Every derived candidate is checked against the entire truth table; before using the selected circuit, APEDP's independent verifier checks all input labels and phase-free gate alphabet. Since every gate has computational-basis entries 0/1, permutation equality implies equality of the complete coherent unitary, not merely equality on |0> or probabilities. Search budget is capped at 96 coordinate proposals by default (hard upper 512), not a claim of minimum complexity.

### Independent blind fixture (pre-sealed)

Independent fixture generator sealed the source fixture before algorithm reveal; proposer frozen SHA256 `7e317b412d8fc1b1abe4744f8e49d71d5f91a3686846c52510001308369e75fe`. Independent checker uses bit-list arithmetic, no proposer evaluation helper. All 30 cases (2,976 exhaustive basis labels) matched source, strongest baseline and selected circuit. All ten hidden affine-conjugated quadratic workloads improve; generic and already efficient controls retain baseline.

| Metric | Original source | Best local baseline | R5 | Reduction vs local baseline |
|---|---:|---:|---:|---:|
| Weighted proxy | 1018 | 914 | 670 | 26.70% |
| Raw gates | — | 374 | 292 | 21.93% |
| CCX count | — | 85 | 56 | 34.12% |
| Sum of logical depths | — | 265 | 218 | 17.74% |

Fixture SHA `761137df154a9a52b2e2bc15adcf1f7eafd1e4f2b8a5a2310f7b1829328a503f`; result SHA `f3729b0504d55bb34f9ceede29f20644210a42a4ea4dcb962ed082e18cdce435`. Raw fixture, checker, and receipt are retained under `docs/evidence/reversible-r5-independent/`. Checker paths assume this directory is copied as a sibling `r5-independent` beside the `axiom-ir-loop-r1` and `ap-ir-r1` checkouts. Other verifier dependencies are included in the independent checker source folder.

### Separate deterministic source panel

Seed 80623917, generated after algorithm freeze: 23 cases; 2,272 exhaustive basis inputs; all exact; 15 improved (all 8 hidden quadratic, all 3 hidden cubic, all 3 generic linear, one of five generic mixed) and 8 retained. Four already efficient negative controls unchanged. Weighted proxy 1261→791 (37.27%), raw gates 561→367 (34.58%), Toffoli 111→64 (42.34%), summed depth 404→271 (32.92%). One cubic width-eight candidate trades raw gates 30→31 for CCX 16→5 and weighted cost 126→67; this is explicitly not a raw gate-count-only win. The generic degree-4 and degree-5 circuits generally reject the invariant-control premise, and the strongest local baseline remains. Raw `docs/evidence/axiom-reversible-designer-r5.json`.

## Entry point

```sh
export PYTHONPATH=.:../ap-ir-r1
python -m axiom_loop.quantum.reversible_designer input.json result.json
python -m unittest discover -s tests -p test_reversible_designer.py -v
python scripts/research/axiom_reversible_designer_benchmark.py /tmp/r5.json
```

Input JSON `{"n": 4, "circuit": [["CX",0,1],["CCX",1,2,3], ...]}`. Output includes original/strongest baseline/challenger gates, independent proof, cost metrics, algebraic degree, radical dimension and control rank, coordinate witness, rejected candidate reasons, and bounded search ledger. The method is a bounded semantic resynthesis; larger arbitrary reversible networks and phase-sensitive synthesis are separate problems.

## Compositional compiler for mixed circuits

`reversible_designer_pipeline` identifies contiguous X/CX/CCX/SWAP regions touching at most eight active wires. It never crosses H/T/CZ or other phaseful gates. Under a fixed finite window budget, it chooses regions by their source weighted cost, canonicalizes local labels, invokes the blind designer, and embeds the resulting gates. APEDP's separate `verify_reversible_window_splices` reconstructs the complete source/selected sequence, checks disjoint ordered source intervals and exact physical support, independently checks every local basis label, and validates untouched gates. Strict local full-unitary equality composes across arbitrary external entanglement and interference; no global exponential check is necessary for that composition argument. This is not a full globally optimal compiler.

Actual CLI examples, preserving 13 phaseful/other gates on eight wires and three on 64 wires:

| Mixed workload | Baseline→selected raw gates | CCX | Weighted proxy | Logical depth |
|---|---:|---:|---:|---:|
| 8-wire, two regions | 51→29 | 10→4 | 111→61 | 33→15 |
| 64-wire, two sparse regions | 41→19 | 10→4 | 101→51 | 17→7 |

The 8-wire test independently compares every one of the 256 exact final amplitude coefficients after H/T/CZ interference, not only basis probabilities. The 64-wire test additionally checks one-window budget behavior and rejects modified untouched gate or malformed splice. All seven focused test methods passed. Full local and mixed CLI results are retained in `docs/evidence/axiom-reversible-designer-r5-cli.json`, `axiom-reversible-pipeline-r5-eight.json` and `axiom-reversible-pipeline-r5-64.json`.

```sh
export PYTHONPATH=.:../ap-ir-r1:../axiom-ir-gtc/src:../scientia-ir/src
python -m axiom_loop.quantum.reversible_designer_pipeline docs/examples/reversible-designer/mixed-64.json /tmp/mixed.json
python -m unittest discover -s tests -p 'test_reversible_designer*.py' -v
```

Limitations: local width≤8, bounded coordinate/window budgets, exact exhaustive truth table cost exponential in local width, not all reversible maps admit invariant-control form, borrowed-wire synthesis can increase raw gate count, global depth is not optimized independently of weighted cost, no measured physical hardware speedup or new QEC construction. Mixed Clifford+T phaseful gates are only preserved, not modified, by this component; separate phase/permutation synthesis can be composed after independent certificate admission.

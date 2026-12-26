# One cross-project research workflow: LOOP, GTC and Q

AXIOM-Q is a specialist module in AXIOM-LOOP (`axiom_loop/quantum`), not a separate GitHub repository. The opt-in coordinator invokes existing AXIOM-GTC proof execution and existing AXIOM-Q circuit judges. There is one bounded experiment ledger, not three competing self-improvement loops. This is a fixed, finite review over registered recipes, **not an autonomous or unrestricted recursive self-modifying agent**. No weights, verifier, permissions, production configuration, governance, competition entry or original benchmarks are changed.

## Architecture and evidence

| Component | Responsibility |
|---|---|
| AXIOM-LOOP | Finite two-round recipe evaluation, sealed fresh holdouts, append-only hash-chained ledger, separate per-domain decision gates |
| AXIOM-GTC | Actual frozen constructive proof engines and native CPU simulation of the hybrid features; actual affine circuit compilers |
| AXIOM-Q | Actual existing independent exhaustive legal monomial basis/phase and scratch-restoration checker; local resource accounting |
| APEDP | Existing independent affine certificate checkers on source compiler output |

GTC source [8002303](https://github.com/psalmprax/axiom-gtc/commit/8002303893c8d3fafc5f124a7fcdad2ff363562a), LOOP/Q [b2d0b5f](https://github.com/psalmprax/axiom-loop/commit/b2d0b5f7e6c136f53ee7dd4b3250297a5e4b5cc7), APEDP [359b6df](https://github.com/psalmprax/science/commit/359b6dfef0b02d2e93dd5a4de5863679dff2274b). GTC and LOOP downloaded archive trees match the exact Git tree hashes; APEDP checker blob hashes matched the corresponding pinned Git tree. The committed manifest checks 617 relevant GTC source/data/native files, five APEDP files and six LOOP/Q gate files before imports and at each round. The ledger commits to that manifest and the pilot implementation file digests. Source pins are prerequisite; do not silently substitute later checkouts.

Each round uses the previously disclosed development panel to select only registered recipes. A fresh panel is sealed and used once, never again as a holdout; it may become development in the next round. The mathematical gate rejects any loss of a previously verified proof, and requires added coverage or at least 10% lower measured median latency at the fixed 128-unit cap. The circuit gate rejects any increase in operation count, Toffoli-like count or local width on any paired window. No cross-domain averaging or tradeoff: a circuit gain cannot pay for a proof regression. This is a descriptive deterministic research gate on synthetic tasks and noisy host timing, **not** an anytime-valid statistical certificate, automatic release approval, or proof of general intelligence improvement. No newly created ledger record has kind `promote`.

## Actual pilot

Two independent 180-case mathematical holdouts (144 valid + 36 independently checked negative cases each) and two 80-window local circuit holdouts. The candidate circuit recipe pre-cancels verified commuting involutions before compiling, retains the original routes, and only selects a candidate whose resource vector is noninferior to the previous verified portfolio. Compiler verification and Q's independent final semantic replay remain mandatory. Half the generated windows have deliberate adjacent self-inverse repetitions (stress control); results may not represent a full quantum circuit or general circuit distribution.

| Round | Mathematical result | Circuit result |
|---|---|---|
| 1 | Faster forward-only route lost 2/144; rejected despite 2.55× lower time | Eight improvements, zero regressions; instructions 685→676, Toffoli-like 144→142, local-width sum 352→350 |
| 2 | Hybrid fallback tied 144/144 with classical fallback, same node count, preliminary 1.22× speed (provisional research selection) | No additional recipe selected; pre-cancel union retained |

The Q union takes about 1.052 s vs .396 s for the prior portfolio on round 1, so smaller emitted circuits come at extra compile/search cost. Local-width sums are across independent windows, not a reduced external interface or complete decoder width. No official competition claim.

## Independent confirmation and final disposition

Replay checked both held-out arms on both rounds: 574 proof declarations, 144 negative-model checks (including repeated arms), 320 circuit candidate replays / 4,660 legal basis assignments. Recomputed ledger seals, receipt hashes, decision gates and exact resource counts. A third fresh 180-case proof panel with five interleaved AB/BA timing repetitions found both fallbacks 144/144 with the same nodes; hybrid .09619s vs classical .08929s. The preliminary speed claim **did not survive confirmation**. Retain the previous forward-then-classical research recipe, not the provisional hybrid selection. Actual Lean 4.19 checked all 862 axiom-free declarations including that third confirmation (wrong and sorry controls rejected). 

On the second circuit holdout, an independent replay against the original full portfolio found seven more improved cases, zero regressions: instructions 730→720, Toffoli-like 184→183, local-width sum 336→335. Across both 80-window panels: 15 improvements, no per-window resource regression, 1,415→1,396 instructions (1.34%), 328→325 Toffoli-like gates (0.91%). The pre-cancel union is an opt-in research candidate, **not** a new default or official full-circuit improvement. More compiler work remains necessary; no automatic adoption.

Eight local unit tests passed: finite round bound, domain gate separation, holdout reuse, pin changes, ledger tampering, proof forgetting and per-window resource regression. Existing repository-wide CI remains unverified. Complete report, sealed ledger, fresh panels, verification export, confirmation report and explicit final disposition are under `runs/cross-verified-pilot/`.

## Reproduction

Use clean pinned checkouts and the existing compatible CPU Torch/native GTC environment (CPU Torch 2.10.0, single OpenBLAS/OMP threads). The APEDP adapter requires the five pinned files in `apedp_dyn`; no APEDP application/server is launched.

```sh
PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python scripts/cross_verified_study.py --gtc /path/axiom-gtc --science /path/science --out /tmp/axiom-review
PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python scripts/audit_cross_verified_study.py --gtc /path/axiom-gtc --science /path/science --run /tmp/axiom-review --out /tmp/axiom-audit
PYTHONPATH=. python scripts/cross_verified_disposition.py --gtc /path/axiom-gtc --science /path/science --run /tmp/axiom-review/report.json --audit /tmp/axiom-audit/audit.json --out /tmp/axiom-audit/disposition.json
python /path/axiom-gtc/benchmarks/stem_lean_verify.py --lean lean --files /tmp/axiom-audit/cross-verified-proofs.lean --out /tmp/axiom-audit/lean-check.json
PYTHONPATH=. python tests/test_cross_verified_workflow.py
PYTHONPATH=. python tests/test_cross_verified_adapters.py
```

All file artifacts are compressed where appropriate. Wall-clock values can vary; exact proof and circuit replay are the invariant evidence. Every candidate remains in the research archive, including rejected candidates. A future study may add approved domain recipes without changing the verifier gates, but no process continues indefinitely or changes its own permissions.

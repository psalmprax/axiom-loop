# AC07 — local reversible-circuit resource portfolio

This opt-in experiment does not change frozen benchmarks, defaults, or admission.
It runs three actual compiler/checker pairs and only selects an admitted local
candidate if its static instruction count and Toffoli-like count (CCX, CCZ,
CSWAP) including encode/core/decode are no greater than the original window,
with at least one local-width or instruction-cost improvement. Among eligible
routes it prioritizes compact local width, then Toffoli-like and instruction
counts. An unavailable or failed checker is not a pass. Trusted checker
callbacks remain responsible for mathematical proof; this module is a cost
selector, not an independent proof checker. Classical guard and measurement
semantics are not inferred from static counts.

Pinned source: AXIOM-GTC stage f2c7e013d15ae3b6b27ab8fe4891683491d434e8;
APEDP stage 4cddff4cbc1642c867c6a6fafb76fae3a5d133bf.
Study uses seed 20261225 and 600 synthetic windows (2–7 coordinates).
Independent scalar replay compares source against full encode/compact/decode
paths across every legal basis assignment and phase; no HMR or conditional
gates in this panel. Exact source modules ran unmodified using Python
assertions enabled. Local tests: six pass. Real source replay:
```json
{"competition_promotion": false, "mode": "synthetic_local_windows", "portfolio": {"selected_adaptive": 75, "selected_fixed": 25, "selected_local_width_reduced": 58, "selected_operations": 6581, "selected_source": 500, "selected_toffoli_like": 1452, "source_operations": 6880, "source_toffoli_like": 1467}, "routes": {"adaptive": {"independent_basis_checks": 5968, "local_width_reduced": 158, "noninferior_static_cost": 113, "rejected": 286, "verified": 314}, "dynamic": {"independent_basis_checks": 8200, "local_width_reduced": 143, "noninferior_static_cost": 171, "verified": 600}, "fixed": {"independent_basis_checks": 5968, "local_width_reduced": 158, "noninferior_static_cost": 83, "rejected": 286, "verified": 314}}, "seed": 20261225, "trials": 600}
```
Of 600 windows, 100 selected a compiler route, 500 retained original.
Total static instruction count fell 6,880 to 6,581 (4.35%); Toffoli-like count
1,467 to 1,452 (1.02%). 58 selected windows had reduced local width.
The adaptive route selected 75, fixed 25; dynamic was evaluated but never
selected by this conservative objective. All admitted candidates received
independent basis/phase checks (20,136 total). Fixed/adaptive checker
rejections are retained; this experiment does not relax upstream gates.

This is a deterministic synthetic local-window result, not a model of runtime,
hardware energy, full decoder qubit use, or official competition score.
All results retain the original interface width. No complete DQI circuit or
official verifier was available in this repository; the R26 summary reports
900 complete decoder qubits and 1,398,002 remaining projected peak steps even
after a projected union of prior local plans. This study does not reduce those
numbers or demonstrate the 889-qubit target.

Reproduce with Python assertions enabled in matching sibling checkouts:
```sh
PYTHONPATH=.:../axiom-gtc/src:../science python -m scripts.artcog_ac07_portfolio
python -m unittest discover -s tests -p test_artcog_ac07_portfolio.py
```

The acceptance boundary is intentionally stricter than a hypothetical
Toffoli budget; larger instruction counts can be useful in other Pareto
tradeoffs, but this selector refuses them. No official promotion.

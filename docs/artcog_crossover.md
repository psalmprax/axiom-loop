# ArtCog crossover research sidecar

Handoff 002 / AC05. Based on stage ce676ce0618e3153305681de2186276b13a4ed1a. The originally pinned call_cost.py and test_budget.py were verified byte-identical to current stage. Existing ledger, frozen benchmarks, defaults and acceptance logic are untouched. The existing verified prompt/answer memory is not replaced.

This isolated standard-library module validates complete scorer metadata and matched timing samples, reprices model events alone before their whole-event budget cutoff, computes paired family-stratified bootstrap intervals, and supports a version-pinned hash-chained proposal/counterexample snapshot. Snapshots can be serialized via dump_memory and reloaded through load_memory with an independently retained expected head. Hashes check integrity, not mathematical truth. Retrieved items are proposals and must be re-judged.

Six unit tests passed using the exact candidate source loaded in-memory (read-only sandbox). Three AC06 readout tests separately passed. CLI self-test JSON returned fixture/checks_passed=true. At 1x and 1.5x hypothetical factors the fixture judge is outside the budget, at 2x and 4x it fits. This is intentionally a synthetic accounting control, not a measured search result. --study exits 2, blocked, because matching live scorer measurements and new timed search runs against both blind/lightweight controls are unavailable. A missing dependency or unsupported path does not pass. Baseline full tests could not run: no local project checkout/pytest in this read-only executor. No inference acceleration, source model learning improvement, or competition result is claimed.

Run: python -m unittest discover -s tests -p test_artcog_crossover.py -v
Self-test: python -m scripts.artcog_crossover --self-test
Study gate: python -m scripts.artcog_crossover --study

Next: collect matched neox-scorer-v1 timings per path from actual GTC scorer; freeze 256 fresh cases per family and compare search policies at 15/30/60 ms with all overhead included. Preselect one configuration and require lower paired 95% bound above zero against both controls on confirmation before claiming crossover. Replay alone cannot change search behavior, create unrecorded solves, or certify an improvement.

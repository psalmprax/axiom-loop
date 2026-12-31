# R5 cross-track: native two-patch Bell gate + exact categorical posterior

Same d3 native-Bell circuit and explicit physical p=.001 per categorical location as sealed gate track. 96 detectors, one joint Bell parity observable; strict graphlike decomposition accepted both bases. Direct native X reset/readout and transversal corresponding-patch coupling assumptions remain. No d5 posterior test (detector ABI maximum126; d5 full hypergraph unresolved), arbitrary logical gate proof, or hardware claim.

Fresh independent 100,000 modeled shots per basis, all physical fault orders sampled. Compare identical syndrome rows and outcomes with sealed decoder API (exact order2/3 categorical truncated posteriors, fallback correlated matching) and sealed exact-single-signature hybrid.

|Basis|Correlated matching|Exact single lookup + matching|Order2|Order3|
|---|---:|---:|---:|---:|
|X|399|376|314|288|
|Z|465|412|353|303|
|Total|864|788|667|591|

Order3 reduces observed failures by 31.6% vs ordinary correlated matcher, 25.0% vs lookup hybrid, 11.4% vs order2. Paired order3 vs order2 improvements/regressions X42/16 (one-sided exact p=.000431), Z69/19 (p=3.92e-8). Not universal superiority or proof of arbitrary-order correction. The order3 API consumes approximately 6.69s X, 5.64s Z on the current CPU; no speed gain asserted.

The sealed API builds native catalogue of 887 locations, 5737 alternatives, 64 independently injected retained signatures per basis. Matched independent baseline prediction array agrees exactly with API correlation predictions. Complete prior gate single-fault census remains separately sealed; not a new order3 exhaustive single-fault test here.

compare.py is the reproduction entrypoint. Set PYTHONPATH to qos-nexus-qec-r5/gate:qos-nexus-qec-r5/decoder:qos-nexus-qec-r5/extraction:qos-nexus-qec-r4/circuit:qos-nexus-qec-r2/circuit:qos-nexus-qec-r3/surface/deps and run from workspace root:

    python qos-nexus-qec-r5/gate-posterior/compare.py --out qos-nexus-qec-r5/gate-posterior/receipt.json --shots 100000

Input/output hashes, seed, exact native C++ census, sealed source and receipt hashes are in receipt.json.

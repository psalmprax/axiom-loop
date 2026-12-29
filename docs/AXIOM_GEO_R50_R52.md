# AXIOM-GEO R3 — transfer to R50 and R52

**Decision:** R50 gains a Pareto-safe instruction optimization; R52 gains a shared-coordinate block-application implementation. The frozen R39+ remains the competition-score benchmark.

## Complete public R50 decoder (889 qubits)

The R50 reference is the public milestone generator kit credited to Syed Asad Ali, Ertugrul Ozer, areebbb and its other authors, not an original AXIOM decoder. The pinned Apache-2.0 kit and untouched original simulator callbacks are the same as in R50. The rebuilt final binary matched raw SHA-256 `3c03fa53dd86be8e2ea3caa5d37597d371bc49426605a57a6ae8d31adc3c2ef3` byte for byte in 338.3 seconds. The complete intermediate also matched its frozen hash.

| Metric | R39+ score benchmark | Original R50 | GEO-R50 Pareto |
|---|---:|---:|---:|
| Qubits | 900 | 889 | 889 |
| Native instructions | 163,877,475 | 58,413,215 | **57,009,916** |
| Static Toffoli-like gates | 317,207 | 333,684 | 333,684 |
| Mean active T | 315,394.687256 | 333,237.557861 | 333,237.557861 |
| Scoped reaction depth | 19,604 | 39,067 | 39,067 |
| 4,096 official-callback value / phase errors | 0 / 0 | 0 / 0 | 0 / 0 |
| Matched score (lower better) | **762,519,716,997.319** | 786,084,351,084.839 | 786,084,351,084.839 |
| 192-case stress restoration / exclusive phase errors | 90 / 1 | 80 / 0 | 80 / 0 |

GEO recognized 1,397 of 1,443 qualifying commuting quadratic windows across the entire original R50 instruction stream. It detected 23 intrinsic shapes; bounded polar optimization found no lower-rank window. Initial exact replacements saved 1,404,696 instructions over 1,194 windows but increased scoped depth by two. An independent native depth-overlay screen removed two problematic replacements. The accepted 1,192 windows save **1,403,299 instructions (2.4024%)**. Every selected replacement was independently checked by full physical Boolean-polynomial equivalence, literal operand equality and complete binary readback; all classical and measurement columns remain unchanged. The separate scoped-depth reader confirms depth equality. The original simulator score callbacks were re-executed, not inferred from static counts. All 192 stress rows reproduce the original exactly, including its 80 pre-existing restoration defects at low weights; no broad correctness claim follows.

The complete candidate has raw SHA-256 `0e93b70c8aa00faeec4460fb930154fad312dd33c6a7699bb1d5fd392b7c3f73`. Its matched score is still **3.0904% worse** than R39+. The complete original public intermediate independently gained 1,404,841 instructions, with the same score and 0/0 callback errors, but +2 depth; the final public version was preferred and filtered. No fabricated score improvement or leaderboard claim; reaction depth is independently scoped, not the full unmodified official verifier CLI.

## R52 block transfer

R52 does not have a new complete decoder. Its block-transfer formula is the target of this experiment. For a public nonzero normalizer P in the base field, all six products are represented by a recovered extension-field multiplication chart.
R52's real GF(2^12) and GF(2^24) multiplication tensors are recovered at the original 42 and 99 nonlinear products. Reusing the **same left coordinate frame** across the three right-hand coefficient lanes gives the following cost for the bilinear portion of the block. The third output also receives the linear e/sqrt(P) contribution, included in the complete local oracle below.

| Local oracle | Four paired nodes, target 7 | Five paired nodes, target 13 |
|---|---:|---:|
| Naive separate restored-parity schedule | 37,314 | 36,978 |
| Independently GEO-optimized multipliers | 12,924 | 13,524 |
| Generic jointly scheduled products | 16,822 | 16,494 |
| Shared-left tiled GEO schedule | **10,384** | **10,884** |
| Reduction against separately optimized GEO | **19.65%** | **19.52%** |
| Entire local block (including e channel) | 10,522 | 11,016 |
| Static / active CCX in local application | 594 | 594 |

Both selected bilinear schedules were checked against every basis coefficient with independent symbolic gate evaluation, plus 8,192 original-Kickmix shots each on arbitrary dirty outputs. Full local block applications passed 512 actual random head-state cases each, against the independently implemented old half-step recurrence, including coefficient and input restoration and sign. 1,280 scalar reference checks passed, and 1,280 deliberate derivative mutations were rejected. A separate fresh storage audit reproduces the four-pair affine-rank lower bound 588 versus 241 available source-plus-nominal-scratch bits. The full local block oracle uses 288 logical wires, of which 144 are explicit coefficient inputs, 72 state inputs and 72 output accumulators. It does NOT supply reversible coefficient preparation/cleanup, in-place integration, or a new compact representation; 594 CCX is not a reduction from the six-product R52 model. These components must not be confused with a complete 889-qubit implementation.

## Reproduction

The same public source and official simulator are required as R50. Build the audited scanners and overlay evaluator:

```sh
export PYTHONPATH=.:scripts/research
g++ -O3 -std=c++17 scripts/native/axiom_geo_tensor_windows.cpp -o /tmp/chart
g++ -O3 -std=c++17 scripts/native/axiom_geo_window_replay.cpp -o /tmp/replay
g++ -O3 -std=c++17 scripts/native/axiom_geo_depth_overlay.cpp -o /tmp/overlay
/tmp/chart "$R50" /tmp/charts.tsv 0 12000
/tmp/replay "$R50" /tmp/charts.tsv /tmp/literal.tsv
python scripts/research/axiom_geo_chart_schedule.py /tmp/charts.tsv /tmp/literal.tsv /tmp/schedule.json
python scripts/research/axiom_geo_depth_select.py "$R50" /tmp/schedule.json /tmp/overlay /tmp/pareto.json /tmp/depth.json --bound 39067
python scripts/research/axiom_geo_chart_splice.py "$R50" /tmp/geo-r50.kmb /tmp/pareto.json /tmp/literal.tsv /tmp/splice.json
```

The score-panel invocation uses the original official Kickmix and verifier paths, seed 39004537, salt r39plus-matched-panel, 4,096 shots in 2,048-shot batches. Run the existing `axiom_r39plus_weight_oracle.py` against the binary for the 192-case stress contrast. The R52 executable transfer can be repeated twice:
```sh
python scripts/research/axiom_geo_r52_transfer.py /tmp/r52.json
python scripts/research/axiom_geo_r52_transfer.py /tmp/r52-fresh.json --seed 535253 --offset 3 --pairs 5 --node 13
python scripts/research/axiom_r52_block_storage.py /tmp/storage.json --seed 535254 --samples 768
```

The reset opcode is accepted only as a **hard boundary** by the dedicated GEO scanners; the older general commuting-pair search remains fail-closed. Three new controls cover reset boundary, shared-coordinate tiling/mutation and direct depth overlay vs literal circuit. Eight R2 and six R52 regression tests passed (17 total). Exact delta/literal-window files and compressed candidate binary are saved separately with SHA-256; the repo stores deterministic regeneration scripts and compact receipts instead of a large duplicate binary.

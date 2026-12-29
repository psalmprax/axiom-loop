# AXIOM-GEO R5 — literal R4 re-entry and exact coordinate restoration

**Decision:** adopt the five verified R5 local R52 arithmetic blocks in place of their R4 instruction-count references. Preserve R4 originals and the R39+ complete-decoder score benchmark.

## What was actually re-fed

All five inputs are the literal committed R4 KMBs (SHA-256 verified against the R4 summary), not reconstructed schoolbook operations or a newly selected baseline. The re-entry parser separates the extra linear derivative channel by transporting its actual contributions through the literal gates, projects one tile, and verifies that expanding that tile reconstructs the full quadratic circuit exactly. It recovers the 99 rank-one product factors, their order, and the actual pivot trajectory from the native instructions. Each recovered tile matches its complete binary tensor.

R5 then explores four exact transformations:

1. Cancel commuting identical affine operations; nonlinear stamps remain semantically unchanged.
2. Replace affine runs by independently checked binary linear maps using bidirectional row/column elimination and adaptive pivot-column/row selection with deferred permutation payment.
3. Search the actual retained rank-factor order and pivot trajectory using bounded local moves, coordinate repair, and exact terminal restoration. The wider search results are themselves re-fed as literal seed binaries for a third round.
4. Choose linear derivative-column injection at its sparsest exact live output frame, and test commuting nonlinear stamp order under the scoped depth metric.

A sampled or heuristic cost guides only the search. Admission independently checks the **entire literal Boolean polynomial on all 288 physical inputs**, including arbitrary dirty outputs and exact restoration; checks static CCX and depth; and re-reads the emitted binary. Deliberate mutated circuits are rejected. The scoped reaction-depth measurements use the independent streaming C++ implementation; depth 1 here reflects no measurement feedback, not unitary gate-layer latency.

## Measured result against R4

| Block | Actual R4 instructions | Actual R5 instructions | Reduction |
|---|---:|---:|---:|
| 4 paired nodes, target 7 | 7,571 | **6,922** | 8.57% |
| 5 paired nodes, target 13 | 7,565 | **6,702** | 11.41% |
| 3 paired nodes, target 11 | 7,395 | **6,859** | 7.25% |
| 6 paired nodes, target 15 | 7,629 | **6,833** | 10.43% |
| 7 paired nodes, target 16 | 7,830 | **7,033** | 10.18% |
| **Total** | **37,990** | **34,349** | **9.5841%** |

3,641 further instructions removed. With a SWAP counted as three CX rather than one native instruction, the aggregate Clifford count also improves: 36,112 → 33,051, **8.4764%**. Each block improves under this alternative cost as well. CCX count remains exactly 594 per block, local width remains 288, and scoped reaction depth remains 1 in every case. The combined R3 → R5 instruction reduction is 52,180 → 34,349 (34.17%). No measured physical runtime or general quantum advantage is claimed.

The bounded trajectory search evaluated 900 + 2,200 + 1,600 = 4,700 proposals per block (23,500 across all five); a selected subset received full expanded-circuit screening. R5 full-block simulator verification includes 5,120 primary native shots per arm and 5,120 fresh independent binary-readback shots per arm: 10,240 selected R5 and 10,240 matched R4 shots, with zero value, phase, or restoration errors. The 27 regression tests passed (5 new R5, 5 R4, 8 R2, 3 R3 and 6 R52).

## Non-Clifford research remains open

The actual R4 product span (not a different representative) was tested with an exact right-kernel solve for 4,096 chosen left parities per block (20,480 total). Across all five, 513 nonempty right kernels were fully enumerated; all had dimension one. Two actual spans yielded 108 rank-one directions rather than 99, but 1,024 quotient hyperplane tests per case failed to lower the rank. A distinct one-new-external-quotient escape examined 67 certified alternative field charts per case, 335 total, and 432 hyperplane tests in four collision groups; again no rank below 99 was admitted. These are bounded mathematical searches, not global bilinear-rank lower bounds.

The 594 CCX per local block is unchanged. R52 still takes 144 explicit evaluated coefficient bits, 72 state-input bits, and 72 output accumulator bits. The prior 588-versus-241 affine coefficient storage obstruction remains. Neither a full 889-qubit decoder nor a new contest score was produced by R5.

## Reproduction and evidence

The exact R4 input KMBs are already retained in `docs/evidence/axiom-geo-r4-r52/binaries`. The literal intermediate wider-pass seed and final R5 KMB are in `docs/evidence/axiom-geo-r5-r52/binaries`. All selected hashes and literal independent binary-review receipts are included. From repo root with original Kickmix:

```sh
export PYTHONPATH=.:scripts/research:"$OFFICIAL/kickmix"
E=docs/evidence/axiom-geo-r4-r52
F=docs/evidence/axiom-geo-r5-r52
python scripts/research/axiom_geo_r5_refeed.py "$E/binaries/primary-refeed.kmb" /tmp/r5.kmb "$E/summary.json" /tmp/r5.json --label primary --seed 538900 --trials 1600 --seed-source "$F/binaries/primary-seed.kmb" --dynamic-terminal
python scripts/research/axiom_geo_r5_rank_kernel.py "$E/binaries/primary-refeed.kmb" /tmp/rank.json
python scripts/research/axiom_geo_r5_rank_escape.py "$E/binaries/primary-refeed.kmb" /tmp/escape.json
python tests/test_axiom_geo_r5_refeed.py
g++ -O3 -std=c++17 scripts/native/axiom_ir_r4_reaction_depth.cpp -o /tmp/depth
python scripts/research/axiom_geo_r5_binary_review.py "$E/binaries/primary-refeed.kmb" /tmp/r5.kmb "$E/summary.json" /tmp/r5.json /tmp/depth /tmp/review.json --label primary --seed 539100
```

Labels second/fresh1/fresh2/fresh3 use seeds 538901–538904 respectively, and their matching literal seed files. The rank-kernel seeds are 538799–538803; escape seeds 539000–539004; final independent binary review seeds 539100–539104. All ten committed seed/final binaries are local block oracles, not DQI submissions.

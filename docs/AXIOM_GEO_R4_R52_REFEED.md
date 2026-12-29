# AXIOM-GEO R4: recursive geometry re-feed of the improved R52 block

**Decision:** retain the five verified R4 native local blocks as R52's stronger instruction-count references. Keep R39+ as the complete-decoder score benchmark. This is not a reduction in full-decoder width or non-Clifford count.

## Exact transfer

Instead of starting from an unoptimized multiplier, the engine regenerates the actual R3 shared-left circuit. The two archived R3 complete-block operation counts, 10,522 and 11,016, are reproduced exactly. It reconstructs the literal input-restoring, dirty-target operator as an exact GF(2) quadratic polynomial, then infers six identical tiles from each coefficient column's left-coordinate support and output support. This reveals a 2-by-3 rectangular field-product geometry; no lane assignment or field label is given to the recognizer. The recovered tile is independently certified as a field isotope with 99 rank-one products. A deliberately broken tile coefficient is refused.

R3 reused the left frame across three outputs, twice independently. R4 reuses both sides of the rectangle: each left-frame affine operation is replicated twice, each coefficient-frame change six times, each output-frame change three times, each nonlinear product six times. The exact target accumulation and source restoration are preserved. For the linear derivative channel, each input bit is injected at the exact output frame minimizing its output-support weight; the remaining affine frames transport it to its original image. Every chosen full circuit is independently certified against the literal R3 polynomial for **all 288 physical input bits**, including arbitrary dirty output state. Mutated gates are refused.

The bounded portfolio then searches field automorphism/scalar isotopies, actual 2/6/3 frame multiplicities, stochastic near-best parity-frame orders, all three tied minimum-rank interpolation plans, and distinct rational point sets. A second orbit search begins from the actual retained rank decomposition. Admission is based on actual expanded full-local-block instruction count, with independent equivalence, not an assumed rank or a proxy. The original portfolio is also retained because a wider candidate heuristic can otherwise lose a previous good schedule.

## Measured results

| Block (paired nodes, target) | R3 complete local instructions | R4 complete local instructions | Reduction |
|---|---:|---:|---:|
| 4, target 7 (frozen) | 10,522 | **7,571** | 28.046% |
| 5, target 13 (frozen) | 11,016 | **7,565** | 31.327% |
| 3, target 11 (fresh) | 10,152 | **7,395** | 27.157% |
| 6, target 15 (fresh) | 10,502 | **7,629** | 27.357% |
| 7, target 16 (fresh) | 9,988 | **7,830** | 21.606% |
| **Total** | **52,180** | **37,990** | **27.194%** |

The primary quadratic part alone is 10,384 → 7,453 (28.226%); the two-axis sharing before the orbit/frame walk was 8,029. The second frozen quadratic part is 10,884 → 7,448 (31.569%). The complete local block includes the e channel in all headline figures. Five of five cases improve. This is an instruction-count reduction, not a measured runtime improvement on a physical quantum computer. Fixed source and target register size is 288; static and actual active CCX remain **594 per block**.

Two bounded candidate portfolios (237 and 275 candidates per case, 2,560 scored candidates across the five cases) were evaluated; the lower complete-block cost is selected in each case.

* 40,960 selected bilinear simulator shots, including full basis grids and additional random dirty targets.
* 7,680 selected full-block original-Kickmix shots, including 5,120 fresh actual binary-readback shots. The matched R3 blocks also received 7,680 full-block shots; all value, sign, and restoration errors were zero.
* Independent file-level decoding of all ten KMBs reproduces the exact full polynomial and gate counts. The pinned original simulator binary is SHA-256 `c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e`.
* 22 regression/control tests passed (5 new geometry tests, 8 R2, 3 R3, 6 R52).

## CCX reduction challenge

A distinct exact rank-one quotient search re-fed the GF(2^6) and GF(2^24) multiplication tensors. For GF(2^6), every one of 3,969 nonzero binary outer products was considered across 14 chosen support spaces, with 7,154 quotient hyperplane tests. Best rank remains 15. For GF(2^24), 3,816 distinct rank-one directions from 52 certified interpolation/orbit supports were tested, with 26,624 quotient hyperplane tests. Best rank remains 99. These are bounded support-space searches and not global rank lower bounds. No CCX reduction is claimed.

The four-pair R52 coefficient-storage rank obstruction of 588 versus 241 available source-plus-nominal-scratch bits is unchanged. The block still explicitly receives 144 evaluated coefficient bits, 72 state-input bits, and 72 output accumulator bits. Reversible coefficient preparation, cleanup and in-place whole-decoder integration remain unsolved. The narrower public 889Q decoder and the frozen R39+ competition score are unchanged.

## Reproduction

Use the pinned original Kickmix Python extension and Python 3.13 + NumPy. From the repository root:

```sh
export PYTHONPATH=.:scripts/research:"$OFFICIAL/kickmix"
python scripts/research/axiom_geo_r52_refeed.py /tmp/primary.json --plan-trials 0 --kmb /tmp
python scripts/research/axiom_geo_r52_refeed.py /tmp/second.json --offset 3 --pairs 5 --node 13 --seed 537701 --kmb /tmp
python scripts/research/axiom_geo_r52_refeed.py /tmp/fresh1.json --offset 1 --pairs 3 --node 11 --seed 537702 --kmb /tmp
python scripts/research/axiom_geo_r52_refeed.py /tmp/fresh2.json --offset 4 --pairs 6 --node 15 --seed 537703 --kmb /tmp
python scripts/research/axiom_geo_r52_refeed.py /tmp/fresh3.json --offset 2 --pairs 7 --node 16 --seed 537704 --kmb /tmp
python scripts/research/axiom_geo_r52_rank_refeed.py /tmp/rank.json
python tests/test_axiom_geo_r52_refeed.py
```

All ten actual local block binaries, full bounded-search receipts, destination hash evidence and native test receipts are under `docs/evidence/axiom-geo-r4-r52`. The binary review takes the old KMB, new KMB, corresponding search receipt, and output JSON. No complete DQI decoder or competition submission is produced by these block tests.

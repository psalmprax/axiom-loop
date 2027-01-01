# Independent 889Q / 887Q score admission audit

The original official-core scoring mathematics uses a one-sided 1-2^-128
Clopper-Pearson upper error bound, followed by

```text
R(e) = ln(2) / -ln(1/2 + 2 sqrt(e))
score = R(e) * Q^2 * mean_active_Toffoli_like
```

A strict score win requires the integer total active count A over N shots to
be strictly smaller than the corresponding real-valued threshold. The
calculator independently brackets the binomial tail on exact dyadic points
using directed interval arithmetic. The threshold is certified between
adjacent integers; if failure counts and shot counts match, repetition
cancels exactly as a rational calculation. Tests assert strict inequality at
the permitted integer and refusal at the next integer. Numerical values are
also compared to the two mathematical functions from the pinned original
verifier in memory; no private verifier code or binary is copied here.

## Actual matched archived panel

| Candidate | Q | Official union failures / 102,400 | Total active T-like | Core score |
|---|---:|---:|---:|---:|
| GEO incumbent | 900 | 1 | 32,296,623,488 | 305,730,597,483.93854 |
| Cost52 | 889 | 0 | 34,220,755,564 | 314,629,824,649.96295 |
| Cost58 | 889 | 0 | 34,220,555,621 | 314,627,986,349.49316 |

GEO and Cost58 totals independently sum the actual batch receipts, with
value and exclusive phase failures counted once. Cost52 uses the exact
integer active total in the literal occurrence inventory, matched zero
failure count and shot count in the campaign report; its full per-batch
trace was not available. Both score reconstructions agree with archived
reported values. These are native-core receipts, not an official hosted
leaderboard submission.

## Cost58 improvement required

Conditional on all other accounting remaining unchanged, actual matched
102,400-shot incumbent with its one failure, and candidate failure budgets:

| Candidate fails | 889Q uniform active T saved/shot | 887Q uniform active T saved/shot |
|---:|---:|---:|
| 0 | 9,451 | 7,985 |
| 1 | 10,936 | 9,476 |
| 2 | 12,188 | 10,735 |
| 3 | 13,309 | 11,861 |
| 5 | 15,299 | 13,859 |
| 10 | 19,425 | 18,004 |

At zero failures the exact total active gate ceilings are 33,252,829,913
and 33,402,955,366 respectively; exact total savings required 967,725,708
and 817,600,255. Cost52 original budgets are reproduced exactly:
967,925,651 and 817,800,198. Uniform integer per-shot figures round the
required aggregate savings upward, not a claim static gate counts are active.

Projected different-shot-count budgets distinguish an incumbent sampled at
the same hypothetical shot count (rounding its observed one failure per
102,400 shots to nearest integer) from a frozen observed score reference.
Neither constitutes a measured matched rerun or promotion. Increasing
candidate shot count against an old fixed score is not a fair new
competition benchmark by itself.

## Literal occurrence and component accounting

The raw Cost52 file was only memory-mapped read-only. Independent inspection
replayed all 2,718 nonoverlapping unconditional 399-instruction blocks
containing exactly 42 CCX with injective 36-wire operand maps. Every literal
opcode match is accounted for. The verified six Cost58 splice windows are
disjoint from all these blocks; inheritance into Cost58 is conditional on
its archived byte-exact splice receipt, not a separate raw Cost58 scan.

Any hypothetical equivalent unconditional rank-r replacement would save
2,718*(42-r) active gates per shot if all sites were replaced and no other
non-Cliffords introduced. A lower-rank replacement has NOT been discovered
or inserted by this audit. With isolated projected-guard maxima of 2,414
(889Q) and 2,502 (887Q), hypothetical rank38 gives 8,458 and 8,370 net
active savings per shot before other integration costs. That is insufficient
for 889Q and only a 385-gate score-only margin for 887Q at zero failures.

Separate actual R5 terminal components have 29,252 static T-like roundtrip
at 889Q and 30,772 at 887Q. If exactly one fully active roundtrip per shot
were added, with no other cost, required removal of old active gates plus
other savings would be at least 38,703 (889Q) / 38,757 (887Q) with no
failures. With one failure, 40,188 / 40,248 respectively. The full
occurrence counts, replaced active code, branch distribution, routing,
closing/gauge and resulting errors are not established. Therefore zero
new full-score improvement is credited to either component.

Reproduce in authorized workspace:
```bash
OPENBLAS_NUM_THREADS=1 python score_admission.py /path/to/authorized/assets \
  --component /path/to/final-result.json --out receipt.json
python -m unittest -v test_score_admission.py
```
The calculator opens existing evidence only; it performs no decoder
construction, simulation, submission or gate optimization.

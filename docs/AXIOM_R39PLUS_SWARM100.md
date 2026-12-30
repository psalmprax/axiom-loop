# R39+ Swarm100: mutually exclusive second refeed and full native validation
Six concurrent worker agents processed 100 mutually exclusive computational work units; this is not 100 simultaneous agents. All 413 non-overlapping native tensor windows were extracted from the hash-pinned actual GEO Tensor17 decoder, reindexing all prior substitutions. No duplicate window ownership or admitted work. Worker1 released units25–33 before completed results; worker3 took ownership after release. Unit28 had interrupted partial computation without a result, not simultaneous work. Final assignments 0–16,17–24,34–50,25–33+51–67,68–83,84–99, respectively.

## Actual complete native results
| Metric | GEO Tensor17 | GEO Swarm100 | Bridge Tensor17 | Bridge Swarm100 |
|---|---:|---:|---:|---:|
| Qubits | 900 | 900 | 900 | 900 |
| CCX + CCZ | 317207 | 317207 | 317207 | 317207 |
| Instructions | 161319465 | 161250044 | 161452745 | 161383324 |
| Official-core errors | 0/4096 | 0/4096 | 0/4096 | 0/4096 |
| Score (lower better) | 762519716997.3185 | 762519716997.3185 | 762519788417.6936 | 762519788417.6936 |
| Frozen stress union (two seeds) | 246/248 | 246/248 | 222/224 | 222/224 |
| Independent holdout union (two seeds) | 104/109 | 104/109 | 92/97 | 92/97 |
| Targeted phase witness | 2/2 | 2/2 | 1/1 | 1/1 |

413/413 strict exact local wins, 666,773→597,352 instructions in selected windows (10.4115% localized reduction), −69,421 instructions overall (~0.0430% of direct decoder), −73,639 CX, +4,218 SWAP = −60,985 CX-equivalent, 0T removed, no additional wires. Raw byte count drops 624,789 in each. Compressed gzip size increases slightly; no storage compression or robust wall-clock speed claim. In 4096 official-core matched shots, each candidate executed 300,569,322 fewer CX and 17,276,928 additional SWAP (=248,738,538 fewer CX-equivalent). All other active opcode totals and active Toffoli-like counts unchanged. Single elapsed measurements under concurrent load are not a fair latency benchmark.

## Independent mathematical admission and physical readback
100 complete output receipts, all 413 unique windows checked against source hash, input digest, exact arbitrary dirty-input Boolean ANF and strict Pareto nonincrease; no overlapping offsets. Second independent exact quadratic basis audit: 1,066,243 assignments and 99,482,685 output bit comparisons, 413 tamper rejections. Source and wrapped plans physically materialized and replayed; unchanged KMB register and classical guard columns byte-exact. Mapped wrapper old literals match exact physical permutation. Native score, all error indices/hash digests and active T exactly matched each predecessor across official-core and both frozen stress seeds, independent222×2 and adverse72×2. Additional legal weight19 case6/6 passed in direct candidate. Full 1,140-shot covariance preserved 957,600 syndrome,56,019,600 mask,68,400 ancillary bits and1,140 signed phases. All known decoder weaknesses retained, not repaired. No new error on matched panels.

600,000 new randomized fixed-Frobenius wrapper elimination attempts found 16 CX/word again, no reduction; previous 16-gate wrapper retained, not claimed optimal. Exact compiler algebra does not establish physical quantum advantage, better QEC, or universal superiority. Archived learned stochastic model witness replay reconfirmed 330/374 direct rule transfer failures, 264 R13 archived hash bindings and 14,080 prior-word consistency; current model files unchanged. Fresh model inference unavailable after workspace reset because target archived model weights were not present in the recovered authorized materials. No new model result claimed.

## Binary identity
GEO Swarm100 raw b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09,961042325 bytes. gzip fc6a3a811ce1bd2c8fc9cba7b99961da3a16b3fcf2e1441d549493e15c6c66d5,86657833 bytes.
Bridge Swarm100 raw 817e7444ee34985cc4ff65a7813fa8b4b5c1353435be1a239d072a0ed9aede1d,962241845 bytes. gzip 40ccf534065508a15a9fb24f542fb26f462e68ac2140be195fcff788382b2f93,88698974 bytes.
Both gzip files decompressed to their exact raw SHA256. Official simulator (kickmix c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e) and verifier (f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65) identical to prior receipts. Core sampler/simulator/confidence formulas used; no hosted leaderboard submission.

Decision: GEO Swarm100 is preferred lower-literal-instruction research implementation at unchanged score; bridge Swarm100 is the corresponding lower-instruction experimental alternate. Existing competitive score reference, official submission and stage unchanged.

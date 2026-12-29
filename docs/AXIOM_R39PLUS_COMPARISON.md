# R39+ complete decoder challenger compared with R39 and R46

The frozen R39 and R46 references are retained on their original commits. The corrected complete R39+ binary is `521dec6766c39784bacb02aec59be4422d690435cc522aafb9a6683ba24f2707` (989,516,528 raw bytes). Its exact native binary delta is retained in `runs/axiom_r39plus/linear-delta` and the corrected compressed classical event patch; `axiom_r39plus_materialize.py` reconstructs and hash-checks the complete binary from the original frozen R39. Independent materialization produced identical bytes. No leaderboard submission or stage changes.

| Metric | Frozen complete R39 | Corrected complete R39+ | R46 partial core |
|---|---:|---:|---:|
| Allocated width | 900 | 900 | 889 extraction, 851 root stage |
| Static Toffoli-like | 317,271 | 317,207 | 232,407 CCX partial subtotal |
| Instructions | 168,219,242 | 163,877,475 | Not comparable, incomplete |
| Raw bytes | 1,028,524,791 | 989,516,528 | Not an exported KMB |
| Executed CX (4,096 same official-distributed samples) | 185,098,706,934 | 167,415,205,878 | Not run on full official circuit |
| Mean active Toffoli-like | 315,394.687256 | 315,394.687256 | No full score |
| Local official-core score | 762,519,716,997.3185 | 762,519,716,997.3185 | Not scored |
| Official core value/phase errors | 0/0 | 0/0 | Not comparable |
| Scoped streaming reaction depth | 19,628 | 19,604 | Not directly comparable |
| Official CLI reaction depth | bad_alloc at 4.1GB cap | bad_alloc at 4.1GB cap | Not available |

R39+ removes 4,341,767 static instructions (2.581%), 39,008,263 raw bytes (3.793%), and 9.55355% of executed CX under the matched official distribution. The 64 static CCX removals are never active in that panel; the official score therefore ties. A separate unit-latency dependency depth model decreases 9,475,498→9,238,001 (2.506%). Neither modeled depth is an official CLI result. Native root and synthesis missing from the R46 subtotal must fit within 84,800 gates to meet the corrected static reference, subject to comparable gate accounting; 889 is not an integrated R46 width.

## Exact admitted rewrites

- 90 disjoint contiguous CX windows, all GF(2) linear maps independently tested on all 900 basis generators, fixed guard contexts. 4,317,261 CX removed. Unrestricted 140-window experimental plan saved 5,185,175 but increased scoped reaction depth; not selected.
- 24,442 dead classical writes and paired empty scopes independently taint-audited; all 65 NEG and 90,213 HMR retained.
- 64 older zero CCX deletions, exact event-retention replay and matched oracle behavior; no active T gain.
- Full native rank search found no new admissible CCX/CCZ savings under the tested tensor factorization screens; 13 prior speculative reuse proposals falsified on 512 valid syndromes. R46 rank-84 projection belongs to a different architecture, so its saving cannot be subtracted from R39.

Initial merged candidate rejected: falsely treated 65 NEG phase-sign gates as no-ops, causing 2,053/4,096 phase errors. Corrected semantic checker, fixed source emitter and exact official matched replay show the regression is repaired. Keep the rejected receipt as evidence; never promote that binary.

## Low-weight contract gap (not resolved in R39+)

Independent 192-case legal stress panel: R39/R39+ identical rows, all 90 cases of weights 1–17 fail syndrome restoration, all 96 of weights 18–35 pass, one exclusive phase error in six weight-zero cases. Shipped Google reference sample passes 192/192. The scoring distribution places only about 7.71e-7 mass on <=17 errors; hence the clean sampled official core does not establish general decoder correctness. Additional GTC bounded tests show exact recovery of 294 words with dynamic Laurent/projective tail handling, exhaustive 14,163 small-field coherent runtime-mask cases and 576 full-field root-block lanes without errors. This is not yet a full-sized native repair. No competition-ready promotion.

See `AXIOM_R39PLUS_INDEPENDENT_ORACLE.md`, `AXIOM_R39PLUS_CLASSICAL_CLEANUP.md`, `AXIOM_R39PLUS_LINEAR.md`, `AXIOM_R39PLUS_TENSOR_SCREEN.md` and the exact binary reconstruction manifest. Preserve original until full acceptance. The challenger is preferred on matched CX workload and storage, not a higher official score or lower width.

The bounded low-weight repair route is pinned to [AXIOM-GTC commit 555c0756a924dd0e8da358a4c5bbc8f9a34e8c3b](https://github.com/psalmprax/axiom-gtc/commit/555c0756a924dd0e8da358a4c5bbc8f9a34e8c3b). A matched R37 ancestor replay confirms the restoration gap predates R39; it does not replace the official R39 case-level evidence.

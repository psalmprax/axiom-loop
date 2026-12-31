# R6: complete 889Q decoder Clifford cancellation (Cost52 and Cost58)

This is a complete native decoder optimization, not a component-width claim.
The nonlinear count and benchmark score are intentionally unchanged: the new
certified improvement is lower static and executed instruction count.

| Metric | Cost52 donor → R6 | Cost58 donor → R6 |
|---|---:|---:|
| Width | 889 → 889 | 889 → 889 |
| Static instructions | 55,831,241 → **49,659,995** | 55,830,995 → **49,659,761** |
| Static Toffoli-like | 334,716 → 334,716 | 334,710 → 334,710 |
| Exact duplicate pairs removed | 3,085,623 | 3,085,617 |
| Static instructions removed | 6,171,246 (11.053%) | 6,171,234 (11.053%) |
| Scoped streaming reaction depth | 39,539 → 39,539 | 39,595 → 39,595 |

Cost52 removes 6,170,966 CX and 280 X. Cost58 removes 6,170,858 CX, 96 CZ,
280 X. The original source SHA commitments are pinned in
`r6-complete-artifact-pins.json`. Cost58 is reconstructed from its pinned
earlier evidence archive and the Cost52 donor; its raw SHA matches the previous
complete 889Q candidate exactly.

## Exact transformation and independent proof

A repeated self-inverse Clifford G can cancel when every intervening gate
commutes with G and the classical predicate is unchanged. For CX(a,b), the
intervening operations must not write control a or read target b. Writes that
toggle target b using other controls commute; SWAP/reset/read/phase events
are excluded when touching a forbidden wire. For X(b), no read of b; for Z/CZ,
no writes of their support; for SWAP, neither wire read or written. Every PUSH,
POP, HMR, reset, classical write and global phase operation is a conservative
barrier. The exact opcode, physical operands, explicit classical condition
and enclosing guard scope must match. Scopes are interpreted on arbitrary
basis states, not learned from sampled decoder inputs.

The producer scans the complete native KMB columns forward using last-access
barriers. A separate reverse scanner re-decodes all literal columns, rejects
overlapping endpoints and operand/condition mismatches, and checks earliest
future-conflict bounds independently for every pair. Removing any previously
certified pair only deletes intervening gates, so disjoint endpoints and even
overlapping spans remain safe: sequential cancellation does not introduce new
conflicts. The identity is exact in value and phase, including dirty inputs.
HMR and classical write sequences are not modified; retained columns and
register registry are byte-for-byte read back. Conditional predicates do not
change during a cancellation span. This proof does not depend on native
validation samples, which independently test integration and phase accounting.

Verified reverse endpoint checks: 6,171,246 Cost52 and 6,171,234 Cost58.
All native operand streams exhausted exactly. A synthetic forged endpoint
fails reverse verification; public exhaustive four-wire tests exercise
representative compatible gates and an incompatible-control negative.

## Paired official-sampler and original native simulator

Actual original pinned verifier sampler and compact Kickmix simulator, same
input and HMR seed for each source/candidate pair:

| Candidate/panel | Shots each | Source active instructions | Candidate active instructions | Reduction |
|---|---:|---:|---:|---:|
| Cost52 archived seed first two batches | 4,096 | 182,299,506,268 | 157,041,714,676 | 13.8551% |
| Cost52 fresh seed | 4,096 | 182,301,758,211 | 157,043,970,963 | 13.8549% |
| Cost58 archived seed first two batches | 4,096 | 182,300,400,606 | 157,042,625,968 | 13.8550% |
| Cost58 fresh seed | 4,096 | 182,301,031,207 | 157,043,258,087 | 13.8550% |

8,192 candidate shots each, same donor shots, 32,768 total native lane
executions. Every value output, ancilla, mask, raw signed phase digest and
all failure indices matched across each source/candidate. All observed error
counts zero; active T totals match exactly. Same-panel partial core score
unchanged for each donor/candidate because Q, T and observed errors unchanged.
Sampled native runtime is descriptive and noisy, not a guaranteed speedup.
The depth results above are from the pinned independently differential-tested
streaming implementation, not a fresh full official CLI reaction-depth run.

These four bounded direct paired tests do not alone establish full 102,400-shot
leaderboard acceptance; exact cancellation proof is broader than observed
shots, but no new nonlinear cost advantage is claimed. The 900Q GEO/R39+
incumbent remains unchanged.

## Complete generated binaries and reproduction

Cost52 R6 raw SHA
`69125120a53eb04af8608ce6626d51e6113b1404700ccb1cded67519147945df`.
Cost58 R6 raw SHA
`66927a3a273f74a9ae43ee24be2f00cc3547c25e9c6b34644fe401d78c192f7b`.

Both gzip binaries decompress to these exact native circuit hashes. Private
evidence output contains only new generated binaries and proof/test receipts,
not the original competition kit or raw donor binaries.

`complete_r6.run_study({"artifacts": private_asset_root, "study_output":
output_dir})` rebuilds Cost58, reruns the two scans, independent reverse proofs,
complete binary builders, streaming depth and paired native replay. It emits
gzip candidates and small receipts. Use Python 3.13 for the pinned native
simulator. Build scripts require NumPy, g++ and gzip.

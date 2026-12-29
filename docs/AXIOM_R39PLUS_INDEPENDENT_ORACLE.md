# R39+ independent complete decoder oracle

Scope: actual KMB files, independent original Google DQI simulator and proper field oracle. No full correctness proof, new official competition submission, or leaderboard claim.

## Frozen and challenger decision

All three valid files were evaluated using the original official simulator batch callbacks, with fixed explicit seed 39004537, same 2,048-shot batches (4,096 total) and identical input/simulator task seeds. The official archive came from the user's existing competition package; archive SHA-256 `908ed2e587ca4ed500ddac7b6da4b473af3c8779c983d5022de620b357791a30`. Untouched verifier SHA `f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65` and Kickmix SHA `c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e` match earlier official-core receipts. Python 3.13 required. The core adapter serially checkpoints official callbacks and skips official reaction-depth calculation; no default 102,400-shot budget or unmodified CLI pass is asserted.

| Arm | raw SHA prefix | ops | static Toffoli-like | value/phase errors | active Toffoli mean | local score |
|---|---|---:|---:|---|---:|---:|
| R39 frozen |85580d99|168219242|317271|0/0|315394.687256|762519716997.3185|
| R45 zero CCX drop |75391f2b|168219178|317207|0/0|315394.687256|762519716997.3185|
| Initial combined **rejected** |7aa96178|163009400|317207|0/2053|315394.687256|none|
| R39+ corrected |521dec67|163877475|317207|0/0|315394.687256|762519716997.3185|

All widths 900. Corrected and baseline effective upper bound .0214279379123 <1/16 at log2 delta -128. Initial rejected upper .6022469961565. The corrected file reduces *executed* CX operations by 9.55355%, 185098706934→167415205878 across the same shots; no active Toffoli, width or official-score gain. The 64 R45 drops are exact retained-event structural deletions independently replayed and passed the matched input panels; their mathematical zero proof is the prior conservative symbolic pass, not re-proved by finite shots. Their static reduction does not change executed Toffoli in this panel. The files are hash-bound; not all fully legal inputs work.

## Critical phase regression found and corrected

Original combined challenger removed all NEG (opcode base 0), confusing signed global phase with a no-op. Official execution had 2053/4096 phase failures and zero restoration errors. Corrected integration restores all 65 static NEG and 100561 executed NEG in the matched panel. Error-free on this distribution again.

The historical R45 custom native evaluator similarly ignored NEG. Independently regenerated archived synthetic 64-lane input byte SHA `47d2ec6070337054f5d25a6902e02e951e013ff34cbc66714552e487e0403109`; old native output reproduces 8 restoration/39 raw phase errors. Correcting native case 0 to XOR the active guard into the phase yields 8/5 raw errors. The untouched official simulator on this input finds the same 8 restoration failures and 5 raw phase errors, of which 1 is exclusive of restoration error; per-shot phase masks differ from native because RNG implementations differ. Native and official counts must not conflate raw and exclusive phase error. The source correction is regression-tested on direct conditional and nested guard NEG against the original Kickmix; antecedent archived result remains recorded.

Official exact 64-shot masks match R39, R45 and corrected R39+; no failures removed from reporting. Initial rejected arm diverges.

## Discovery: severe finite low-weight correctness gap

Independent fixed 192-case stress panel: each legally correctable error weight 0–35 represented ≥5 times. Field multiplication from independent polynomial 0x1053, primitive alpha=2; full 4095-entry power table checked against official library. Error positions and values sampled with fixed seed 39004539; masks include zero, sparse one-site and random uniform; phase parity directly computed from original sparse errors, not decoder output. Official simulator seed 39004541.

- Frozen R39, R45 and corrected R39+: **all 90** cases weight 1–17 fail syndrome restoration, with zero scratch junk. All 96 cases weights 18–35 pass; 1/6 weight-zero cases has phase error. Overall 90 value errors and 1 mutually exclusive phase error. All 192 rows, including counts and observed phases, agree exactly among these three files.
- Google's shipped reference sample passes **192/192** same legally valid inputs, confirming the low-weight problem is real, not an ill-posed input or an incorrect GF/mask interpretation. Sample mean Toffoli-like 5,186,321 vs R39 299,445 on this stratified panel (not a competition score).
- Why the official distribution hides the defect: the official DQI eigenvector probabilities give P(weight≤17) = 7.712609753985097e-7 and mean weight 31.046737331746638. No contradiction with the clean 4,096-shot official-core panel. The stratified 192 cases intentionally are **not** drawn from the DQI scoring distribution; their high failure rate must not be used to calculate the official score.
- This remains a contract coverage gap for low-weight inputs, not a fully correct arbitrary syndrome decoder. Diagnosis: all affected restoration errors are in S registers, not scratch. Source-level origin not identified; correcting it needs separate architectural work. Neither R45 nor corrected R39+ closes it.

## Reaction depth / reproducibility

Original reaction-depth function attempted with address-space cap 4,100,000 KiB. See exact receipts; full unmodified CLI benchmark remains uncompleted. Local dependency-depth computation is separate and not a substitute.

Sources: archived R45 input builder, existing `omega_official_dqi_score.py` adapter, `axiom_r39plus_synthetic_oracle.py`, `axiom_r39plus_weight_oracle.py`, `axiom_r39plus_compare_receipts.py`. Raw full KMB binaries and the authorized original Google ZIP are not put in Git. From repository root with original archive's kickmix module and verifiers directory available, use Python 3.13:

```sh
export PYTHONPATH=<official>/kickmix:<official>/verifiers
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3.13 scripts/omega_official_dqi_score.py <kmb> <checkpoint> <receipt> --salt r39plus-matched-panel --seed 39004537 --num-shots 4096 --batch-size 2048
python3.13 scripts/research/axiom_r39plus_weight_oracle.py <kmb> <stratified-receipt>
# Recreate prior-synthetic.bin with archived R45 builder and GTC at pinned branch:
python scripts/research/axiom_r45_native_inputs.py <R39-kmb> prior-synthetic.bin
python3.13 scripts/research/axiom_r39plus_synthetic_oracle.py <kmb> prior-synthetic.bin <synthetic-receipt>
python scripts/research/axiom_r39plus_compare_receipts.py docs/evidence/axiom-r39plus-replay
```

The native NEG regression is executable with the original library and a C++ compiler, and checks direct, conditional and nested guarded NEG on all 64 lanes. Local direct function execution passed (pytest unavailable under the required Python 3.13). See `native-neg-regression.txt`. No hosted CI or physical hardware claim.

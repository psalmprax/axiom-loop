# AXIOM-NEXUS R2 — independently verified feedback dispatch

## Actual cross-project trial
SCIENTIA-X stage e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7 generated candidates using `omega_partial_field.complete` and `complete_symmetry` with two fixed seed schedules. APEDP stage c21bfb37d480104425bac447fd7571a894779f3b independently checked exact field completion, recomputed residuals, verified irreducibility and basis products. Development labels additionally required exact recovery of withheld full synthetic truth and eight frozen operand pairs. Five actual source files pinned by git object and SHA256; no copied acceptance checker.

Frozen data: 120 degree12 development cases, 120 separate structural holdout cases including degree24 transfer. Mask family identifiers, fixture seeds, withheld truth and outcomes are NOT features. Corruption/no-anchor panels are negative controls; 6 development and 6 separately named holdout families, zero observed-tensor overlap. `fixtures.py` generates both sets before model fitting and invokes no proposer. The script loads development, evaluates labels, trains three fixed L2 logistic models (seeds11/23/37; C=1, no holdout tuning), saves portable checkpoint and baseline choices, only then loads holdout and freezes route plans before scoring labels.

All policies use at most eight anchor attempts per puzzle. Single-arm policies make one capped call; fixed split portfolio uses at most two four-attempt calls, stops on first APEDP-accepted certificate and never uses hidden truth for fallback. Strong comparator selected on DEV success and actual attempts: fixed split portfolio. 1,920 actual proposer calls across complete route evaluation (four routes × two budget settings ×240 fixtures); 480 development labels for the learned ranker. Actual field-basis proof is supplied by APEDP, not merely by fitted model. The learning implementation sees observed entries only.

## Measured structural holdout
| Policy | Qualified/120 | Actual anchor attempts | Calls |
|---|---:|---:|---:|
| DEV-best static | 50 | 680 | 120 |
| Feasibility-aware DEV-best static | 50 | 680 | 120 |
| Nonlearning exact-anchor heuristic | 79 | 680 | 120 |
| DEV-selected split portfolio | **79** | **480** | 181 |
| Learned seed11 | 59 | 680 | 120 |
| Learned seed23 | 51 | 680 | 120 |
| Learned seed37 | 51 | 680 | 120 |

DEV learned seeds all tie static/heuristic/portfolio at 92/120; the learned ranker generalizes poorly on unseen rectangular/banded structures. Paired differences vs strongest DEV-selected comparator −20/−28/−28, no superiority. The fixed portfolio is a real improvement against static route on this heldout (+29 qualified, −200 attempts) and matches the simple heuristic with fewer actual anchor attempts but more calls. Local elapsed times are descriptive only, vary with process scheduling, and are not matched CPU-instruction benchmarks. No learned candidate promotion. No claims of universal field completion or physical discovery.

Negative controls: all 40 heldout corrupted/no-anchor cases have zero qualifications over all 8 route-budget combinations each; independently mutated valid completion receipts rejected on both DEV and holdout. Complete protocol passes, not a learned-win claim.

## Operational feedback handoff
`load_checkpoint(path,expected_sha256)` verifies frozen checkpoint content. `predict_route(observed,model)` uses only observed words and portable decimal-string model parameters. `dispatch_observed(observed,checkpoint,repos,policy="fixed_split_portfolio")` invokes actual candidate generation, then actual APEDP proof; returns certified observed field model or refusal. Learned seeds can be requested explicitly as experimental routes but are not the default after adverse evidence. No hidden truth is needed for use; a certificate proves exact observed consistency, not unconditional unseen truth. Equal-budget contract checks attempts≤8.

## Reproduction / artifacts
Install `learning.py`, immutable `development.json` / `holdout.json` adjacent. `run_study(repos)` accepts exact pinned stage slug→local path plus optional `study_output` directory. Output files written there (or a new temporary directory), never under protected source module. Source package remains clean. Generated evidence: development-receipt.json, checkpoint.json, holdout-route-plan.json, holdout-receipt.json, study.json, plus run logs. Fixture SHA-256s c8c78b1180cab8a98c66926adc467993313a8116cc6554eaa4b542e152ca516d and a6a805bd1fa0d3311b5ca5989b33983e5375ac5a5c83ba2ab6d530e677c2ec3b. Both full runs yielded byte-identical checkpoint and frozen route plan; semantic receipt digests identical, wall time not expected to match. Portable replay lives in sibling `learning-replay/` with all generated receipts. Run `NEXUS_LEARNING_RUN=/absolute/output/path python -m unittest -v test_learning` using pinned source siblings; all eight tests passed. No repository mutation.

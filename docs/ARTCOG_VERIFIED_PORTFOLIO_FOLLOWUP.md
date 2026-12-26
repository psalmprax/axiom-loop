# ArtCog follow-up — independently replayed resource portfolio

25 December 2026. No frozen submission/production change. Previous portfolio
trusted callback verdicts; new opt-in selector independently verifies every
legal basis input and real ±1 phase of each candidate, including encode/decode
and unmapped zero scratch. Rejects empty domains, invalid layouts, forged
callback success, nonmonomial/guarded gates, and widths over 12. It uses exact
commutation of gates with disjoint write/read conflicts to cancel involutions;
then independently replays the optimized candidate. Toffoli-like and total
instruction counts take priority because the external width stays unchanged.

Same 600-window seed 20261225 and a second 600-window confirmation seed:

| Panel | Source ops | Previous ops | New ops | Source T-like | Previous T-like | New T-like |
|---|---:|---:|---:|---:|---:|---:|
| Original | 6880 | 6581 | 5356 | 1467 | 1452 | 1340 |
| Confirmation | 6802 | 6466 | 5186 | 1373 | 1334 | 1220 |

83,122 independently replayed legal basis cases across both panels; not unique
full-circuit trials. 69 and 101 selected local-width reductions. Twelve focused
unittest methods passed (6 old, 6 new). The six actual compiler/checker module
blob hashes matched the current stage versions before replay.

Real R27 A-measured.kmx: 682,591 lines, width 892. Screen of 62,339 bounded
monomial windows (409 untouched barrier lines) identified 14 changed windows,
49,152 exhaustive local basis checks, 68 fewer instructions, **zero Toffoli-like
savings**. No reduced interface width, no full decoder certification, no new
Kaggle score. This result is explicitly negative for the competition objective.
The real-module receipt hashes the source and hypothetical output stream; the
original was not modified. No output is submitted. The source is from the prior
R27 evidence archive, not packaged in this repo.

Reproduce with Python assertions enabled in matching sibling repos:
`PYTHONPATH=.:../axiom-gtc/src:../science python -m scripts.artcog_verified_portfolio_study`
`python -m unittest discover -s tests -p 'test_artcog*.py'`
`python -m scripts.artcog_real_module_study /path/to/A-measured.kmx --width 892`.
The receipts are `docs/artcog_verified_portfolio_receipt.json` and
`docs/artcog_real_module_receipt.json`. Remaining: general measurement-aware
verification, whole-decoder liveness/terminal architecture, official multi-salt
verification. No claim of meeting 889Q.

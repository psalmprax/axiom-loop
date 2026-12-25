# AXIOM-Q / DQI R27 — measured terminal projection and global width accounting

25 December 2026. **Research evidence only: not a Kaggle submission.**
Pinned full-width source: r2/dqi-optimized.kmb SHA-256
a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3.

## Verified outcomes

- Scan all source lifetimes above 889 (not only 900). There are 32,964,679
  over-width source steps including the central scan. Prior verified local
  intervals and staged macro intervals cover a projected 27,019,791 steps;
  5,944,888 remained. R27 compiles 1,459 disjoint additional affine windows
  (1,065,138 additional over-width steps; 199,006 of them exactly 900-width).
  Their source operations: 1,273,632; replacement: 1,380,812. All 16,009
  original Toffoli-like gates preserved, zero added. Local widths 840–889.
  All windows passed independent opcode/operand match, affine certificates,
  conditional phase and restoration; 329,824 parity classes, 85,631 events,
  1,185,504 linear steps, 280,128 actual-syndrome and 93,376 synthetic
  window-shot instances. These are local tests, not unique full decoder
  shots. 1,700 admitted local windows across R25–R27. Projected union leaves
  4,879,750 steps over 889, including 1,198,996 at 900. This is diagnostic
  coverage of source lifetimes, *not* a physical whole-circuit allocation.
- The selected terminal A interior [155336724,155547244) is 210,520
  source operations, compiled at 880 Q with all 1,409 Toffolis preserved.
- Complete A module [155333132,155549428): source 900 Q, 216,296 operations,
  1,554 Toffolis; new **892 Q**, 682,591 operations, 1,680 Toffolis. Includes
  exact rank-42 nonlinear entry gauge, 1,428 early Toffolis, and 210
  terminal products. A prior 891-boundary rank model needs 892 when
  last-used control rows and target scratch are both accounted for.
  The compiler explicitly creates/discards row-space coordinates and
  retargets independent HMR outcomes into all 24 original outcome bits.
  It updates later product phases and final survivor parities. The
  independent terminal checker verifies 182,854 actual terminal gates,
  all symbolic output/phase coefficients and rank 24 of recovered
  measurement outcomes; deliberate phase mutation rejected. The full A
  module passed 192 actual + 512 synthetic legal-entry shots, paired to the
  source HMR outcomes, with zero restoration or phase errors. Early
  transvection compilation and entry constraints use prior source
  reconstruction; these are not independently certified for arbitrary
  900-coordinate illegal states. KMB exact text round trip verified.
- Mathematical search: exact three-product polarization identity,
  2,500 random identity trials, real 1,160-coefficient terminal tensor
  equality in the 48-dimensional control span. Explored multiple
  factorizations, orderings, transition-aware bounded subset search,
  and 7,200 one-product split schedules. Single congested transition
  remains 892; no optimality claim. Discovered six nonlinear virtual
  coordinates created in the first block, not used or changed during the
  remaining 33 early blocks; their controls are invariant. A six-coordinate
  gauge schedule has a projected 888 peak inside the gauge but the exit
  still requires 892, including separate exact reconstruction schedules.
  No 889-footprint gauge replacement compiled.
- Whole DQI staged composition: actual pinned official distribution and
  Kickmix simulator, 256 shots per seed 4813 and 91241. Original residual
  segments + R20 forward + R19 scan + R27 complete A + R27 affine window
  815 + R20 reverse; all 512 paired shots passed value, phase and scratch
  checks. Raw residual segments still use 900 Q. Mean baseline Toffoli
  315421.751953125; candidate 321631.56640625; +1.968734% at same width.
  At hypothetical 889 Q, Q^2*T would be 0.508603% lower with equal error
  factor; integer break-even 891. These are paired sample cost comparisons,
  not official multi-salt verifier scores. Do not upload R27 as a solution.
  Full source and benchmark package not redistributed.

## Reproduction

Restore the preceding R25/R26 and R20/R19 evidence archives and sibling
repo snapshots. Install the four new repository modules from repo_modules.
Use assertions enabled and the authorized pinned Kickmix/official
benchmark files. Source slices are regenerated rather than redistributed.
The two R27 KMB modules are research-only and have local register interfaces.

From quantum-lower-qubit:
```bash
python r27/screen_width.py
g++ -O3 -std=c++17 r27/target_screen.cpp -o r27/target_screen
r27/target_screen r2/dqi-optimized.kmb r27/remaining-overwidth.tsv r27/frames/segments.tsv
python r27/compile_adaptive.py
python r27/verify_adaptive.py
python r27/regression.py
PYTHONPATH=r19:r20:r6 python r27/terminal_projection_schedule.py r27/A-best.json
python r27/compile_terminal.py
python r27/verify_terminal.py
python r27/prove_terminal.py
PYTHONPATH=r4/official/kickmix /usr/bin/python3.13 r27/render_A.py
PYTHONPATH=r4/official/kickmix /usr/bin/python3.13 r27/render_local.py
python r18/slice_circuit.py r2/dqi-optimized.kmb r27/segment-A-before.kmb 148106027 155333132
python r18/slice_circuit.py r2/dqi-optimized.kmb r27/segment-local-before.kmb 155549428 157967283
python r18/slice_circuit.py r2/dqi-optimized.kmb r27/segment-local-after.kmb 157977328 169340273
PYTHONPATH=r19:r14:r6:r13:r12:r11:r4/official/kickmix:r4/official/verifiers /usr/bin/python3.13 r27/staged_verify.py
```
The exact 1,459 interval selection, entry frames and bit-sliced snapshots
are included; generate fresh snapshots with r25/checkpoint_snapshot
and r27/cuts.txt. The alternative search scripts/logs are exploratory;
their failures are recorded, not silently counted as successful modules.
Next: solve the gauge exit without over-allocation, maintain whole-program
physical interface across all above-target source lifetimes, and test a
single-file complete candidate under official full verifier salts. No change
to the incumbent competition submission.

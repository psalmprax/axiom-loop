# Robust common-basis switching follow-on
Prediction: minimize worst-basis projected nominal risk among all disjoint R13
rotated training layouts within 1.25x ECR; use the top three for full signed nominal
risk and select maximin against reference hotspot rather than total mean. Use
common X/Z confidence and calibration goodness-of-fit gates before switching.
These choices follow the observed mixed initial portfolio results but are frozen
before a distinct new panel. No earlier holdout shots reused. Use new seeds,
12 episodes x 12 epochs, 4096 eval shots per layout/basis, 1024 pilots on each
layout/basis. Guard: both expected per-basis improvements >=0.015, max regime
weight >=0.995, and aggregate multinomial deviance below simulated 99th
percentile for inferred regime. Pilot deviance calibration uses 1024 model
replications. Decisions do not see evaluation labels. Test matched bank
and new transfer regimes (multipliers 1.62/1.35, 1.68/1.40, mixed site subgroup,
1.18 global). Compare guarded common mapping, unguarded common mapping, and
fixed R13, all using the same model bank and pilot budget. All failures and
switch counts reported; strict improvement requires benefit in both bases and
both panels under p<=.05/4; no physical claims or changed defaults.

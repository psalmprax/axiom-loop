# Causal common-layout remapping follow-on (exploratory)
Prediction before evaluation: a shared physical noise regime inferred from unlabeled
pilot syndromes on two X/Z common layouts allows a lower-risk route to be chosen
before evaluation. This addresses architecture feedback rather than only decoder
selection. Fixed R13 reference vs alternate selected by R13 training score,
disjoint logical placement sites and <= 1.15x ECR count. No held-out results select
the alternative. Both arms use the same calibration bank and pilot budget. All
regimes are synthetic multipliers anchored to historical Sherbrooke calibration.
Matched bank: nominal, reference-site hotspot, alternate-site hotspot, global
drift. Transfer bank: continuous intermediate strengths, mixed-site hotspots,
and a disjoint-subset hotspot. Both bases share one selected layout per epoch.
Decision: weighted predicted risk for a fixed equal-prior decoder with 0.003
switching penalty, followed by soft posterior-mixture decoding on whichever
layout is chosen. Compare fixed reference/alternative with the same adaptive
decoder; primary comparison is fixed reference. 12 independent episodes x
12 epochs x 4096 evaluation shots per basis per panel per layout. Each epoch
has 256 pilot shots for each layout/basis; no labels enter policy. No actual
physical switching; simulated gate costs and pilot overhead reported. Separate
fresh seeds from prior adaptive campaign. Sign test per episode (not per shot);
both panels and both bases must improve against fixed R13 with p<=.05/4; report
alternative comparison and cost separately. This is not APEDP promotion.

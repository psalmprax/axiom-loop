# AXIOM-QPU R14 experiment plan (exploratory)
Prediction before evaluation: a one-logical-bit signed Walsh marginal will reproduce
R13 Bayes decisions (up to numerical ties), halve its dense transform dimension,
and lower compute/storage cost. Updating changed categorical factors should reduce
recomputation for local drift. A syndrome-only causal mixture should beat the fixed
nominal decoder and a static equal-prior mixture in the modeled switching panel;
out-of-bank stress may fail. Neither hardware validity nor general RSI is asserted.
Runner: ChatGPT. This is a bounded engineering experiment, not APEDP preregistered
scientific promotion or independently cold-reviewed evidence.

Same R13 X/Z circuits, identical shots for every decoder, equal precomputed model bank
and pilot observations for static mixture/hard/soft policies. The R13 nominal full
posterior remains an additional reference using no pilots. Pilot labels discarded.
Each independent episode: 16 epochs, 4096 evaluation shots and 256 extra unlabeled
pilot shots per epoch. 12 episodes per basis per panel. Fixed bank: nominal, uniform
1.25 drift, localized gate hot spot, localized readout hot spot, overlap stress.
Matched panel switches among bank regimes; transfer panel uses distinct mixtures,
an unmodeled displaced hot spot, and different correlation strength. Freeze
all policy parameters and seeds before evaluation; evaluate per episode paired
difference (one-sided exact sign test, ties removed), no post-hoc selection.
Report failures of all arms, both panels and both bases; promotion requires
improvement over static mixture for both bases in both panels, with Bonferroni
p<=0.05/4. Hard and uniform comparison secondary. No claim of physical results.

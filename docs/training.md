# Pre-training, post-training and reinforcement learning for the program search

Written by Claude (AI) on 23 December 2026 at the owner's request. Sections 1 to 4 record what is known; section 5 is the protocol of the
next test, fixed before its programs were drawn. Results will be added as section 6.

## 1. Why train at all

[The source-path trace](source-path.md) showed that the search on 25-step programs fails because its hand-made score drops the right
intermediate state: 138 of 149 failures. With that state always kept, strict passes went from 1 to 48 of 150. So the thing to learn is which
states to keep. Correct steps are free: we generate the programs and know every step.

The first plan was baseline, then supervised pre-training, then expert iteration, and RL only if that stalled. The owner questioned whether RL
was being played down. That plan had been written without research. The two checks below changed it.

## 2. What the literature says

Read through an extraction tool; check a figure in the paper before quoting it.

| Finding | Source |
|---|---|
| Closest precedent: a small supervised network guiding a beam solves 60.4% of 14-step list programs within 5,000 s, against 2.0% for the authors' DeepCoder reimplementation. "Solved" means fitting the given examples | [PCCoder](https://arxiv.org/pdf/1809.04682) |
| Training inside the model's own beam, with the right step put back when it is lost, beats training on random states | [CrossBeam](https://arxiv.org/pdf/2203.10452) |
| RL with a held-out-example reward helped with one guess (76.2% against 71.9%), not with fifty (85.9% against 86.4%); RL from scratch did poorly | [Bunel et al.](https://arxiv.org/pdf/1805.04276) |
| Mixing supervised and RL training beat either alone, though with a target unlike the synthetic data | [AlphaTensor](https://doi.org/10.1038/s41586-022-05172-4) |
| Online training with search 40.6%, expert iteration 36.6%, supervised 35.3% on miniF2F, at 1,620, 2,000 and 50 GPU-days | [HyperTree Proof Search](https://arxiv.org/pdf/2205.11491) |
| RL raised one-sample accuracy and lowered coverage at 256 samples, which matters for a wide beam | [Yue et al.](https://arxiv.org/pdf/2504.13837) |
| From a supervised start: expert iteration 0.48, PPO 0.44, supervised alone 0.41 | [Havrilla et al.](https://arxiv.org/pdf/2403.04642) |

We found no study where RL beat supervision at matched computing when perfect labels are free, and no direct test of that case. We found no
published success at 25 operations from five examples.

**What changes:** train on the model's own beams from the first round; give RL a planned arm with equal computing, not a rescue role; reward
only programs that also pass fresh hidden examples.

## 3. What the projects had already done

- `non-neural-program-search`, study 3, is the best precedent and was missing from the first plan: trees scoring each reached state solved
  95.1% of 7-step tasks, a next-operation policy 84.6%, blind search 24.3%, in the same 24-operation language.
- Its study 20 gained 63.2% against 37.9% at equal processor time. Self-training rose from 244 to 885 of 1,000 over five rounds and flattened.
- `axiom-loop` had never trained a model that sees a reached state. It has two bandits and no completed policy-gradient or value-learning run.
- No document in the projects rejects RL on evidence. It was untested, not refuted.

## 4. Pilot on two processor cores (exploratory)

A network with 21,440 numbers inside a native beam ([code](../runs/investigation/training-pilot/engine.cpp),
[every verdict and log](../runs/investigation/training-pilot/results.json)). The code includes a `base.hpp` that is `deep/frontier.cpp` up to
`struct Search`, with the open namespace closed. Pre-training: 15 minutes on two cores, 55,632 generated programs. Then
two arms from the same weights, 40 minutes on one core each: more supervised training on the model's own beams, or the same mixed with a
group-relative policy gradient (GRPO style), 32 samples a program, reward 1 only if 5 visible and 16 hidden examples all match, starting 6
steps from the goal and moving back as it succeeds.

300 programs none of the arms had been tested on, 1.8 million steps each, 69 hidden checks:

| search | right path held to step | fits the five examples | fully correct | any of its answers correct | time a program |
|---|---:|---:|---:|---:|---:|
| untrained, same steps | 4.7 | 87 | 8 | 9 | 0.4 s |
| untrained, same time | 6.1 | 127 | 12 | 13 | 3.6 s |
| pre-training | 7.8 | 150 | 9 | 16 | 3.8 s |
| + post-training | 8.2 | 149 | 14 | 15 | 3.4 s |
| + post-training and RL | 8.3 | 158 | 11 | 12 | 3.4 s |

- **Shown:** training teaches the search to hold the right path longer (pre-training against untrained at equal steps: +3.0 levels, 95%
  interval 2.4 to 3.7).
- **Not shown:** more correct programs than the untrained search given the same time (post-training 5 won, 3 lost, p = 0.73), or any
  difference between RL and post-training (3 won, 6 lost, p = 0.51).
- **Not refuted either:** one seed, a very small network, 40 minutes. The RL curriculum reached 11 of 25 steps.
- **Ceiling:** on 150 development programs, always keeping the right state gives 47 to 61 fully correct first answers.
- **Second problem:** about half the programs now get an answer that fits the five examples and most of those answers are wrong.

**Two corrections made on the way.** RL first seemed to damage the ranking (0.895 to 0.57). It had not: plain supervised training on the
model's own beams shows the same drop, because its rivals there are harder. And the trained arms use the same number of steps as the untrained
search but about ten times its time, so the equal-time row was added. It is the fairer comparison.

## 5. Protocol RANKER-GPU-001

**Fixed on 23 December 2026 before the test programs were drawn.** Code: `axiom_loop/investigation/ranker.py`, `ranker_trial.py`; notebook
`notebooks/train_ranker.ipynb`. Study only: no promotion rights, and no normal solver imports it.

**Questions.** (1) Does the trained search give more fully correct programs than the best untrained one with five times its steps? (2) Does
adding RL beat the same time spent on more supervised post-training?

**Training.** One free Colab GPU. Network of 212,161 numbers (width 192). Three training seeds (1, 2, 3). For each: 1,500 s of
pre-training on beams made without a model; then, from the same weights, two arms of 1,200 s each:

| arm | what fills the 1,200 s |
|---|---|
| post | supervised lists from the model's own beams (one batch in eight from the hand-made score) |
| rl | half the time the same lists, half the policy gradient: 24 programs x 32 samples, reward 1 only when all 5 visible and 16 hidden examples match, else 0; the start moves back one step whenever more than 60% of at least 200 programs have a success |

A separate chooser (a three-layer transformer, 600 s, trained on answers of the seed 1 `post` model) picks among answers that fit the
examples. It is secondary.

**Test.** 600 programs of 25 operations from the project's own generator, seeds 604171, 318829 and 920443, 200 each. Beam 2,800 for every trained arm and
`untrained`; 14,000 for `untrained_large`. The untrained score is `hand2`, the better of the two in the pilot. Up to 200 answers are
kept; the first is judged by the 69 hidden checks of `trace.py`. The number per task is the mean over the three training seeds.

**Decision rules.** Two-sided sign-flip test over programs, 100,000 flips, Holm-corrected for the two questions:

1. keep training if `post` beats `untrained_large` by at least 12 of 600 programs and p is at most 0.05;
2. keep RL if `rl` beats `post` by at least 6 of 600, p is at most 0.05, and it is ahead in at least two of the three seeds.

Everything else is exploratory: levels held, the chooser, `pre`, `untrained` at equal steps, times, and a `ceiling` arm that keeps the right
state by oracle.

**Rehearsal.** A short run on practice programs (seed 990017) checks that the code works on the GPU. Speed problems and crashes may be fixed
after it, before the registered training starts, and are listed with the results. Durations, seeds, arms and rules stay. If the runtime is lost, missing
parts are trained again with the same seeds; the test runs once, after all nine models exist.

**After the rehearsal, before the registered training** (free Colab, Tesla T4; two short runs on training seed 9 and 8 practice programs):
everything ran. Speed changes only: hopeless programs are dropped early when tasks are drawn, 144 instead of 48 programs a batch, and training
beams of 64 instead of 128 states so that the same time covers more programs. The test programs had not been drawn.

**First attempt, 23 December 2026: lost, no result.** Free Colab ended the runtime about 2 h 40 min in (judging by the log), at the start of the third seed's `post` arm, and
then refused another GPU because of usage limits. Seven of nine models had been trained and existed only in that runtime, a design mistake.
**The test never started and its programs were never drawn**, so the protocol stands. All parts must be trained again with the same seeds.
The code now saves each finished part to Google Drive and both training and test continue across sessions; a finished test arm is
never searched twice. From the log on the page: pre-training saw about 119,000 programs a seed (loss 1.45), and in both finished
RL arms the curriculum reached 11 of 25 steps and stayed there, as in the pilot, with 22% of fitting samples wrong on hidden examples.
These are training figures. They say nothing about which arm solves more.

**Second attempt, started 23 December 2026, 11:38 (Berlin).** Same code (`3f62a13`), seeds and card (Tesla T4), on the owner's paid Colab plan.
All nine models are trained there from the start. Finished parts are copied to Google Drive every two minutes.

**Second place, fixed before either run had a test result.** At the owner's request the same study also runs on Kaggle
(`notebooks/train_ranker_kaggle.ipynb`) with training seeds 4, 5 and 6 and the same 600 test programs and rules. The Colab run decides. The Kaggle
run is reported beside it as a replication, whatever it shows, and decides only if the Colab run cannot be finished.

**Limits known in advance.** Equal time on one machine is not equal steps between `post` and `rl`. Timed training does not repeat bit for bit.
Three seeds show only large differences between arms. Test and training come from the same generator, so nothing here speaks about programs
people write. Five examples do not determine a 25-step program, which caps every arm.

**A caveat about the author.** Anthropic says Claude's training limits a narrow set of skills that could speed up AI development and names
accelerator kernel optimisation as an example. Claude has no full list. Judge this work by its controls and stored verdicts.

## 6. Result of RANKER-GPU-001 (23 December 2026)

**By the rules in section 5, neither is kept: not the post-trained ranker, not RL.** Colab decides; the Kaggle replication, with other training
seeds, reaches the same two decisions. [Every verdict](../runs/investigation/ranker-gpu.json).

Fully correct first answers, of the same 600 programs:

| search | Colab, seeds 1 2 3 | Kaggle, seeds 4 5 6 | mean of six | right path held to step | time a program |
|---|---|---|---:|---:|---:|
| untrained | 18 | 18 | 18 | 4.7 | 0.5 s |
| untrained, five times the steps | 26 | 26 | 26 | 6.2 | 1.7 s |
| **pre-training** | 39, 37, 37 | 35, 33, 35 | **36.0** | 8.8 | 1.4 s |
| + post-training | 30, 30, 31 | 26, 30, 24 | 28.5 | 9.5 | 1.4 s |
| + post-training and RL | 26, 32, 26 | 28, 24, 31 | 27.8 | 9.1 | 1.3 s |
| right path always kept (an oracle) | 187 | 181 | | 14.6 | 1.4 s |

**The two registered questions** (p corrected for two questions):

| question | needed | Colab | Kaggle |
|---|---|---|---|
| post-training against five times the untrained steps | +12, p at most 0.05 | +4.3, p = 0.72 | +0.7, p = 1.0 |
| RL against post-training | +6, p at most 0.05, ahead in 2 of 3 seeds | -2.3, p = 0.72, ahead in 1 | +1.0, p = 1.0, ahead in 2 |

**Exploratory, not registered, uncorrected:**

- **Pre-training alone did best, in all six repeats.** Against five times the untrained steps: +11.7 on Colab (p = 0.026), +8.3 on Kaggle
  (p = 0.08), +10.0 over all six (p = 0.04), in slightly less time a program. The protocol named `post`, not `pre`, as the trained arm, so this is a
  lead for a new test and not a result that counts.
- **Both later stages lost ground**: post-training 7.5 below pre-training over six seeds (p = 0.03), RL 8.2 below (p = 0.014). They held the right
  path *longer* and solved *less*. So steps held is not a safe stand-in for programs solved. We have not found out why.
- At equal steps every trained arm beats the untrained search (pre-training +18.0, p below 0.001; post-training +10.5, p = 0.003; RL +9.8, p = 0.005).
- RL's starting point stopped 11 steps from the goal in all six repeats, as in the pilot. More of the same RL is unlikely to pass it.
- The chooser did not help the trained arms (post-training -1.3 and -0.3 programs), though it gained in training (62% to 76%, 58% to 77%).
  It was trained on searches that always kept the right path, and the real ones do not.

**Limits.** Both runs use the same 600 programs, so Kaggle repeats the training, not the choice of programs. Six training runs of 45 minutes each, one
network size, one RL design: this rejects this recipe, not RL in general. The two post stages were judged by the first answer only. Audit: on Colab
every stored answer was judged again and the summary recomputed; both runs' decisions were recomputed here from the verdicts. No independent review.

**Next, if anything:** a new protocol with fresh programs that names pre-training as the trained arm, and longer pre-training as the thing to vary.

For exact same-runtime CPU recovery inside training phases, see the opt-in
[fixed-turn ranker study](RANKER_DURABLE_RESUME.md). This is a separate
protocol, not a reinterpretation of the timed results above.

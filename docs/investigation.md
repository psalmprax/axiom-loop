# R1–R32 investigation · 22 December 2026

**Decision.** Keep the current solver, exact lookup and independent judges as defaults.
The most promising next search experiment is to generate more *different* correct-looking
programs before asking a teacher to distinguish them. For the memory experiment, keep
a separate key index per project and protect other entries during a correction. The learned gate
alone is unsafe for unknown keys.

This is an exploratory CPU study. Several tracks share an experiment. A proxy tests a
specific part of an idea and leaves the broader question open. No model was promoted.
The [initial programme](research-programme.md) gives the papers and earlier evidence
for R1–R16. IDs here refer to that programme, separate from the implementation map.

## What happened on long programs?

[Search results with per-task proposals](../runs/investigation/subgoals.json) ·
[Training and replay](../axiom_loop/investigation/subgoals.py) ·
[Native scoring](../axiom_loop/investigation/guidance.hpp)

The solver got just five example pairs per task. It received no teacher checkpoints
or hidden inputs. All seven policies passed the **same one of 120** problems under
the strict check. Across their combined answers, 87 tasks had no visible match,
16 had a single distinct proposal, and only 17 had competing proposals.
Even perfect selection among these returned programs could solve only one.
Increasing recall precision cannot recover a program the search never returned.

| Policy | Matches five examples | Passes five hidden | Passes all 69 hidden | Native steps, millions | Worker seconds |
|---|---:|---:|---:|---:|---:|
| Original | 26 | 5 | 1 | 181.29 | 31.0 |
| Disable reverse joins | 13 | 3 | 1 | 202.30 | 32.4 |
| Constant average target | 23 | 3 | 1 | 185.27 | 37.5 |
| Linear predictor | 25 | 2 | 1 | 181.59 | 36.9 |
| Hard-example weighting | 26 | 3 | 1 | 180.74 | 36.6 |
| Adaptive width | 26 | 3 | 1 | 173.90 | 39.4 |
| Neural predictor | 25 | 2 | 1 | 181.61 | 36.5 |

We generated 720 practice programs and three groups of 40 new 25-operation programs
with distinct sources and visible tasks. Training targets were five properties of
each list at steps 5, 10, 15 and 20. They describe length, sign, parity, log peak
and sorted order. The predictor uses only input and final output features during search.
The neural variant has one hidden layer of 64 tanh units. Each partial program
gets a soft distance penalty to its nearest predicted checkpoint. This leaves exact
acceptance intact. Each arm gets up to three search modes of 600,000 steps each,
stopping at the first visible match. Worker times sum across processes and include
prediction, native invocation and answer checking. Shared fitting took 2.65 seconds.
Timings are indicative and depend on processor load.

| Average absolute error | Step 5 | Step 10 | Step 15 | Step 20 |
|---|---:|---:|---:|---:|
| Constant target | .2723 | .3121 | .3057 | .3127 |
| Linear | .2658 | .3004 | .2825 | .2620 |
| Hard-example weighting | .2683 | .3038 | .2883 | .2709 |
| Neural | .2681 | .2998 | .2811 | .2627 |

The predictors improved the averages, yet many incompatible lists share these
properties. The earlier [teacher experiment](landmarks.md) supplied *exact lists*
and got 49/150 on a separate draw. Its score is neither paired with this study
nor an estimate of autonomous performance. The neural variant was added after the
initial six-arm comparison. Treat all comparisons here as exploratory.

## Can one more example resolve ambiguity?

[Query, intervention and rewrite results](../runs/investigation/interventions.json) ·
[Experiment code](../axiom_loop/investigation/interventions.py)

We generated 100 pairs of different programs per study. Each pair agrees on its
five examples and disagrees somewhere else. Either program can be the truth,
giving 200 paired cases per study. The solver independently enumerates the whole
bounded grammar and retains every visible match. It has no access to the planted
pair. The first matching candidate in enumeration order wins ties.

| Candidate grammar | No question | One random label | One chosen label | Gains / losses vs random |
|---|---:|---:|---:|---:|
| 600 programs up to length 2 | 66 | 165 | 193 | 32 / 4 |
| 14,424 programs up to length 3 | 59 | 148 | 178 | 37 / 7 |

All scores require matching 64 fresh outputs. Each question uses the same pool
of up to 64 valid inputs. The chosen input minimizes the largest group that
could remain after an answer. The simulated teacher runs the true program once.
These are constructed ambiguity tests with the answer inside the grammar.
No teacher is available in normal five-example evaluation. The two worlds in
a pair share inputs and should not be treated as independent observations.

### Predicting the effect of one change

At each of four depths we changed one operation per long program and kept the suffix.
We measured immediate and final effects on five original hidden inputs. Of 2,400
comparisons, 2,094 changed immediately and 1,758 changed the final output.
The remaining suffix erased 336 differences. A separate linear model learned from
practice traces, using the two intermediate lists' properties, equality and counts
of the remaining operations. It never uses the executed suffix as a feature.

| Edit depth | Immediate changes | Final changes | Brier error, immediate rule → predictor | Missed effects at 0.5 |
|---|---:|---:|---:|---:|
| 5 | 583 | 454 | .215 → .167 | 4 |
| 10 | 545 | 452 | .155 → .129 | 0 |
| 15 | 509 | 447 | .103 → .086 | 0 |
| 20 | 457 | 405 | .087 → .078 | 0 |

Lower Brier error means better squared probability error. Use such predictions
for ranking only. Four real effects would be discarded at the decision threshold.
This task assumes a known suffix, which the synthesizer generally lacks.

### Compressing exact mathematical expressions

We enumerated 2,559 valid MAG-GRAV expression trees through seven nodes,
with commutative duplicates pruned. Two exact rational evaluations group
candidates cheaply. Polynomial cross multiplication rejected 1,542 attempted
matches inside the groups. We retained the first shortest representative
of each of 360 classes and independently rechecked every shortening with SymPy.
The 1,825 shortened trees saved 5,950 nodes in total. This measures expression
size. Execution speed and general program superoptimization remain open.

After compression 1,914 source trees fit APEDP's five-node template limit,
including 1,713 that previously exceeded it. For each translation we fixed
constants to one and compared the local evaluator with the original rational
expression at nine positive points. Many trees share one template. This checks
translation semantics only. It establishes no increase in real APEDP discoveries.

## What can the neural memory remember?

[Raw recall trials](../runs/investigation/recall.json) ·
[Correction and gate trials](../runs/investigation/safeguards.json) ·
[Writer](../axiom_loop/investigation/recall.py) ·
[Independent edit checker](../axiom_loop/investigation/safeguards.py)

A frozen, randomly initialized, one-layer NeoX encodes a domain token and a
character into a 64-dimensional query. A writer learns to associate each
query with a newly assigned operation token. We trained on 47 characters for
320 batches with 4, 8 or 12 writes, using the NNPS token family. Evaluation
uses 48 other characters and fresh random associations. Each load has three
seeds of 64 episodes. The results below use 24 writes per episode, twice the
maximum training load. They count 4,608 known-key queries per row. Episodes
share a small alphabet. Real code, language understanding and task accuracy
are outside this test.

| Allowed tokens | Empty | Fixed update | Learned | Protect first half | Replay labels | Replay own predictions | Exact table |
|---|---:|---:|---:|---:|---:|---:|---:|
| NNPS (24) | 192 | 3,732 | 4,400 | 4,568 | 4,549 | 4,525 | 4,608 |
| MAG (6) | 722 | 3,642 | 3,577 | 4,106 | 4,007 | 3,594 | 4,608 |
| APEDP (14) | 331 | 3,618 | 3,628 | 4,112 | 4,006 | 3,702 | 4,608 |

A normalized address comes from a 64-to-128 projection and GELU. At each write
the learned network uses the query, desired token vector and current response
to generate a gated rank-one change to a 128-by-64 matrix. It uses no gradients
during evaluation. The read adds the response to the query, applies RMS scaling
and feeds a continuous vector to the frozen decoder as a single input.
The backbone stayed bitwise unchanged. The adjustable matrix occupies 32 KiB,
the optional covariance sketch 64 KiB, and a 12-address protection basis 6 KiB.
A dense reference storing 24 FP32 keys and int64 labels needs 6,336 bytes
before indexing overhead. The neural memory has no demonstrated cost advantage.
Recorded method times exclude gate computation and table lookup. Replay methods
use 12 extra writes. Protection uses a QR factorization and no extra labels.

[Fast Weight External Memory](https://arxiv.org/abs/2612.27029) motivates this
prototype. The paper addresses evicted context in pretrained language models.
Our test supplies explicit labels, changes only the second matrix and decodes
an isolated vector. Streaming context eviction, a learned two-matrix programmer
and gated generation in a pretrained model remain open.

### Unknown keys and corrections

The learned gate admitted 4,328 of 4,608 absent keys while accepting every known
one at load 24. A second run on fresh episode seeds compared the following rules.
Each cell shows accepted known / accepted absent, out of 4,608 each.
Noise is additive Gaussian noise on the normalized query, with the same draw
rescaled across noise levels.

| Rule | Clean | Noise SD .05 | Noise SD .20 |
|---|---:|---:|---:|
| Learned sketch, threshold .5 | 4,608 / 4,340 | 4,608 / 4,336 | 4,608 / 4,313 |
| Projection into stored span, squared norm ≥ .9999 | 4,608 / 0 | 0 / 0 | 0 / 0 |
| Nearest stored key, cosine ≥ .90 | 4,608 / 0 | 4,608 / 0 | 4,608 / 0 |

Nearest-key retrieval returned every correct label in these probes. It stores
the full keys. The small, well-separated alphabet and Gaussian perturbations
make this easier than real near-duplicate prompts. Thresholds need fresh validation
on confusable keys. These are admission decisions measured outside generation.

**Changing the project exposed a failure.** We repeated the stored character
IDs with only the domain token changed, using the same 192 episode assignments.
Every query should be rejected from the NNPS store because it refers to a
different project. This follow-up was designed after observing the clean result.

| Wrong project | Learned gate accepted | Nearest key accepted | Span rule accepted |
|---|---:|---:|---:|
| MAG-GRAV | 4,608 / 4,608 | 3,185 / 4,608 | 0 / 4,608 |
| APEDP | 4,608 / 4,608 | 4,608 / 4,608 | 0 / 4,608 |

A pooled cosine index would admit 7,793 of 9,216 wrong-project requests.
Route by trusted project identifier before any similarity lookup. Sharing the
writer across projects does not require sharing their stored facts. These
are prototype admission errors. The served system did not process these requests.

We then changed the requested label of the first key in each of 192 episodes.
Before editing, 186 of those keys and 4,382 of the other 4,416 keys were correct.

| Write policy | Correct new labels | Other predictions changed | Previously correct answers lost |
|---|---:|---:|---:|
| Unrestricted | 192 | 12 | 8 |
| Keep the edited key locked with the first half | 0 | 0 | 0 |
| Protect all other keys | 192 | 0 | 0 |

Selective protection removes the update component aligned with the other 23
addresses. It requires the surviving keys and enough free directions. It can fail
when addresses collide or saturate the space. The double-precision NumPy checker
replayed all 576 attempted edits from trusted inputs and checked protected
responses. Maximum element error was below 0.000016. This verifies update arithmetic.
Label truth and provenance need separate checks. An incorrect new label can pass.

## Decisions for every research track

The linked papers give research context. Each observation is from this repository's
bounded experiment. The last column names the remaining test or limit.

| ID | Question | Observation | Decision |
|---|---|---|---|
| R1 | External neural memory | Exact lookup beat all neural conditions for exact keys. | Retain lookup. Test compression at equal memory cost. |
| R2 | Autonomous decomposition | Predicting properties at fixed boundaries gave 1/120 strict passes. | Generate multiple executable list candidates and learn the boundaries. |
| R3 | Intermediate states | Both predictors improved error at all four depths. | Measure exact reachable lists and prefix survival. |
| R4 | Bidirectional reasoning | Reverse joins increased visible matches from 13 to 26. | Retain joins. They produced no additional strict pass. |
| R5 | Counterexamples | Chosen labels gained 28 and 30 passes over random labels on separate short-program trials. | Use only with a real source of answers. |
| R6 | Continual learning | Replaying early labels cut losses on initially correct NNPS keys from 159 to zero. | Compare retention across much longer streams at equal writes. |
| R7 | Neural-symbolic search | Neural ranking changed 19 returned answers including abstentions. Strict success stayed flat. | Trace where a valid prefix first drops from the beam. |
| R8 | Algorithm discovery | Bounded enumeration found 1,825 shorter equivalent formulas. | Benchmark execution time and compare with existing rewrites. General algorithm discovery is open. |
| R9 | Mathematical representation | 2,559 syntax trees reduced to 360 rational classes. | Use semantic classes for diversity within this grammar. |
| R10 | Curriculum generation | Reweighting the harder half of training rows did worse on checkpoint error than plain ridge. | This is a one-round proxy. Try a curriculum based on failed prefixes. |
| R11 | Predictive world models | A suffix-effect predictor improved Brier error at all depths and missed four effects. | Keep ranking advisory. General reachability remains open. |
| R12 | Meta-learning | Episodic training reached 768/768 at four writes, 2,279/2,304 at twelve and 4,400/4,608 at 24. | Compare adaptation against retraining on whole unseen task families. |
| R13 | Architecture discovery | A width rule chose 256 on 16 tasks and 768 on 104. It saved about 4% of steps vs plain search but took longer. | Drop this heuristic. Learned architecture search remains open. |
| R14 | Causal reasoning | 336 intermediate changes vanished downstream under controlled instruction edits. | Track effects to the end of execution. This is limited to the list simulator. |
| R15 | Independent verification | Four of five original hidden passes failed extra checks. SymPy agreed on every shortening. | Keep fresh checks and exact proofs where available. |
| R16 | Cross-project transfer | Compression brought 1,713 additional MAG trees inside APEDP's syntax limit. | Compare against local templates under the actual project judge. |
| R17 | [Residual memory](https://arxiv.org/abs/2612.27029) | The residual read with learned writes scored 4,400 vs 192 for empty state. | Isolate the skip connection in a future ablation. |
| R18 | [Learned fast-weight programmer](https://proceedings.mlr.press/v139/schlag21a.html) | The learned update gained 668 NNPS hits over the fixed update. | Test multiple trained writers and both matrices. |
| R19 | Inference-time modification | New episode labels were written without gradients or backbone changes. | Keep state per episode. Test eviction on real streams. |
| R20 | [Neural read gate](https://arxiv.org/abs/2409.15515) | The learned gate accepted 93.9% of absent keys at load 24. | Reject this routing rule. |
| R21 | [Continuous activation injection](https://arxiv.org/abs/2308.10248) | A continuous memory vector produced decodable single-token predictions. | Test multi-token context and actual generated answers. |
| R22 | [RMS normalization](https://arxiv.org/abs/1910.07467) | Final RMS scaling gained two NNPS hits over the unscaled variant. | Small difference. Test scale perturbation over long sequences. |
| R23 | [Weight-space programming](https://arxiv.org/abs/2611.25476) | A rank-one correction changed a requested association in 192/192 free edits. | No demonstration of installing general skills. Keep edits external. |
| R24 | [Interference resistance](https://arxiv.org/abs/2103.09762) | Protected writes gained 168 hits over plain learned updates without extra labels. | Study capacity and address collisions. |
| R25 | [Orthogonal modification](https://proceedings.mlr.press/v108/farajtabar20a.html) | Selective protection kept every other prediction stable. Locking the target blocked every edit. | Exclude the intended target from protection. |
| R26 | [Hyperspherical geometry](https://arxiv.org/abs/2410.01131) | Cosine retrieval beat strict span membership on perturbed keys. | Test densely clustered keys. Full spherical model training remains open. |
| R27 | Token, activation and weight transformations | Token IDs produced queries, writes and continuous reads that decoded back to classes. | Check multi-token reconstruction. The mapping is lossy. |
| R28 | [Self-distillation](https://arxiv.org/abs/2601.19897) | Soft replay scored 4,525 vs 4,549 with true labels at equal extra writes. | Keep verified labels. Persistent consolidation was outside the test. |
| R29 | [Uncertainty detection](https://proceedings.mlr.press/v70/guo17a.html) | Cosine lookup admitted 7,793/9,216 wrong-project requests. | Partition by project before similarity search and calibrate within each partition. |
| R30 | AXIOM-GTC integration | Native and Torch outputs agreed on 4,608 logits from 24 vectors, maximum error 2.39e-7 or less. | Add a direct embedding interface before streaming benchmarks. |
| R31 | Independently verified edits | NumPy reproduced 576 proposed edits. Tests reject stale, malformed, nonfinite and altered states. | Require trusted labels and key provenance separately. |
| R32 | Cross-project neural memory | With no retraining, learned writes trailed fixed writes by 65 on MAG and gained 10 on APEDP. Protection helped both. | Token recall gives mixed evidence. Test real project tasks with independent judges. |

## Reproduce the study

Use Python 3.12, CPU Torch 2.8.0, [test requirements](../requirements-test.txt)
and the native build dependencies in the [test workflow](../.github/workflows/tests.yml).
The [project script](../scripts/test_projects.sh) pins NNPS, MAG-GRAV, science
and AXIOM-GTC. These instructions assume its default checkout directories.
Each study requires a new output file.

```bash
bash scripts/test_projects.sh
export AXIOM_LOOP_NNPS="$PWD/.test-projects/non-neural-program-search"
export AXIOM_LOOP_MAGGRAV="$PWD/.test-projects/mag-grav"
export AXIOM_GTC_SRC="$PWD/.test-projects/axiom-gtc/src"
export AXIOM_GTC_LIB="$PWD/.test-projects/build/libaxiom_gtc_native.so"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
python -m axiom_loop.investigation.subgoals "$out/subgoals.json"
python -m axiom_loop.investigation.subgoals --audit "$out/subgoals.json"
python -m axiom_loop.investigation.interventions "$out/interventions.json"
python -m axiom_loop.investigation.recall "$out/recall.json"
python -m axiom_loop.investigation.safeguards "$out/safeguards.json"
```

The audit regenerates tasks, refits predictors, checks digests and replays
candidate semantics. Re-run the search to check native counters independently.
Seeds for recall are 1113, 9718 and 4501. The correction study uses 31951,
60533 and 19761. The same trained initialization serves all episodes. The
experiments estimate variation across assignments. Training-seed variation remains unknown.
Timing, binary hashes and floating-point details may vary by machine.

The native check copies 24 read vectors into unused embedding rows of an
isolated NeoX clone and invokes the existing token-ID scorer. It compares all
192 logits per vector with a direct Torch input. It leaves AXIOM-GTC and the
served model untouched. This verifies a numerical interface workaround only.

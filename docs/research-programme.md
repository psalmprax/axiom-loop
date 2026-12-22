# AXIOM-LOOP research programme

**22 December 2026 · First investigation** · [Results and reproduction](landmarks.md) · [Experiment code](../axiom_loop/discovery/landmarks.py)

The immediate question is how to recover a long program from five examples
when many short programs reproduce those examples by accident. A useful
improvement should pass on fresh inputs, work within a measured budget and
preserve existing abilities. A solver may also report that the evidence is
ambiguous.

The [R1–R32 follow-up](investigation.md) extends the original sixteen tracks
with sixteen memory and integration questions. It records the results of
autonomous checkpoint prediction and the limits of the teacher experiment.
The priorities below preserve the original plan.

## Evidence behind the priorities

The [memory study](adviser.md) found that reviewing early practice helped
under a 16-candidate limit. At 64 candidates, the original tree still solved
five more held-out tasks out of 9,000. The 25-operation study was a more
serious warning. On 150 tasks, changing the order of primitive operations
changed the actual returned program on only two tasks across four strategies.

We replayed the original answers with new inputs. The plain solver produced
no answer for 105 tasks. Of the 45 visible matches, 43 failed at least one of
64 additional checks. That includes one of the three original hidden passes.
This distinguishes a search failure from choosing an incorrect rule that
happened to fit the examples. Neither problem is solved by faster recall alone.

## Sixteen research tracks

These IDs refer to this programme. The older [implementation map](discovery.md#implementation-map)
has its own numbering. Each link below is a research lead. Status describes
what AXIOM-LOOP has tested locally. A related publication does not establish
a result in this repository.

| ID | Track and starting paper | Local evidence or first comparison |
|---|---|---|
| R1 | External neural memory · [FWEM](https://arxiv.org/abs/2612.27029) | CPU adaptation tested. Compare a learned writer against exact lookup at matched latency. |
| R2 | Autonomous decomposition · [ExeDec](https://arxiv.org/abs/2307.13883) | Teacher checkpoints tested. Next, infer intermediate lists using visible data only. |
| R3 | Intermediate state prediction · [REGISM](https://arxiv.org/abs/2503.08738) | Teacher targets available for research. Compare predicted states with repeated execution alone. |
| R4 | Bidirectional reasoning · [Alford et al.](https://arxiv.org/abs/2110.11536) | Native inverse joins exist. Measure which reversible suffixes recover correct solutions when the forward search misses. |
| R5 | Counterexample generation · [Socrates](https://doi.org/10.1145/3808279) and [PROSE](https://www.microsoft.com/en-us/research/project/prose-framework/interactivity/) | Random extra outputs tested. Compare disagreement-selected queries with random queries at the same label count. |
| R6 | Continual learning · [Episodic replay](https://arxiv.org/abs/1902.10486) | Early rehearsal tested. Compare first-ten-round and stratified replay using equal numbers of writes. |
| R7 | Neural-symbolic search · [DeepCoder](https://arxiv.org/abs/1611.01989) and [CrossBeam](https://arxiv.org/abs/2203.10452) | Primitive ordering tested. Rank partial executions at every depth and charge inference time. |
| R8 | Algorithm discovery · [Learning to superoptimize programs](https://arxiv.org/abs/1611.01787) | Compare discovered replacements with existing macros on both correctness and measured execution cost. |
| R9 | Mathematical representation · [egg](https://arxiv.org/abs/2004.03082) | Extend existing exact rewrites to discover smaller equivalent forms. Replay proofs under the original arithmetic semantics. |
| R10 | Curriculum generation · [Teacher–student curriculum learning](https://arxiv.org/abs/1707.00183) | Compare the existing miss-based sampler with one targeting the first failed subgoal. Test on a fixed distribution. |
| R11 | Predictive world models · [MuZero](https://arxiv.org/abs/1911.08265) | Predict the chance that a state can reach the target. Compare with exact execution and measure false rejections separately. |
| R12 | Meta-learning · [MAML](https://proceedings.mlr.press/v70/finn17a) | Hold out entire task families and measure adaptation after a fixed number of demonstrations against retraining. |
| R13 | Architecture discovery · [Neural architecture search](https://arxiv.org/abs/1611.01578) | Compare learned choices of search width, retrieval and depth with fixed configurations, charging tuning cost. |
| R14 | Causal reasoning · [Intervention-based evaluation](https://arxiv.org/abs/2301.05169) | Intervene on one operation in generated training traces. Test predicted effects on new inputs and keep the simulator outside prediction. |
| R15 | Independent verification · [Counterexample-guided neural synthesis](https://arxiv.org/abs/2001.09245) | Double execution and 69 hidden tests implemented for the pilot. Next, certify restricted rewrite families and generate concrete counterexamples for failures. |
| R16 | Cross-project transfer · [DreamCoder](https://arxiv.org/abs/2006.08381) | Compare shared and domain-specific search policies across NNPS, MAG-GRAV and APEDP. Keep domain judges separate and report negative transfer. |

## How to run the research

1. **Start with a failure.** Record the smallest reproducible case, its input distribution, the current solver, and which extra information a proposed method would require.
2. **Search beyond the current approach.** Read the original method, a simpler comparison and contradictory evidence. Record what was actually tested in the paper. For example, ExeDec predicts subgoals, while REGISM asks how much repeated execution alone explains.
3. **Write a falsifiable prediction.** Set the primary metric, resource cap, training split, evaluation seeds and stop condition before running. Keep exploration results separate from confirmation on fresh data.
4. **Compare on identical cases.** Freeze answers before hidden scoring. Charge model calls, native steps, teacher queries and time separately. Record memory use, gains, losses and failures to return an answer.
5. **Reproduce and challenge the result.** Rebuild the cases, verify answers independently and test retention. A finite sample establishes performance under those checks. Equivalent behavior on every possible input requires a separate proof.
6. **Decide.** Continue, revise or retire the hypothesis. Use the existing promotion gate for any proposed default change. Keep the tests and negative results available to later work.

## First decision and next experiment

Prioritize R2, R3 and R15 together. The [first trial](landmarks.md) provided
true intermediate values to establish whether better subgoals could help.
The next experiment must earn those values without seeing the source program.

* Generate training traces on disjoint source sequences. Retain the intermediate
  lists at steps 5, 10, 15 and 20 as training targets only.
* Compare direct search, an execution-only control and a predictor that ranks
  reachable intermediate states. Keep an unrestricted fallback when a predicted
  subgoal is wrong. Use the same search budget and separately time prediction.
* Test on three **new** seeds. Compare paired strict successes, per-seed
  regressions, time and retained short-program accuracy. If the learned model
  cannot beat the execution-only control, investigate where it drops the correct
  path before expanding the model.
* When an actual teacher is available, run R5 separately. The existing
  [distinguishing-input code](../axiom_loop/discovery/adversary.py) needs
  competing hypotheses. Building that candidate set is part of the cost.
  Without a teacher, disagreement can flag uncertainty but cannot reveal
  the correct output.

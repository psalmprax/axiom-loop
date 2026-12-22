# Do intermediate results help recover long programs?

**22 December 2026** · [Research programme](research-programme.md) · [Recorded answers](../runs/discovery/landmarks.json) · [Experiment](../axiom_loop/discovery/landmarks.py)

On 150 fresh list problems, the solver passed all 69 hidden checks on **49
tasks with four teacher-provided checkpoints**, **two with 20 extra final
examples** and **zero with the original five examples alone**. The checkpoints
exposed correct intermediate lists for the five visible inputs. The research
question is now whether the solver can infer useful intermediate results on its
own. The experiment leaves normal inference and promotion decisions unchanged.

For example, consider the fifth task from seed 842617 (zero-based row 104).
Both solvers matched all five visible examples. On the new input
`[-5, -6, 0, -8, 9, 4]`, the original program returned `[-24, -6]`. The
checkpoint-assisted program returned the expected `[-18]` and passed all
69 hidden checks.

## Why study intermediate results?

Imagine showing a student five puzzles with their answers. A sixth completed
puzzle might help. Another option is to show a few lines of working from each
of the original five puzzles. The two kinds of help contain different
information even if the teacher writes down the same number of lists.

[ExeDec](https://arxiv.org/abs/2307.13883) predicts execution subgoals and
synthesizes smaller programs. [REGISM](https://arxiv.org/abs/2503.08738)
examines the contribution of iterative execution without a dedicated
decomposition model. We first tested a simpler question. If a teacher supplies
the intermediate results exactly, can the existing search use them?

## Recheck of the earlier evidence

The [adviser trial](adviser.md) produced 45 plain answers on 150 tasks.
We regenerated each task from the three archived seeds and checked its
digest. Of those answers, 26 failed on the first new input, 38 within five,
41 within 16 and 43 within 64. One of the three original hidden passes failed
the additional tests. The other 105 tasks had no answer to test. Changing the
adviser changed the returned program on only two of the 150 tasks.

## Fresh paired trial

The study draws 50 synthetic tasks per seed using the original 25-operation
generator. All source sequences and visible tasks differ from the earlier
150. The generator can produce a long program with a much shorter equivalent.
The solver receives five example input and output lists. Each row below uses
the same 150 tasks and the same maximum native search steps.

| Search condition | Additional information | Fits supplied examples | Passes original 5 hidden | Passes all 69 hidden |
|---|---|---:|---:|---:|
| Original solver | None | 38 | 3 | 0 |
| Reject conflicting states | None | 38 | 3 | 0 |
| Five extra examples | 5 final lists | 7 | 4 | 1 |
| One checkpoint | 5 lists at step 12 | 70 | 25 | 9 |
| Twenty extra examples | 20 final lists | 4 | 4 | 2 |
| Four checkpoints | 5 lists each at steps 5, 10, 15 and 20 | 138 | 87 | 49 |

| Seed | Original | Conflict rule | Extra 5 | One checkpoint | Extra 20 | Four checkpoints |
|---|---:|---:|---:|---:|---:|---:|
| 371487 | 0 | 0 | 0 | 5 | 0 | 19 |
| 596013 | 0 | 0 | 1 | 3 | 2 | 16 |
| 842617 | 0 | 0 | 0 | 1 | 0 | 14 |

Each seed entry counts strict successes out of 50. The four-checkpoint
condition led on all three seeds. Even here 89 of 138 visible matches
failed the strict check. Across those 89 failures the first difference from
the source on hidden inputs appeared in part 1, 2, 3, 4 or 5 on 11, 24, 19,
23 and 12 tasks respectively. Six of the 49 strict successes also differed at
an earlier stage. A correct final answer can come from different internal
steps. Future predicted subgoals should guide search and leave alternatives open.

### Controls and limitations

* **No teacher.** A deterministic suffix cannot transform identical intermediate
  lists into different final outputs. The optional conflict rule discards
  those paths after full list comparisons. It reduced counted steps from
  219,292,523 to 217,107,606 without improving accuracy. It was added after the
  initial pilot. Rerunning the other five conditions reproduced their 750
  answers and work counts exactly.
* **Extra outputs.** The extra examples are random. They constrain acceptance.
  The native beam still scores the original five inputs. An approach that
  selects informative queries or uses every new row for ranking could do better.
* **Checkpoint supervision.** The teacher executes prefixes on the original
  visible inputs. Workers get the resulting lists and part length limits,
  never the source instructions. The solver searches two or five independent
  parts and concatenates them. Identical input and output batches allow an empty
  part. A wrong earlier choice cannot trigger a retry after hidden evaluation.
* **Cost.** Each condition has up to three search modes with 600,000 steps
  each, divided equally among parts. The cap excludes teacher work, repeated
  setup, candidate validation and audit. Counts cannot establish an elapsed
  time speedup. Checkpoints change both the information and the shape of the
  search, so the trial cannot isolate the effect of splitting alone.
* **Evaluation.** Workers receive only the specification for their condition.
  All answers are frozen before scoring. The evaluator checks the parts and
  their composition in the project DSL and the independent Python interpreter.
  The original five hidden cases and 64 fresh cases determine the strict score.
  The 20 teaching probes are disjoint from all evaluation inputs per task.
  Passing finite checks provides evidence on this distribution, with no
  guarantee of equivalence for all inputs.

## Reproduction

Use the repository's pinned test environment and C++17 compiler. The test
script prepares the default project checkouts. The second command selects
the NNPS checkout for later commands in the same shell.

```bash
bash scripts/test_projects.sh --memory
export AXIOM_LOOP_NNPS="$PWD/.test-projects/non-neural-program-search"
python -m axiom_loop.discovery.landmarks runs/discovery/landmarks.json --audit
mkdir -p local-study
python -m axiom_loop.discovery.landmarks local-study/research-repeat.json --workers 6
cmp runs/discovery/landmarks.json local-study/research-repeat.json
```

The audit reconstructs tasks, replays recorded answers, checks bounds and
recomputes summaries. The full rerun also reproduces search decisions,
failed searches and step counts. The trial requires a fresh destination.

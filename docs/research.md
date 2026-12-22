# Continuing a verified memory model

The optional controller starts from a completed memory run. It writes its own model,
training history, evidence and decision for each seed. The source ledger, promoted
model, default solver and original grammar stay unchanged.

## Measurements

Ten continuations each made 100 small updates from the same promoted snapshot,
`g16-c0` from seed 17. Each continuation used two fresh tasks per domain per update
and attempted one self-generated practice problem per domain. These updates are
smaller than a generation of the original self-rewriting loop. Each seed then used
480 separate tasks for a cost decision and 1,000 final tasks for measurement.

| Final measurement | Parent | Controller |
|---|---:|---:|
| NNPS hidden checks | 3,966 / 5,000 | 4,585 / 5,000 |
| MAG hidden checks | 4,590 / 5,000 | 4,993 / 5,000 |
| Combined hidden accuracy | 85.56% | 95.78% |
| Accepted by visible judges | 8,671 | 9,672 |
| Normalized search cost per 800 tasks | 147.61 | 58.93 |

Every continuation improved on its own paired final tasks. Accuracy ranged from
94.7% to 96.7%. The controller fixed 1,065 previously missed cases and regressed on
43. All ten passed the cost gate. Passing it gives no statistical guarantee for
hidden accuracy. The controller had 94 visible successes that failed hidden checks.

### How much did the updates add?

The table compares the controller with its generation-16 parent, which has neither
the inverse search nor the equation catalogue. A second control isolates the 100
updates. It scores the same 10,000 final tasks with the controller as initialized
in `train.train`, before its first update, with the same anchor shuffle, 400
initial training steps, width, schedules, archive and seeds.

| Metric | At initialization | After 100 updates |
|---|---:|---:|
| NNPS hidden checks | 4,576 | 4,585 |
| MAG hidden checks | 4,993 | 4,993 |
| Combined hidden accuracy | 95.69% | 95.78% |
| Normalized search cost per 800 tasks | 65.51 | 58.93 |

The updates recovered 43 correct answers and lost 34. Five seeds improved, three
tied and two declined. Nearly all of the gain over the parent therefore comes
from the added search and catalogue, not from the continued training. These
figures are taken from the description of pull request #1. Their raw scores are
not in this repository, so the published audit does not cover them.

Each task contributes cost divided by its budget plus one, with a failure scoring
one full unit. To report per 800, multiply the mean by 800. The 60.08% reduction
uses fixed charges for strategy setup, proposal steps and judge calls. It excludes
training, index construction and independent audit. The inverse strategy inspects
one visible input/output pair directly. The parent ranks from compressed features.
This comparison measures the combined system change. It cannot establish a wall-clock
speedup or isolate learning from changes in search and information access.

Task keys are unique across the reserved splits. They do not imply unique programs
or laws. A scale change can create a new MAG task. Among final examples, 4,430 NNPS
and 3,980 MAG prompts occurred in the corresponding model's anchor or recent memory.
On the remaining prompts, 477/570 NNPS and 1,018/1,020 MAG answers passed hidden checks.
NNPS checks unseen inputs. MAG checks whether the proposed law is proportional to
the planted law by symbolic cancellation.

The earlier experimental version reached 91.28% versus 86.28% on a different
10,000-task set. That result motivated inverse search. The final campaign excluded
those tasks and the earlier practice keys. The old 800-task comparison is also a
different sample. Use the paired parent in the table for the gain.

### Which components helped?

Each intervention reran the first 50 final tasks per domain per seed. The same 1,000
tasks had 956 correct with all routes. The control in each ablation is the complete
controller. Its challenger has one route or feature disabled.

| Disabled feature | Correct | Change |
|---|---:|---:|
| Direct memory lookup | 955 | −1 |
| Failure penalties and repair | 956 | 0 |
| Direct fragment composition | 955 | −1 |
| Adaptive scheduling | 958 | +2 |
| Neural ranking | 955 | −1 |
| Symbolic MAG search | 903 | −53 |
| Inverse NNPS search | 905 | −51 |

These are descriptive interventions. They share training, archives and the compiled
program bank. Disabling inverse search restores the original stage quotas. Disabling
adaptive routing helped slightly on this subset. Neural ranking had a small marginal
gain here and increased modeled cost. No claim that every route is beneficial follows.

### Distribution shift

Seed 0 was probed on 20 generated problems per size, using uniform primitive draws
or split trees and the same inference budgets. Planted length need not be minimal.

| Probe | Controller hidden passes | Separate law evolution |
|---|---:|---:|
| 10 operations | 1/20 | — |
| 25 operations | 0/20 | — |
| 15 nodes | 9/20 | 11/20 |
| 31 nodes | 1/20 | 1/20 |

These are diagnostic tasks. The evolution path has its own search limits and uses a
single held-out verdict per frozen law. Stress tasks use a fixed generator seed and
may repeat across experiments. Transfer from MAG to APEDP yielded 2/8 correct against
0/8 with uniform proposals. APEDP warned that its sealed governance manifest covers a
different canonical specification. Treat transfer as exploratory. All evidence here
comes from synthetic tasks. No real-world physical discovery is implied.

[Per-seed results and decisions](../runs/research-g16/summary.json) ·
[Protocol hashes](../runs/research-g16/protocol.json) ·
[Stress and transfer records](../runs/research-g16/stress.json)

## Run it

Use Linux with Python 3.12 and the [memory setup](../README.md#try-the-memory-model).
Keep the two project environment variables exported. The recorded experiment used
NumPy 2.3.5. Run from the repository root in Bash.

### Use the trained models

If you have the companion archive `axiom-loop-g16-10x100.zip`, extract it here.
Its SHA-256 is `e405ff1d304fb77321d27dde92fd90e9cb63c07330b03bec6fe8a250b4ab1b01`.
It contains the parent checkpoint, data, reference predictions, ten trained models
and raw results. No training is required.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
paths=(g16/parent g16/data g16/refs g16/out)
python -m axiom_loop.research_audit "${paths[@]}"
python -m axiom_loop.research.run report "${paths[@]}"
echo '{"ins":[[3,1,3],[2,5,-1,0],[4,4,0,1]],"outs":[[3,1,3],[0,-1,5,2],[1,0,4,4]]}' |
  python -m axiom_loop.research.run solve "${paths[@]}" --seed 0 --domain nnps
```

The example returns `rev`. Use `--domain mag` with the original solver's interval
format. The controller refuses an uncertified candidate. Its output means that the
supplied observations pass both checks. Other answers may fit the same observations.

### Train new continuations

Start with a completed memory run containing a promotion. Use new paths for every
campaign. The example assumes a new parent from the README and no prior research
attempts against that parent.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
paths=(runs/demo local-study/data local-study/refs local-study/out)
python -m axiom_loop.research.cohort "${paths[@]:0:2}" --seeds 10 --generations 100 --tests 500 --gate 240
python -m axiom_loop.research.reference "${paths[@]:0:3}" --workers 4
python -m axiom_loop.research.run init "${paths[@]}" --ablate 50
python -m axiom_loop.research.run work "${paths[@]}" --workers 5
python -m axiom_loop.research.run report "${paths[@]}"
python -m axiom_loop.research_audit "${paths[@]}"
python -m axiom_loop.research.run stress "${paths[@]}" --seed 0
```

For the optional transfer probe add `--transfer 8` to the last command, install the
full test dependencies and export `AXIOM_LOOP_APEDP` pointing to the science checkout
pinned in [the test script](../scripts/test_projects.sh). For a planned 100,000-task
evaluation use 50 seeds and 1,000 final tests per domain per seed. This larger
configuration has not been validated.

**Repeat campaigns require explicit accounting.** The parent ledger supplies its
previous certificate count. Add `--spent N` to cohort creation for all subsequent
attempts already allocated against the same parent. Supply previous
`--exclude path/to/reserved.json` files and prior practice keys as additional
`--exclude` JSON objects mapping each domain to a list of keys. The ten recorded
decisions used indices 22 through 31. There is no global registry across directories.
Avoid launching overlapping campaigns with the same parent and attempt numbers.

For shared storage, run initialization once and split `work` using `--seeds 0 1 2`
and complementary seed lists. All workers need the same checkouts and a filesystem
with working POSIX advisory locks and atomic rename. Five processes were exercised
on one host. Completed seeds are checked and skipped. A frozen seed can start
evaluation. A partial training or decision log stops the worker to prevent a silent
retry. Preserve partial records and account for spent attempts before starting over.

## What changes during learning

| Work | Implementation and scope |
|---|---|
| R1–R3 | Immutable verified examples, decaying working memory, per-prompt negatives and successful repairs. Consolidation runs every five updates. |
| R4–R6 | Nearest examples, a position network, reusable fragments, inverse search and a bottom-up rational catalogue compete for a task budget. |
| R7–R8 | Practice difficulty adapts to recent success. Search order and quotas evolve from development traces and must improve on the other half of development. |
| R9 | Translate verified rational fragments into APEDP templates, fit constants and compare against a uniform proposal control. |
| R10–R11 | Mix anchor examples with new cases. Roll back excessive anchor loss and choose among widths 48, 96 and 160 with a width penalty. The guard cannot prevent all forgetting. |
| R12 | Replay lists with a second implementation of 24 primitives and check rational intervals independently. These checks cover supplied observations only. |
| R13 | Seed-level parallel workers, locks, sealed cohorts, checkpoint hashes and separate evidence ledgers. |
| R14 | A resource-limited Python child evolves only finite schedules over allowed search operations. It receives numerical traces. It cannot express arbitrary source edits or deploy changes. |
| R15 | Evolve bounded law trees against training measurements, then test one frozen hypothesis on held-out measurements. |

The audit checks task separation, stored artifacts, certificates, accepted predictions
and per-arm scores. It does not rerun training or reconstruct timing from scratch.
Local digests detect accidental changes. They are not signatures against a writer who
can replace every file. Keep a trusted copy of the archive and the Git revision.

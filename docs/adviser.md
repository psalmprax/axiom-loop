# External memory for program search

Try `--advice rehearsed` for the NNPS discovery tree at a 16-candidate budget.
The existing order remains the default. The experiment has no promotion rights.

## What changed

The campaign's checkpoint ledger supplies the episodes. Each practice problem
has 15 visible input/output features, a demonstrated procedure and a list of
attempted candidates from the final tree. Replay checks the campaign and
regenerates practice problems from the recorded seeds. It checks the feature
and procedure pairs and problem keys before writing memory. Validation keys
are excluded from new draws. No hidden outcomes are written.

* **plain** keeps the tree's order.
* **lookup** counts successes and attempts per candidate at an exact feature
  signature. It scores a candidate as `hits / (attempts + 2)`.
* **fast** uses a fixed random input projection with 1,024 units. The 24 most
  active units address a mutable output matrix. Each practice episode applies
  a normalized delta rule to the addressed weights. The first matching candidate
  gets a target of one and failed attempts get zero. Untested programs receive
  no update. A second set of outputs predicts the demonstration's first operation.
* **rehearsed** copies the final neural weights and applies the first ten
  rounds of updates once more. This adds 1,280 writes in the reported run.
  Only training events are replayed.

All three advisers add a small prior of 0.15 divided by the original one-based rank.
The orders for known practice signatures are precomputed after the last write.
Unseen signatures can activate overlapping units in the neural model.
The program library, composition graph and exact verifiers remain authoritative.
A candidate must pass both the pinned DSL and independent replay.
In hierarchical mode the second output only reorders the 24 primitive
expansions throughout the search. Macro definitions, budgets and proof checks stay fixed.

This is a small CPU experiment inspired by [Fast Weight External Memory](https://arxiv.org/abs/2612.27029).
It uses an explicit update rule and synthetic list programs. The paper's transformer,
learned writer and read controller are outside this experiment. Weights update during
practice replay and freeze for inference. Repeating the same campaign reconstructs
the same memory. New learning requires additional practice.

## Paired results

Three test seeds share one verified 100-round campaign. Each seed contributes
3,000 fresh short tasks from the training distribution, 3,000 whose source
sequences were reserved before training and 50 fresh 25-operation problems.
Different source sequences can still implement the same function.
Each entry counts answers that passed five additional hidden examples.

| Task and candidate cap | Plain | Lookup | Fast | Rehearsed |
|---|---:|---:|---:|---:|
| Fresh inputs, 16 | 5,932 / 9,000 | **6,624 / 9,000** | 6,575 / 9,000 | 6,499 / 9,000 |
| Held-out sequences, 16 | 5,654 / 9,000 | 6,012 / 9,000 | 6,070 / 9,000 | **6,081 / 9,000** |
| Fresh inputs, 64 | 6,972 / 9,000 | 6,964 / 9,000 | **6,974 / 9,000** | 6,954 / 9,000 |
| Held-out sequences, 64 | **6,438 / 9,000** | 6,380 / 9,000 | 6,433 / 9,000 | 6,433 / 9,000 |
| 25 operations, native search | 3 / 150 | 3 / 150 | 3 / 150 | 3 / 150 |

At 16 attempts, rehearsed memory gained 492 held-out answers and lost 65 relative
to plain search. It used 57,461 attempts against 74,623. At 64 it used 176,180
against 208,260, with 11 wins and 16 losses. A different first match can
fail on hidden inputs even when it fits all visible examples. The long test
used up to three search modes of 600,000 steps each, without a prior solution
or teaching oracle. All four orders found 45 visible matches, only three of
which generalized. This is a separate draw from the original hard benchmark.

### Retention and replication

We added rehearsal after observing forgetting on the first two draws. We then
reran them and introduced a third seed (2304523). On that fresh draw alone
the held-out scores at 16 were 1,910 plain, 2,017 lookup, 2,030 fast and
2,022 rehearsed out of 3,000. The small aggregate difference between the
two neural methods needs more evidence.

For each demonstration in the first ten rounds, we tried a fresh set of
inputs and skipped invalid or duplicate tasks. We held the final tree fixed
and compared 10 versus 100 rounds of memory writes. The rehearsed variant
also reviews the first ten rounds at each checkpoint. At 16 attempts across
3,783 cases, fast memory went from 3,038 to 2,781 correct, losing 348 earlier
successes and gaining 91. Rehearsal went from 3,034 to 3,080, losing 28 and
gaining 74. These sources were deliberately familiar. This measures interference
in the adviser, separately from performance on unseen programs.

### Cost and interpretation

The 16-candidate scores truncate the recorded first match of the 64-candidate
search. No solver retries after a hidden failure. Timings cover full searches
with rotating evaluation order. They exclude setup, task generation and hidden
scoring. Long timings sum worker intervals. Candidate budgets are identical,
elapsed time can vary. The projection and output weights occupy 12,316,672 bytes.
The rehearsal copy adds 12,140,544 bytes. The exact table, precomputed
rankings, library and Python overhead are additional. Restoring all modes
took 6.5–7.1 seconds here. The three trials ran concurrently, so we use
attempt counts for work comparisons.
A single CLI call pays the cost of restoring the campaign. For batches, reuse
the returned model from `adviser.restore` as in `advice_trial.short_trial`.

## Reproduce

From the repository root with the pinned test dependencies installed, use
the default test checkout or set AXIOM_LOOP_NNPS to the pinned source.
Use fresh paths for trial outputs.

```bash
bash scripts/test_projects.sh --memory
export AXIOM_LOOP_NNPS="$PWD/.test-projects/non-neural-program-search"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m axiom_loop.discovery.campaign local-study/campaign --rounds 100
python -m axiom_loop.discovery.advice_trial local-study/campaign local-study/first.json --seed 7531609 --workers 2
python -m axiom_loop.discovery.advice_trial local-study/campaign local-study/second.json --seed 9810731 --workers 2
python -m axiom_loop.discovery.advice_trial local-study/campaign local-study/third.json --seed 2304523 --workers 2
python -m axiom_loop.discovery.solve local-study nnps --mode tree --limit 16 --advice rehearsed <<'EOF'
{"ins":[[3,5,1],[1,0,4],[3,8],[-9,0],[1,2]],"outs":[[1,5,3],[4,0,1],[8,3],[0,-9],[2,1]]}
EOF
```

Compare task and prediction digests and the per-mode counts with the
[first trial](../runs/discovery/advice.json),
[replication](../runs/discovery/advice-replication.json) and
[third draw](../runs/discovery/advice-confirmation.json).

# Verified memory search

## What the model learns

The optional `--backend memory` uses only prompt and answer pairs from the same
verified training pool and practice generator as NeoX. Each generation rebuilds a
bounded snapshot from at most 4,096 rows per domain, retaining search examples
ahead of practice. A separate count table learns successful rule continuations
from development examples. There are no generator labels, hidden programs,
hidden laws or cached verdicts in the snapshot.

For each query the model ranks examples by Hamming distance on the 15 NNPS
features or absolute distance on the quantized log-ratios for mag-grav. The
default neighbourhood contains up to 32 rows. An exponentially weighted prefix
table estimates next-token probabilities and backs off to token counts. A
shortlist of up to 96 unique answers starts with neighbours and fills remaining
slots with same-arity substitutions in the first few answers. The normal
grammar search continues after a miss, skipping candidates checked earlier in
this search. Every proposal still needs the project's judge.

The self arm can edit neighbourhood and shortlist sizes on development evidence.
Each model and its rules still face a fresh-task certificate. Human review
checks the snapshot hash, or both the weights and configuration hashes for
new NeoX runs. The operator card fixes the backend for the run.

## CPU experiment

The [plan](../runs/memory-s17/preregistration.json) recorded two self-rewriting
arms with seed 17 and a three-minute promotion deadline. Its generic question
and control list came from the earlier fixed-rule experiment. The recorded
`arms` and `backends` identify the actual comparison. Both arms used the
updated engine. The run did not compare against the original code or isolate
the effect of any single memory feature.

The [primary evaluation](../runs/memory-s17/results.json) used 100 new tasks
from each project. NNPS had 60,000 ticks per task and mag-grav had 120,000.
The table reports cold task caches. Time covers search, excluding training,
task generation, context construction and hidden checks.

| System | NNPS accepted | Mag-grav accepted | Hidden checks passed | Judge calls | Modelled seconds | Wall seconds |
|---|---:|---:|---:|---:|---:|---:|
| Memory | 83 | 96 | 176 | 61,982 | 2.55 | 2.65 |
| NeoX | 55 | 85 | 138 | 193,790 | 7.02 | 5.99 |
| Tuned blind | 48 | 85 | 131 | 212,780 | 7.20 | 3.19 |
| Default blind | 39 | 41 | 78 | 77,811 | 11.93 | 3.18 |

The stopwatch enumerator accepted 68 + 84 answers. Its mag-grav grammar
stops at seven nodes and it uses real deadlines. Its counts are descriptive.
Three NNPS acceptances for memory and two for NeoX failed the additional
hidden I/O examples. Even passing those examples cannot prove a program is
correct on every input. Mag-grav checks symbolic equivalence up to scale.

Memory promoted generations 1, 2 and 3. Their accepted totals were 162, 170
and 179. NeoX promoted generations 1 and 2. Both arms finished a generation
after the deadline, excluded from model selection. No training gene edit won
in this trial. The run does not show that learned rule proposals beat random
ones. On this shared host, timing varied even for repeats of the same model.

### Additional frozen-model checks

The [follow-up](../runs/memory-s17/transfer.json) reuses the same two systems.
It excludes all tasks drawn by either arm, the primary evaluation and previous
follow-up draws. These are additional test seeds, with **one training seed**.

| Test seed | Memory correct / 200 | NeoX correct / 200 | New to memory | Memory correct on new | NeoX correct on same subset |
|---|---:|---:|---:|---:|---:|
| 18 | 169 | 132 | 69 | 49 | 28 |
| 19 | 172 | 132 | 69 | 51 | 31 |
| 20 | 164 | 139 | 72 | 49 | 36 |
| Total | 505 | 403 | 210 | 149 | 95 |

Novelty means absence of the prompt from the promoted memory snapshot. A
different measurement can have the same prompt. A new prompt can describe a
familiar law or program. All tests are synthetic and use the same generator
families. The results do not establish robustness to unrelated data.

## Reproduce

See the [quick start](../README.md) for memory alone. For both loops use
Linux, Python 3.12, Git, CMake, a C++17 compiler and GMP development headers.
The test script fetches four exact revisions into a fresh directory. Set
`AXIOM_TEST_ROOT` to choose another location. Existing environment variables
can instead point to your own checkouts and native build.

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0+cpu
python -m pip install -r requirements-test.txt
bash scripts/test_projects.sh
export AXIOM_LOOP_NNPS="$PWD/.test-projects/non-neural-program-search"
export AXIOM_LOOP_MAGGRAV="$PWD/.test-projects/mag-grav"
export AXIOM_GTC_SRC="$PWD/.test-projects/axiom-gtc/src"
export AXIOM_GTC_LIB="$PWD/.test-projects/build/libaxiom_gtc_native.so"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m axiom_loop.experiment launch runs/comparison --backend memory --arms self,neox --seeds 17 --minutes 3
python -m axiom_loop.experiment final runs/comparison --tests 100
python scripts/report.py runs/comparison
python -m scripts.validate_transfer runs/comparison 17 --tests 18 19 20
```

Choose an unused output path. Training speed can change the number of
generations, selected weights and excluded tasks. The repository records
summaries, task digests and model hashes. Keep your local run directories
for inference and rescoring.

## Use a promoted system

`python -m axiom_loop.solve RUN nnps` reads one JSON object from standard input
with paired integer lists in `ins` and `outs`. It computes the features itself.
Include unsorted lists and duplicates to distinguish simple programs that
agree on sorted examples. The solver uses the latest promoted system, or
uniform search until the first promotion. It leaves the run untouched.

For `python -m axiom_loop.solve RUN mag`, provide `train` and `holdout` arrays
of positive bounds like `["99/100", "101/100"]`. In training, use r values
1, 2, 4 and for each r use s values 1/4, 1/2, 1 in order. For the holdout,
use r values 3, 5 and for each use s values 1/3, 3/4. The fingerprint uses
only training bounds. The judge also requires held-out replay.

## Accounting and restart limits

The engine pays before each expansion, pop, model call and verification.
Replay pays the same ticks even on cache hits. The failure score remains
budget + 1 and `spent` reports actual debits. Memory setup pays 125 ticks,
0.18 per stored row, 8 per neighbour and 3 per shortlist slot. Each prefix
or bag lookup costs 8 ticks. These are estimates. Check local timings with
`python -m scripts.check_memory_cost RUN/models/TAG`.

Uniform and bag expansions now reuse priority calculations within a task.
On this host, `python -m scripts.benchmark_search` with 15 measured repetitions
and a reject-all judge took 5.2–17.7 ms per case versus 53.1–124.5 ms at
`4fc0ba4` (4.2–10.1× paired). These are scheduler measurements. Tick charges
for ordinary search remain unchanged for comparability.

### What a tick buys now

This section describes lineage 1, with which the results on this page were made.
[Lineage 2](lineage2.md) fits the prices again.

A tick is meant to be one microsecond. After the speed-up it no longer is for
every kind of search. `python -m scripts.calibrate` measures the rate on the
current host ([recorded run](../runs/calibration/engine-f0d6584.json), 432
NeoX and blind searches and 48 memory searches at 150,000 ticks):

| Kind of search | Wall seconds | Charged seconds | Ticks per microsecond |
|---|---:|---:|---:|
| Blind, no model | 1.70 | 8.93 | 5.24 |
| NeoX at every step | 14.42 | 14.01 | 0.97 |
| NeoX at the first step | 8.17 | 7.27 | 0.89 |
| NeoX token bag only | 6.18 | 6.44 | 1.04 |
| Memory snapshot | 0.90 | 0.90 | 1.00 |

Blind search is charged about five times its measured time. The others are
within about 10%. A saving in ticks against a blind system, or against the
blind part of a search, is therefore not a saving in time, and a certificate
earned against a blind incumbent can be a loss on the stopwatch. In the seed 17
comparison above, tuned blind search used 3.19 wall seconds against 7.20
charged ones. Memory still finished sooner (2.65 s) and solved more, so that
comparison stands.

The prices live in `engine.py`, `memory.py` and the two project adapters.
Every run pins those files in its ledger, and the research, deep-search and
synthesis studies require the parent run's pins to match the code. Changing a
price therefore starts a new lineage: earlier runs and the studies built on
them keep working only with the code that made them. The prices are unchanged
here for that reason. Until they are refitted:

- `python -m scripts.calibrate --out FILE` reports the rate for each kind of
  search and a nonnegative fit of microseconds per operation.
- `python -m axiom_loop.experiment final` now also reports each system's tick
  rate, the same paired test on wall-clock time (`wall_seconds_saved`,
  `p_wall_lower`) and `ticks_comparable`, which is false when two systems'
  rates differ by more than 1.5×. The stopwatch depends on the host and its
  load. Treat it as a cross-check on the tick result.

Each completed generation seals the pool, used keys and state in the ledger.
Resume refuses changed inputs, mismatched certificate counts or a partial
generation. The ledger is a local integrity check, without an external
trusted anchor. Existing runs pinned to older code must resume with that code.

### After a crash

A run that died inside a generation is closed with a separate tool and then
resumed as usual:

```bash
python -m axiom_loop.recover RUN --by NAME
python -m axiom_loop.rsi --workdir RUN --resume --generations N
```

Starting from the last sealed checkpoint, the tool replays every task draw
the lost generation made or could have made, with the run's own pinned code
and in the same order, including its practice tasks. It compares what the
replay records with what the lost generation recorded and refuses if they
differ. All replayed tasks are then marked as used, so none can be drawn
again. If the generation had opened a certificate attempt without recording a
verdict, that attempt is recorded as `interrupted` and its share of the error
budget is spent. A recorded verdict, a promotion and a system waiting for
sign-off stay as they are. The rest of the generation's learning is dropped,
and training continues from the last sealed child. The new checkpoint is
sealed under a `generation` record with `"test": "abandoned"`, and the next
generation gets the next number.

The tool is not part of the pinned harness and does not change it. It needs
the same verifier and loop code as the run. It refuses a folder with a live
worker, a checkpoint that does not match its seal and a replay that does not
reproduce the record. One case needs a decision: if a generation finished and
wrote its checkpoint but died before the ledger record that seals it, the
files cannot be checked against anything. `--accept-unsealed` seals them as
they are and records who accepted them. A crash while the three checkpoint
files are being replaced leaves a mix that the tool refuses.

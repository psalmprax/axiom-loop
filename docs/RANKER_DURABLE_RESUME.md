# Durable training for the original PyTorch beam ranker

The native guided scorer (`docs/GUIDED_BLIND_DURABLE_RESUME.md`) and GPT-NeoX trainer
(`docs/DURABLE_TRAINING_AND_SEARCH_RESUME.md`) are separate from the PyTorch
beam ranker in `axiom_loop.investigation.ranker`. The latter's historical
time-budgeted study keeps completed phases, but loses work inside a phase when
the process exits. Exact reproducibility cannot use a wall-clock budget because
timing changes the learning-rate schedule and the RL/list alternation.

The new, explicitly opt-in fixed-turn protocol calls the actual shared
list-training, reinforcement and chooser operations. It uses a deterministic
turn-derived learning-rate schedule and alternates list and reward turns in
the RL arm. This is a new research protocol with no equivalence claim to the
historic equal-time trial or its published evidence.

Each complete outer turn is atomically committed in a sealed weights-only
checkpoint, including optimizer and scaler state, sampled-task pool remainder,
local generator and global Torch RNG, curriculum, losses and chooser verdict
log. A whole study manifest pins the schedule, code hashes and CPU runtime.
The checkpoint also pins the initial model and pre-trained parent. All existing
completed stage checkpoints are checked before they can supply a parent or
export an artifact. A deliberate pause raises a distinct exception, and a
complete-study report is not written until all arms and the chooser finish.
Checkpoint files are local trusted data, not proof artifacts; their SHA-256
seal detects accidental corruption, not an attacker who can rewrite and reseal.
The study folder must be fresh or explicitly resumed. Unfinished work within
a turn can be lost, but no committed turn is repeated. Historical legacy
artifacts and timed protocol are not adopted.

Example (same parameters on resume):
```bash
python -m axiom_loop.investigation.ranker_resume /tmp/ranker-study \
   --seeds 1 --pre-turns 4 --post-turns 4 --chooser-turns 4 --stop-after 3
python -m axiom_loop.investigation.ranker_resume /tmp/ranker-study \
   --seeds 1 --pre-turns 4 --post-turns 4 --chooser-turns 4 --resume
```

CPU deterministic-algorithm mode is required; exact replay is only promised
under matching pinned environment. GPU, heterogeneous hardware, legacy timed
resume within phase and exact optimizer-minibatch recovery inside a turn are
not covered. This research study does not change hidden-gate budgets,
promotion rules, competition submissions, or training quality claims.

See `tests/test_ranker_resume.py` for direct comparison of uninterrupted and
paused/resumed training state across all four stages, schedule mismatch and
corruption controls. `tests/test_training_resume.py` initializes lazy
Transformers imports before resetting test seeds so import-time RNG activity
does not contaminate the controlled initial conditions.

## Fresh-process hard-kill verification

The actual 8-turn study was independently run uninterrupted, then repeated
with a SIGKILL delivered after the first RL turn had been durably written
(exit code -9). A fresh process resumed the interrupted run. All 12 checkpoint
fields matched exactly in each of pre-training, post-training, RL and chooser
(48/48), including model, optimizer and RNG tensor fields. The RL arm contained
24 groups and the chooser saw two mixed-verdict groups. These counts establish
that training work occurred, not model superiority.

[Receipt](evidence/ranker-resume/receipt.json). Reproduce:
`PYTHONPATH=. python scripts/research/ranker_resume_benchmark.py /tmp/new-ranker-benchmark`.

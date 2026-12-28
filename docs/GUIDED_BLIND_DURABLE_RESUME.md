# Guided blind scorer: durable CPU recovery

The 672e673 NeoX/quantum recovery benchmark remains frozen. This update
extends recovery to the separate, actual native blind-search value/policy
scorer trainer: `investigation.guided_blind.train_guided_weights`, a 16→32
ReLU MLP with scalar value and 24-op policy heads, full-batch Adam. The native
bridge mode 5/6 accepts its six exported arrays. It is not a GPU trainer.

Checkpointed mode uses one BLAS thread and pins Python/NumPy, BLAS build,
loaded runtime/thread config, source hashes, seed, max trajectory depth,
trajectory count, original full step budget, exact ordered generated dataset
bytes and initial tensors. The generator is deterministic and is rebuilt on
restart; no stochastic operations occur after initialization, no minibatches
are skipped, and all six parameter, six first-moment and six second-moment
arrays and completed Adam bias-correction step are restored. No pickle.
The hash-sealed NPZ is bounded, checked before deserialization and atomically
replaced using the existing fsync and writer-lock protocol. It rejects
mismatched initial data/config, missing/duplicate checkpoint, truncated or
altered bytes, changed steps, invalid array dtype/shape/NaN/negative variance,
and inconsistent zero-step state. A failed rename preserves prior state.
A checksum is not a signature against a party able to reseal arbitrary weights.

## Real process interruption

`PYTHONPATH=. python scripts/research/guided_blind_resume_benchmark.py /tmp/new-guided-evidence`

Default seed 40401, 2,400 generated trajectory attempts (depth ≤25),
16,196 value examples, 14,655 policy examples, 160 actual optimizer steps.
The second worker stops itself only after step 80 is atomically committed
and synced; supervising process sends SIGKILL, then launches a new worker.
All 18 model and Adam arrays, ordered data identities, completed step counter
and exported weights are exact. Checkpoint size 40,255 bytes. Full run 4.82 s,
interrupted prefix 3.19 s, resumed suffix 2.97 s. Regeneration costs time;
no speed-up claimed. A second full matched kill/restart reproduced the
identical model, moment and intermediate checkpoint hashes (see
`receipt-repeat.json`). One-thread no-checkpoint API also produced exact final
weights in a separate full run. See `docs/evidence/guided-resume/receipt.json`.
Focused pytest: 5 passed including existing native C++ modes 5/6 test.
The CLI explicit pause returns 75 and exported no weights until completion.

```bash
python -m axiom_loop.investigation.guided_training_job --checkpoint training/guided.ckpt --output training/guided.json --stop-after 80
python -m axiom_loop.investigation.guided_training_job --checkpoint training/guided.ckpt --output training/guided.json --resume
```

All defaults, including total steps, must match on resume.
The original uncheckpointed API preserves its previous thread behavior.
Only same-runtime, one-training-process CPU recovery was measured. No GPU
hardware was available. Cross-machine, distributed, cross-version and concurrent
process/thread equivalence are not established. A completed guided scorer is
not an independently certified RSI promotion. The outer RSI generation's
incomplete hidden-gate recovery remains deliberately fail-closed; no gate,
certificate consumption or statistical acceptance controls were overridden.

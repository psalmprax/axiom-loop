# Durable AXIOM-LOOP training and quantum-search checkpoints

## Implementation

`axiom_loop.model.train` is the same CPU GPT-NeoX trainer used by `loop.Run`, `rsi.Run`, transfer and discovery trials. Its optional checkpoint path now binds the original initial model parameters and configuration, complete ordered training token sequences, exact total-step schedule (including AdamW settings, batch size and CPU thread count), code hashes and CPU/Python/Torch/Transformers/NumPy runtime identity. Each checkpoint contains the current model, all AdamW tensors, LambdaLR state, completed optimizer-step cursor, all finite losses, Python global and local sampler RNG, NumPy global RNG and CPU Torch RNG. A deterministic chain of sampled row indices is independently reconstructed from the original seed and cursor before admitting a resumed job. Model and optimizer tensor shapes/dtypes, full Adam step counters, schedule and learning rate are checked before restoring. The resumed job runs only the unfinished steps of the original schedule; a deliberately paused job raises `TrainingInterrupted` instead of returning a publishable model.

The main `loop.Run.step` and NeoX `rsi.Run.train` use per-child checkpoints under `training/`, bind the final checkpoint hash in the training ledger, and pin the new training modules in their harness. Memory-only training is unchanged. The existing fail-closed RSI generation recovery remains in force: an unfinished outer generation may have consumed hidden gate tasks or a certificate budget, so a training checkpoint is **not** permission to rerun that generation or reuse statistical evidence. Recovery still burns/discards the unfinished generation as previously specified. Train an individual job from its exact parent/input in a fresh output directory instead.

The disk format is a versioned magic header, payload byte length and SHA-256 integrity seal followed by a Torch `weights_only=True` payload. The writer holds a separate flock for the transaction; it writes a unique mode-0600 sibling temp file, flushes/fsyncs, atomically replaces the live checkpoint, and fsyncs the containing directory (including new parent directory entries). An interrupted write leaves the previous committed file or the complete replacement; abandoned temp files are never read as checkpoints. The checksum detects accidental corruption, not an attacker able to rewrite both payload and seal. Treat checkpoint data as local and trusted. The ordered token examples are persisted for recovery; binary checkpoints and lock files are ignored by Git.

`axiom_loop.quantum.controller.run` retains its event-boundary search checkpoints and deterministic per-attempt RNG. The v2 checkpoint loader validates identity, schema, budget, chain and completed event count, then recomputes every action choice, compiled circuit, independent exact certificate, feedback, prediction, gain and gate-evaluation counter from the original record. It rejects a forged feedback event even if the entire hash chain is recomputed. The pending-action set, adaptive estimator and incumbent candidate are reconstructed exactly; historical timing values are allowed to differ and are never used as semantic state. Every completed attempt is atomically committed; even a zero-attempt initial checkpoint can resume. Older code-pinned checkpoints require their pinned code, not reinterpretation under this new schema.

## Fresh-process actual workload verification

Base LOOP stage `63743161e0e8c79181731ab96ad33315cf2b0c00`; actual companion revisions and environment are in [receipt.json](evidence/durable-resume/receipt.json). No external pretrained weights or held-out labels were used. The existing SCIENTIA-X DSL judge accepted 64 self-made practice tasks, producing 128 ordered sequence and bag examples for the actual default four-layer GPT-NeoX. Train 24 AdamW steps, batch 16, single CPU thread. The test stops the process immediately after the real atomic write/dir fsync at step 12, then the parent delivers **SIGKILL** (exit code -9). A fresh process with deliberately different global Python and NumPy seeds restores the file and executes steps 13–24. All 13 checkpoint fields, including every model/optimizer tensor and RNG state, match the independently uninterrupted run exactly.

| Verification | Result |
|---|---|
| Ordered sequences | 128 |
| Full steps / committed before hard kill / completed after resume | 24 / 12 / 12 |
| Exact field equality | 13/13 |
| Final model state SHA-256 | `1be6b38d576e25b3d65ec9aa4ddd6d0d3143a3e7c5e47360d5a0bbfb1a36aa5f` |
| First loss / last loss / mean | 5.289236 / 4.098180 / 4.491336 |
| Final standalone checkpoint size | 10,201,303 bytes |
| Actual bounded `full_egd` quantum search | 8 attempts; hard kill after 3, resumed 5 |
| Replayed search semantics / best candidate | exact match; 9 qubits, 3 Toffoli-like gates, 13 gates |

A separate dropout-enabled NeoX test checked data order, cursor, optimizer, RNG and loss equivalence at another pause point. Negative controls rejected changed data order, initial model, learning rate, batch size, seed and total schedule; missing/accidentally overwritten checkpoints; truncated or bit-flipped payloads; resealed mutations of sample-chain, rows, model tensor dtype, optimizer step/rate or scheduler cursor; and rehashed forged quantum feedback, prediction, exactness and gate-evaluation metadata. Injected rename failure preserved the previous file. All 18 focused tests passed on final source. The actual CLI separately paused at 2/4 steps without producing any model output, resumed from the original seed and rows recovered from the checkpoint, then exported the complete model.

## Reproduction

A complete ordered-row JSON is the initial training input. Use either `--parent` (a saved model directory) or `--build-seed` with optional original config-overrides JSON. Resume must use the original full training schedule, not the remaining steps. On resume `--rows` may be omitted: the sealed checkpoint stores the exact rows. The supplied parent/seed/config must reconstruct the original initial-model digest.

```bash
python -m axiom_loop.training_job --rows train.json --build-seed 37 \
  --checkpoint run/child.ckpt --output run/model --steps 24 --batch 16 \
  --seed 92 --threads 1 --checkpoint-every 6 --stop-after 12
python -m axiom_loop.training_job --build-seed 37 --checkpoint run/child.ckpt \
  --output run/model --steps 24 --batch 16 --seed 92 --threads 1 \
  --checkpoint-every 6 --resume
```

For exact benchmark reproduction, use clean sibling companion revisions listed in the receipt, the installed CPU Torch/Transformers runtime, `AXIOM_LOOP_NNPS` pointing to SCIENTIA-X, and the companion import roots on `PYTHONPATH`:

```bash
export PYTHONPATH="$PWD:$PWD/../axiom-gtc/src:$PWD/../non-neural-program-search/src:$PWD/../science"
export AXIOM_LOOP_NNPS="$PWD/../non-neural-program-search"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python scripts/research/axiom_durable_resume_benchmark.py /path/to/new/output
python -m pytest -q tests/test_training_resume.py tests/test_axiom_quantum_resume_integrity.py tests/test_axiom_q.py
```

This demonstrates exact optimizer-step/attempt-boundary resumption on a same-runtime CPU workload, not arbitrary GPU/distributed or heterogeneous-hardware bitwise determinism. One stateful trainer per process is assumed because Torch/global RNG is process-wide. Work since the last durable step can be lost; the default checkpoint interval is 10 optimizer steps, and final completion always commits. The full training and search proof does not establish improved model quality, quantum advantage, full RSI mid-generation recovery, or full hosted CI. Other experimental trainers need their own state adapters. The output model export is separate from the durable training checkpoint; an interrupted export can be retried into a new output directory.

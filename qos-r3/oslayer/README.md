# AXIOM-QOS R3 persistent optimization before execution

R3 is an executable **user-space** optimizer/job bridge over the existing R2
measurement service. It is not a physical quantum OS, arbitrary 100K/10M
statevector simulator, hardware fault-tolerance claim, or new quantum decoder.
R1/R2 source and job APIs are preserved. No time scheduler is necessary.

## Auto-triggered optimization

Use the repository's existing R2 and R3 source paths. Python 3.11+ is needed
for incremental SQLite; use the existing pinned backend dependencies. From the
isolated research layout:

```sh
python qos-r3/oslayer/cli_r3.py --db jobs.sqlite --checkpoint-dir checkpoints auto-submit circuit.json --backend basis-exact-v1 --shots 32 --batch-size 16 --max-new-passes 64
```

This command persists the immutable source, immediately runs the actual
checkpoint optimizer, independently verifies the selected result and
**automatically dispatches exactly one R2 measurement job only when the
optimizer has converged without pending/refused passes**. Append
`--run-measurement` to execute the selected job immediately. A bounded pass
count or cooperative time limit can return PAUSED rather than pretend
convergence. Resume the returned optimizer job ID:

```sh
python qos-r3/oslayer/cli_r3.py --db jobs.sqlite --checkpoint-dir checkpoints resume OPTIMIZER_ID --max-new-passes 64 --run-measurement
python qos-r3/oslayer/cli_r3.py --db jobs.sqlite --checkpoint-dir checkpoints optimizer-receipt OPTIMIZER_ID
python qos-r3/oslayer/cli_r3.py --db jobs.sqlite --checkpoint-dir checkpoints optimizer-audit OPTIMIZER_ID --reverify --expected-event-head SHA
```

Separate `optimizer-submit`, `optimizer-run`, `optimizer-status`,
`optimizer-cancel`, `optimizer-recover-stale`, `dispatch`, and `adopt`
commands are also available. Repeating `dispatch` returns the previously
linked measurement job, not another submission. The original R2
`submit/run/status/receipt/audit/cancel/recover-stale/storage/backends`
commands remain accessible through this CLI. Source JSON or bounded gzip JSON
may be provided. Backend validation and resource admission are mandatory.

An explicit `--allow-verified-best` may dispatch an independently verified
PAUSED current-engine selection only if the underlying receipt has no blocked
passes. **BUDGET/refusal never dispatches**, even with that option. No
improvement after verified convergence dispatches the unchanged exact
incumbent, labelled as no improvement. Unsupported backends, semantic/proof
refusals and altered identities do not silently select a candidate.

## Persistent checkpoint and provenance

The immutable optimization request hashes the source, engine identity,
backend identity, measurement configuration and maximum round policy.
Namespace-scoped canonical circuit blobs reuse R2 content-addressed storage.
A worker has its own attempt-specific SQLite file copied from the last
sealed checkpoint; after return, SQLite backup seals the complete checkpoint.
The selected circuit must pass independent engine proof replay against that
snapshot, exact source/candidate/receipt identity, strict non-regression
relative to source and preceding incumbent (width/readout unchanged, total
gates and Toffoli-like gates never increased), and an append-only prior
pass-history prefix. Verification uses a separate copy of the sealed file.
Both engine and checkpoint hashes are rechecked before promotion and
dispatch. Temporary attempt files are removed only after successful sealing;
historic sealed snapshots retain provenance. A process crash cannot mutate
the preceding sealed best; uncommitted attempt work is not promoted, and
expired lease recovery resumes the last committed checkpoint, never the stale
worker's active file. Cancellation is cooperative around optimizer invocation;
host process killing is not implied.

R2 measurement request construction uses the original canonical manifest and
streamed request hash. Creation of the R2 job row and linked optimizer
dispatch event takes place in one SQLite write transaction. Concurrent or
repeated dispatch cannot leave a duplicate or orphaned submitted measurement
job. Measurement execution remains separate, with the original backend
verification, deterministic seeds, and audit.

The hash-linked optimization event log is independently reconstructed by
audit, anchored to an externally retained event head when provided. This is
integrity under host filesystem/DB trust, not a tamper-proof security boundary
against a malicious host that can rewrite all data and hashes. Logical SQLite
payload/checkpoint limits and worker leases are enforced; host OS still
enforces physical RAM, CPU, authentication and filesystem isolation. R3 CLI
uses the combined optimizer+measurement payload accounting; directly opening
the DB with the older R2 executable bypasses R3-specific accounting, so use
R3 CLI for combined operation.

## Explicit verified portfolio evolution

An existing optimization request pins its engine/portfolio. No changed
implementation is silently adopted. To extend a round budget or adopt a
different trusted pass portfolio with unchanged proof semantics:

```sh
python qos-r3/oslayer/cli_r3.py --db jobs.sqlite --checkpoint-dir checkpoints adopt OLD_OPTIMIZER_ID --max-rounds 8
python qos-r3/oslayer/cli_r3.py --db jobs.sqlite --checkpoint-dir checkpoints resume NEW_OPTIMIZER_ID
```

The previous job remains intact. Adoption forks a sealed checkpoint and
retains the original source, prior exact receipt/event anchor, incumbent and
history. A changed portfolio is marked upgrade-pending: the old receipt is
not relabelled as a new proof; the current engine must resume the same lineage
and independently verify the complete chain and strict history prefix before
measurement admission. It does not rerun previous deterministic
incumbent/pass-fingerprint combinations. A different proof semantics
implementation, lost anchor or diverging prefix refuses adoption. This is
explicit, bounded proof-carrying recursive improvement; no self-modifying
untrusted executable code is accepted.

## Separate typed large workloads

The literal measurement ABI is bounded by the R1/R2 100,000-qubit
descriptor/backend capabilities. The following R3 modules have **separate
typed descriptors, checkpoints and independent evidence**. They are not
substituted into the literal measurement optimizer, and their metrics cannot
be combined into a fictitious full 10M circuit or common QEC error rate:

- `qos-r3/structured/structured.py` and its README: structured GHZ/phase-chain
  support and explicitly selected Pareto/weighted policies.
- `qos-r3/tensor/selector.py`: supported exact tensor chart selector, using
  `Checkpoint(path, descriptor(n,mode)).attempt(pass_name)`.
- `qos-r3/qec/checkpoint.py` and its README: separate noise/QEC admission.
- `qos-r2/oslayer/cli_r2.py compact-mean`: 10M compact exact observables, not
  shot samples or arbitrary literal circuit execution.

## Verification

```sh
PYTHONPATH="$PWD/qos-r2/oslayer:$PWD/qos-r3/oslayer:$PWD" python -m unittest -v test_auto_runtime
```

All 11 focused tests passed on the actual frozen engine and R2 runtime:
pause/reopen/resume, exact history prefix, current-engine explicit portfolio
evolution, same-engine budget extension, BUDGET and blocked-pass refusal,
explicit clean PAUSED best, no-win incumbent, actual semantic measurement
replay, exact direct R2 request/result equivalence, idempotent dispatch,
namespace/receipt/source/event/checkpoint tamper, unsupported backend,
cancellation, atomic quota refusal and stale worker isolation.

Actual separate-process CLI proof in `results/cli-r3-study.json`: submitted
an eight-instruction, four-CCX circuit; paused after one pass without creating
a measurement job; resumed the same checkpoint to verified convergence;
selected a two-instruction, zero-CCX equivalent circuit; automatically
dispatched one job and executed it with the real R2 basis backend. Every
matched terminal measurement digest equals the original circuit's result.
Both independent anchored optimizer proof audit and R2 measurement verifier
replay passed. This is a scoped software test, not a competition-decoder
or general quantum speed/accuracy claim.

The direct CLI entrypoint was additionally tested with PYTHONPATH unset from the repository root; the bootstrap resolves the bundled R1/R2 and R3 source layout without external path configuration. Its actual auto-submit+measurement receipt is in `results/standalone-cli.json`.

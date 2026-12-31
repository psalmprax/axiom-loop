# AXIOM-QOS R3 checkpointed recursive optimizer

The core continues from a persisted admitted incumbent rather than rebuilding
the original circuit. It imports the actual R2 compiler source from
`qos-r2/compiler` and the R3 disjoint inverse pass from `qos-r3/local`.

## API

```python
from checkpoint_optimizer import run, adopt, verify_selection, engine_identity, Pass
r = run(source, "job.sqlite", max_new_passes=1)
assert verify_selection(source, r["circuit"], r["receipt"], db_path="job.sqlite")
r = run(source, "job.sqlite")  # future call resumes the current best
assert verify_selection(source, r["circuit"], r["receipt"], db_path="job.sqlite")
```

Circuit schema is exact `qos.circuit.v1` with integer qubits, ordered list
gates and ordered measure list (empty permitted for compiler-only circuits).
Supported opaque gates remain literal barriers. The independently implemented
sparse Boolean ANF verifier proves every classical reversible segment for all
arbitrary dirty inputs. Exact basis permutation equality extends linearly to
coherent state inputs, preserving unchanged intervening quantum gates and
measurements. It does not merely trust compiler flags, randomly selected
inputs, or a pass's claimed resource count. Strict Pareto means total gates
and CCX+CCZ counts never increase, and at least one must decrease. New
CCX-equivalence conventions require a new semantic policy.

`Pass(name, version, transform, dependencies=())` registers locally trusted
Python functions. A transform may return a circuit or a dictionary with
`circuit`. The code is not sandboxed and MUST NOT be an arbitrary uploaded
program; registry installation is a trusted developer operation. Its
fingerprint binds name, version, exact function source, module file, and
explicit dependency files. External hidden dependencies/environment are not
automatically inferred: declare them or version the pass. The registry order
is intentional.

The persisted lineage is keyed by original canonical source hash and exact
semantic verifier identity; each attempt is unique by incumbent hash and
individual pass fingerprint + proof limits. Registry extension does not reset
the best; already-completed attempts on the same incumbent remain completed.
A genuinely new or changed pass can run. A changed verifier identity creates
a different lineage, not silent re-use of an old certificate.

`adopt(source, candidate, prior_receipt, db_path)` explicitly imports a
previous R2 V3 incumbent using mandatory original source and candidate
canonical pins. The prior receipt's digest is recorded, but is not trusted
as proof: an independent current exact ANF verification and strict
Pareto check are mandatory. Re-adopting the identical best is idempotent.

## Durability and bounded operation

- SQLite WAL + FULL synchronous. Each pass is an atomic transaction under
  BEGIN IMMEDIATE; commit journal, artifacts, and compare-and-swap head
  together. Abrupt process termination rolls back the incomplete step.
- Compressed canonical artifacts deduplicated by SHA256. Every resume validates
  all retained artifact digests, the ordered journal chain, SQL attempt key
  indices, the current head/hash/metrics, and original-to-current-best ANF.
  Previously completed transformations are not rerun.
- `verify_selection(..., db_path=...)` additionally independently replays all
  accepted transition proofs; without DB it verifies the journal chain
  structure + final source-to-candidate proof but cannot retrieve intermediate
  circuit artifacts. The trusted external engine identity is available from
  `engine_identity(registry)`.
- New pass cap and soft time cap are cooperative at transaction boundaries
  (`paused`). The time cap does not interrupt an already-running pass.
  Max rounds is a cumulative accepted-improvement budget (`budget`).
  Proof resource refusal or pass/semantic verification refusal at the
  terminal incumbent also reports `budget` and explicit blocked passes.
  Only when no pending or blocked attempts remain is state `converged`.
  It means bounded portfolio plateau, not universal circuit minimality.
- Independent ANF resource limits cap gates, width, degree, live terms and
  multiplication/XOR work. Large complexity can be refused, preserving best.
  The artifact raw size cap is 512 MiB. Persisted journal storage and runtime
  memory are not a general large coherent-state simulator or an unbounded
  expression engine. The 10M tiled program is handled by the parent's
  separate exact disjoint-template composition, not by expanding a 10M
  circuit into this 3,000,000 gate input cap.

Hash chaining detects accidental corruption and unanchored edits but cannot
protect against an attacker rewriting the entire database and all external
hash anchors. No signatures or remote attestation are claimed. The OS layer
should independently pin the engine identity, seal/checkpoint the SQLite file
with SQLite backup API, and preserve the last committed journal head before
dispatch. A WAL copy via ordinary file copying is not an immutable snapshot
while a writer may be active.

## Reproduction

```sh
qos100k/venv/bin/python -m pytest -q qos-r3/optimizer/test_checkpoint.py
python qos-r3/optimizer/benchmark_checkpoint.py primary
python qos-r3/optimizer/benchmark_checkpoint.py heldout
python qos-r3/optimizer/checkpoint_optimizer.py input.json.gz --db job.sqlite --output receipt.json --max-new-passes 1
python qos-r3/optimizer/checkpoint_optimizer.py input.json.gz --db job.sqlite --output receipt.json
```

Tests include restart vs uninterrupted exact journal equality; extending
registry without reexecuting an old pass at the same incumbent; adversarial
fake verifier flags, phase/measure/width alterations; real abrupt child
process termination mid-transaction; three concurrent workers with two
actual attempted distinct incumbent/pass combinations and no duplicates;
adoption pin mismatch; proof budget refusal; tampered artifacts and chain;
and exact general (not just shared-control) Boolean conjugation.

## Frozen R2 adoption results

| 100K template | Original gates/CCX | Admitted R2 best gates | Admitted R2 best CCX | New R3 strict improvements |
|---|---:|---:|---:|---:|
| Primary | 1,268,458 | 412,066 | 10,786 | 0 |
| Heldout | 1,202,942 | 475,532 | 12,142 | 0 |

Original-to-R2 adoption exact independent proofs covered 49,213 / 49,074
changed output identities, 1,317,671 / 1,252,016 nontrivial ANF terms and
31,125,610 / 28,999,716 proof-work units respectively. Each journal
contains one accepted historical adoption + three rejected no-strict-Pareto
attempts on the selected R2 incumbent. Explicit pause after record 2,
restart from record 2, converge at record 4. Reopening completed journal
does not rerun transforms. The 100K template data are unchanged; no new
quantum advantage or reduction is claimed. Adoption and full proof replay
are necessarily more expensive than merely loading the selected circuit:
see the observed nanosecond timings in the exact result receipts.

New registry manifests should add new pass source modules rather than
altering an unchanged pass's module file if avoiding unnecessary
re-evaluation is desired. Full module digests conservatively invalidate
the fingerprint when any bytes of that module change.

# R9: bounded native parameterized language and verified scientific portfolio

## Native pure integer functions

Additive no_std Rust module `rust/parameterized.rs`. Existing NQL languages, frozen sources and grammar are unchanged.

```nql
classical fn estimate(a:int,b:int,c:int)->int {
  let ab:int=a*b;
  return ab+c;
}
```

Call with exact positional arguments (e.g. 7, 9, -3 gives 60). The input source has one function, 0..8 exact signed 64-bit integer arguments, local immutable typed `let` bindings, return expression, unary minus, parentheses, +, -, *, and exact integer /. Division refuses zero, nonzero remainder, and overflow. Arithmetic checks every intermediate, not merely the final result. No recursion, arbitrary user calls, I/O, allocation, mutation, floating-point, arbitrary native code, or unbounded work. Source <=4096 bytes, 24 total bindings, 256 expression parser nodes, depth24; names ASCII <=32 bytes. Rejects invalid types/arity/duplicates/trailing input. `nx_eval_parameterized` has 24-byte C result ABI version1, argc, operations, reserved=0, value; no result write on refusal. Trusted C caller must provide valid aligned buffers and lengths. Result operation counter counts evaluated signed integer arithmetic operations, including negative literals; parser nodes aren't hardware instructions or runtime benchmark.

Native Rust tests (3), separate independent Python integer evaluation of 1,600 fresh vectors/8,000 arithmetic operations and 16 hostile inputs passed, output sentinel unchanged on rejection. x86_64-unknown-none no_std staticlib actually compiled. This is native bounded parameterized evaluation, not a general-purpose/full OS user-space language.

## Cross-domain checkpoint portfolio

```sh
python -m axiom_loop.nexusq.scientific_portfolio --input plan.json --workdir run-state --output report.json --max-jobs 2 --rounds 2 --native-dir native-build
```

The plan schema is `nexus.scientific.portfolio.v1`, operations list max8, each unique safe id and complete existing scientific router descriptor. Fixed registry only, no arbitrary backend/paths in the plan, no nested recursive fleet. Bounded max32 attempts, 1..4 rounds. Reopen exact plan to continue least-attempted operation; explicit increase in rounds can extend existing fixed-plan lineage. Completed runs with no new work report no_new_work rather than a fresh verdict. Each operation has independent child checkpoint where supported, router input identity, exact result digest, source identity and append-only logical attempt history. Local advisory lock, atomic durable state, stale source/input refusal, strict duplicate-key parser, checksum and per-child file hash. Receipt timings parsed as finite diagnostics only; never used for comparing cross-domain costs. An independently verified exact result/source match is mandatory before comparing a same-unit deterministic vector. A strict componentwise cost reduction can promote; ties retain; refusal keeps the prior historical incumbent explicitly not newly verified. Initial admission is not a new portfolio superiority claim. Current implementation permits no distinct exact output even if a different representation could be independently proven equivalent, deliberately conservative. All trusted directories and native artifacts are local configuration; checksums protect accidental corruption, not malicious-host authentication. Re-sealing malicious manifests is outside trusted-host model. Crash between child certificate and portfolio checkpoint can leave an orphan child; it is refused rather than silently adopted. No autonomous source mutation.

Actual host test invoked existing source-pinned scientific router on four unseen operations: exact SCIENTIA-X polynomial relation, directed shortest-path, native exact integer contraction, and categorical QEC model. Four fresh routes, four independently verified replays; one strict verified proposal reuse improvement (discovery 1→0 proposal invocation), three ties/retained. A further exact two-round call did zero new work. Corrupted child, stale plan, altered checkpoint, unknown/nested route, unsafe or duplicate IDs and invalid request identity refused; previous incumbent preserved. Independent exact graph and tensor oracles checked. Discovery replay continues to execute proof and conventional RREF; not a measured runtime speedup. No parallel physical computation, QPU or global recursive improvement claim.

Sources and executable evidence in `evidence/r9-language`. To replay native reference:
```sh
rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes research/nexus-os/v02/rust/parameterized.rs -o libparameterized.so
python research/nexus-os/v02/tools/parameterized_reference.py --library libparameterized.so --output native-receipt.json
PYTHONPATH=. python research/nexus-os/v02/tools/portfolio_reference.py --native-dir native-build --output-dir replay-results
```
The latter needs native artifacts built by the existing scientific router. Portfolio checkpoint source identity binds exact local router source and adapter registry; source changes require independent new lineage, not silent migration.

## R9 corrective child checkpoint rollback

For a previously admitted child, validate stored hash and capture bounded exact original bytes before dispatch. If the route refuses after dispatch or a nonpromoted result changes that child, restore those bytes by atomic replacement, fsync and independent readback. A preflight-missing or user-tampered child is left untouched, and backend is not called. Failed rollback is reported rather than silently claiming success. Existing first-admission orphan refusal remains unchanged. Four trusted-adapter fault injections after actual verified discovery (refusal, exception, altered exact result with recomputed receipt digests, and tied candidate mutation) each restore exact bytes and preserve incumbent, then normal continuation succeeds. Preflight tampering and re-sealed child hash/history shape mutants are also refused. No arbitrary rollback of user files or authenticated anti-attacker claim.

Replay: `PYTHONPATH=. python research/nexus-os/v02/tools/portfolio_rollback_reference.py --output rollback-receipt.json`.

# R10 bounded typed control and copy-on-write scientific optimization lineage

## Native typed control-flow functions

Additive no_std Rust interpreter `rust/control.rs`, independent from the frozen R9 parameterized evaluator and existing NQL grammar. Example:

```nql
control fn reduction(n:int,a:int)->int {
  var z:int=0;
  for i:int in 0..n {
    if i<3 { set z=z+a*i; } else { set z=z-i; }
  }
  return z;
}
```

Pure exact signed i64 input and output, zero to eight positional parameters. Parameters, `let` bindings and loop indices immutable; only explicitly declared `var` bindings can be updated with `set`. Lexical block scope, no shadowing of active names. Half-open bounded `for i:int in lo..hi`; invalid descending ranges rejected. `if` must have `else`; comparisons ==, !=, <=, >=, <, > compare integer expressions. No arbitrary calls, allocation, I/O, recursion, early return, floating-point, unbounded features or host code. Function has one terminal return. Checked addition, subtraction, multiplication, unary minus and exact integer division; nonzero remainder, zero denominator and overflow refuse instead of rounding. Both branches and even zero-length loop bodies must parse and type-check; inactive paths don't execute arithmetic. An entirely valid program may fail at runtime due to explicit arithmetic or budget error. Literal representability is always checked.

Hard bounds: 4096 source bytes, eight arguments, 32 simultaneously active bindings, 24 expression-depth limit, 8 block-depth limit, 64 iterations per range, 256 total iterations, and 4096 parser/interpreter visits (including dry passes). Disallow non-ASCII, invalid syntax, type mismatches, wrong arity, invalid lifetime and trailing source. No output write on refusal. Trusted C ABI only valid source/argument/result memory; kernel caller must validate buffers. Result24 bytes version1/argc/operations/iterations/value. Return 0 accepted, 1 invalid foreign buffers/alignment, 2 syntax, 3 type, 4 bounds, 5 arithmetic. No claim of arbitrary native executable or ring3 kernel privilege.

### Validation
Four Rust tests passed. Actual no_std x86_64-unknown-none staticlib compiled. Independent Python integer oracle over 1,721 fresh generated vectors (piecewise sums, nested reductions, factorial) matched value and total loop iterations; counted 44,760 arithmetic/comparison operations and 17,851 iterations. Twenty controls distinguish syntax/type/arithmetic/bounds and confirm unchanged output sentinel. Inactive division-by-zero branch chosen away from error passed; invalid typed skipped branches refused. This is native bounded typed execution, not a fully general programming language.

```sh
rustc --edition=2021 --test research/nexus-os/v02/rust/control.rs -o control-tests
./control-tests
rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes research/nexus-os/v02/rust/control.rs -o libcontrol.so
python research/nexus-os/v02/tools/control_reference.py --library libcontrol.so --output control-receipt.json
```

## Verified copy-on-write R9 optimization continuation

Additive host command `axiom_loop.nexusq.scientific_lineage` pins original R9 portfolio and router source bytes in commit cde344e87304d06e7a8400c5f195ff4e5f42dbaa, without changing either source. It accepts a matching R9 portfolio plan and exact earlier checkpoint directory. With a shared read-only parent lock it validates the existing portfolio and expected child hashes, captures bounded exact prior file bytes, and atomically installs two disjoint copies:

- immutable `origin/` with parent state/child evidence, no dispatch;
- mutable `active/` used exclusively for new bounded replay, initially same exact bytes.

The manifest binds source and request identities, original file SHA-256 and attempt-prefix counts. Every continuation checks immutable origin hashes and exact ancestral history prefixes; active child hashes and R9 proof state must match. Existing R9 route replays and proof/cost admission rules still execute. An incomplete fork is not a new verification claim; all routes must be independently replayed to the explicitly requested higher round within the existing R9 bound. A completed no-op resume reports already_verified_lineage with no fresh verification this invocation. Parent source/checkpoint bytes are unchanged, and no new scientific output inferred solely from copied receipts. A new arbitrary workload or source change is a new lineage, not silent migration. This mechanism assumes a trusted local machine/processes and advisory locks; digests protect accidental corruption, not cryptographic attestation against a hostile host. The original snapshot contains only the bounded R9 admitted portfolio state/child files, not unrelated workspace files or transient locks. No cross-domain performance ranking or global recursive improvement claim.

```sh
python -m axiom_loop.nexusq.scientific_lineage --input same-r9-plan.json --parent r9-work --destination r10-child --output first.json --rounds 2 --max-jobs 2 --native-dir native-build
python -m axiom_loop.nexusq.scientific_lineage --input same-r9-plan.json --destination r10-child --output resumed.json --rounds 2 --max-jobs 2 --native-dir native-build
```

Partial continuation returns status pending_or_refused and exit 2, retaining progress. A valid child completed across independent process restarts returns verified child lineage/exit 0. No user request can choose arbitrary executable plugin or filesystem path through operation params.

### Evidence

Actual pinned R9 router ran four fresh unseen operations (equation discovery, shortest path, native tensor contraction, QEC categorical decoding). Independent graph and tensor oracles checked. Parent four fresh calls. R10 child ran in two separate real Python process invocations with two independent replays each, then a third process made zero additional calls. One verified proposal-reuse promotion, not runtime superiority; remaining three exact replays retained. All parent file bytes and original evidence remained unchanged. Four hostile controls refused modified child, immutable origin, re-sealed changed history prefix and stale plan; no tampered file silently repaired. R9 source identities intentionally fail closed when source changed.

```sh
PYTHONPATH=. python research/nexus-os/v02/tools/lineage_reference.py --native-dir native-build --output lineage-reference.json
```

Evidence generated by actual implementation in `evidence/r10-language/`. No remote change, external hardware, or OS-native full quantum advantage claim.

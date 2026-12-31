# AXIOM-QOS R4 — efficient recursive optimization

R4 continues the immutable R3 verified checkpoint rather than restarting historical compiler searches. It adds exact incremental region proofs, externally anchored fast reopening, evidence-based advisory pass ordering, and exclusive multi-process circuit-region optimization. R3 remains the automatic measured-job runtime; R4 is a separately executable optimization controller with verified export. It does not silently replace the R3 OS dispatch engine.

## Actual 100K matched results

| Scope | R3 or serial | R4 | Change |
|---|---:|---:|---:|
| Primary 100K original-source reopen (median) | 19.129 s | 2.559 s | 7.48× |
| Heldout 100K original-source reopen (median) | 18.998 s | 2.284 s | 8.32× |
| Primary exclusive component pass (1→4 processes) | 42.431 s | 18.132 s | 2.34× |
| Heldout exclusive component pass (1→4 processes) | 53.292 s | 17.782 s | 3.00× |
| Primary fresh/previously anchored ANF work | 31,125,610 | 0 | All 1,171 region certificates reused |
| Heldout fresh/previously anchored ANF work | 28,999,716 | 0 | All 1,159 region certificates reused |

The trusted warm reopen is an integrity check of already independently verified immutable bytes, not a fresh proof. A one-time R3 anchor issuance performed full accepted proof replays and cost about 38 s per template, separately measured. Without external trust, full semantic proof is required. The timed parallel study was executed before the metadata-only ownership/type hardening finished; final hardened checker replay independently revalidated both identity outputs, and the final controller's actual parallel pass reran them. No quantum execution-speed claim is made.

The final controller adopted both original-source R3 journals via independently issued anchors, reused all four historical records per template and attempted only the new parallel pass. Both returned no strict Pareto win. Restart added zero attempts; immutable compressed circuit and certificate bytes were checked without reparsing them. Internal validation measured approximately 8–10 ms (excludes startup and distinct from the matched R3/R4 reopen study). The 10M program composes 100 disjoint offsets from two actual optimized templates and preserves the 44,379,900 total gates / 1,146,400 Toffoli-like gates. Independent fresh native replay compared 640,000,000 dirty wire bits across all 100 offsets, zero mismatches; candidate hashes match exactly.

## Adaptive ordering: optional, not default

| Matched selection study | Fixed | Adaptive |
|---|---:|---:|
| 21 fresh holdout circuits, attempts | 147 | 112 |
| Accepted reductions | 27 | 27 |
| Final equal-cost circuits | 21 | 21 |
| Total wall seconds | 4.0096 | 4.1509 |
| Separate favorable synthetic 100K register / 9K active / 10K gates | 0.6594 s | 0.4990 s |

Advisory selection saves 23.81% of attempts across the small heldout panel, but is 3.52% slower in end-to-end wall time there. The disclosed favorable replicated inverse case is about 24.3% faster, not a universal advantage. The default CLI retains fixed ordering; `--adaptive` is explicit opt-in. The selector only reorders the entire eligible registry, never suppresses untested passes, and cannot substitute pass implementations. A result is accepted only after independent exact verification and strict monotonic Pareto checks. Typed structured selection is measured separately; no new native shots or full-width arbitrary quantum simulation is claimed.

## Run

Keep sibling qos100k / qos-r2 / qos-r3 / qos-r4 source trees. Linux/Python 3.12; process workers and advisory locks use the documented host requirements.

Cold verified migration (one time):
```sh
python qos-r4/engine/cli_r4.py adopt --checkpoint r4-primary --r3-db qos-r3/optimizer/output/primary-journal.sqlite --r3-receipt qos-r3/optimizer/output/primary-checkpoint-result.json
```
For a previously issued external anchor, the `adopt` command also accepts `--prior-anchor`, `--trusted-prior-sha`, and `--prior-certificate`.
Resume using the returned digest held in an independently trusted location:
```sh
python qos-r4/engine/cli_r4.py resume --checkpoint r4-primary --anchor TRUSTED_DIGEST --passes 1
python qos-r4/engine/cli_r4.py resume --checkpoint r4-primary --anchor NEW_TRUSTED_DIGEST --passes 8
```
Add `--adaptive` if desired. Completed eligible R3/R4 attempts are not reexecuted on the same incumbent/fingerprint. A refusal is budget/blocked, not convergence. Unanchored `audit` independently proves source→best but cannot authenticate historical scheduling decisions, so it does not dispatch or extend the journal. Explicit `recover --anchor` returns to the last externally anchored immutable snapshot after a crash; unacknowledged tail is not silently adopted. Immutable circuit and certificate artifacts are content-addressed and shared by snapshots.

`export --checkpoint ... --anchor ... --out circuit.json` emits the converged verified circuit. For supported measured circuits use the unchanged R3 OS runtime; compiler-only artifacts with empty measurements are not valid measurement jobs. The 10M composition entrypoint is `compose_10m.py`, which verifies both anchors and the frozen disjoint tile layout and retains the actual 100K template checkpoints. The R4 release checkpoint companion contains the actual completed primary and heldout state; anchor digests are recorded in the source-bound results and should be trusted from a separate verified source, not a self-rehashed file.

## Trust boundary and evidence

- [Incremental proof/reopen](proof/README.md)
- [Exclusive parallel optimization](parallel/README.md)
- [Independent audit](audit/README.md)
- [Advisory pass selection](selection/README.md)
- Actual integrated receipts: `engine/results/*-adoption.json`, `*-resume.json`, `*-warm.json`, `10m-integrated.json`.
- Exact supported Boolean-permutation region identities preserve arbitrary coherent and dirty inputs with unchanged opaque barriers. All other unsupported structures or resource limits are refused; no arbitrary 10M-qubit dense simulation or physical hardware claim.
- Warm trust requires a digest genuinely retained externally. An attacker who controls both certificate and supplied expected digest can self-attest a false result; the independent audit demonstrates this limitation explicitly. Never infer trust from a same-file digest alone. Code changes in proof identity require explicit recertification; authenticated signatures and adversary-resistant external storage are not supplied by local hash chaining.

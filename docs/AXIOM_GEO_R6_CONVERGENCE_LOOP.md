# AXIOM-GEO R6 — proof-gated recursive fixed-point loop

**Decision:** accept the five converged R6 R52 local block binaries. The loop ran continuously from actual committed R5 binaries, with no scheduled wakeups or manual continuation between successful rounds. All five reached the declared bounded-local stopping condition. There is no proof that an unrestricted mathematical circuit cannot be smaller.

## Autonomous procedure

The immutable R5 root is hash-bound. A round reconstructs the literal multiplication tile, derivative contribution, exact rank factors and pivot trajectory. It first tests structural simplifications: commuting affine gates through nonlinear stamps, repeated exact affine-run synthesis, duplicate-pattern block elimination, dynamic pivot and bidirectional linear elimination, and certified affine pair cancellation. Multi-sweep lookahead tests two/three-sweep paths. A verified strict reduction is emitted, read back and **immediately re-fed**.

When the structural family stalls, the loop runs the entire declared coordinate neighbourhood: adjacent term exchanges, moves of two or three positions, and each feasible alternate pivot in a reconstituted one-row frame trajectory. It supplements this with a bounded random walk. The exact expanded instruction and CX-equivalent count are calculated directly for each trajectory. A shortlist, including the best from each move family, is fully re-synthesized; candidates are not excluded merely for a restoration cost penalty before the affine pass. A raw-neighbourhood audit is complete, but wider post-resynthesis is a bounded shortlist, not an exhaustive search of all possible rewrites.

**Admission:** strictly fewer literal native instructions; non-increasing CX-equivalent cost (SWAP = 3 CX); all 288 physical input/output Boolean polynomials identical against the immutable R5 binary; unchanged 594 native CCX; scoped reaction depth 1; complete binary readback; actual original-Kickmix native replay at 256 shots per checkpoint. This ensures finite descent without cycles.

**Stop:** two consecutive complete unsuccessful coordinate rounds on the same literal circuit, followed by a stronger confirmation at four times the random trial budget and double the shortlist. The final confirmation also checks multi-sweep structural paths. Every accepted improvement resets the stall count and re-enters the loop. The default has no arbitrary round cap. Optional explicit budget limits are reported as such, never called convergence. Checkpoints include the hash chain, exact costs, test receipts, and actual admitted binaries. The code can resume after interruption, or explicitly reopen a completed search with new parameters. A separate budget-limited control was stopped after one round and resumed through a second round, preserving the first accepted checkpoint exactly.

During implementation the first audit's raw-cost filter was found to reject all post-resynthesis shortlist candidates. That preliminary plateau was invalidated, the audit was reopened in every case, and the corrected nonempty shortlist recovered further improvements in one block. The stronger lookahead and expanded final confirmation were also applied to all cases. State files preserve these audit-policy changes rather than silently overwrite the earlier results.

## Results after convergence

| Local block | R5 instructions | R6 instructions | Further reduction | Accepted rounds |
|---|---:|---:|---:|---:|
| 4 pairs, target 7 | 6,922 | **6,190** | 10.57% | 6 |
| 5 pairs, target 13 | 6,702 | **5,998** | 10.50% | 5 |
| 3 pairs, target 11 | 6,859 | **5,976** | 12.87% | 11 |
| 6 pairs, target 15 | 6,833 | **6,196** | 9.32% | 5 |
| 7 pairs, target 16 | 7,033 | **6,233** | 11.37% | 4 |
| **Total** | **34,349** | **30,593** | **10.9348%** | **31** |

3,756 further instructions eliminated. CX-equivalent count improves from 33,051 to 30,229 (8.5383%). Cumulative original R3 → R6: 52,180 → 30,593 instructions (41.37%). All five local blocks still use 288 wires and 594 CCX each; independent streaming depth re-evaluation returns 1 (no measurement feedback, not unitary gate-layer latency). All five literal rank factor multisets remain unchanged at 99; the previous R5 nonlinear rank/escape tests thus remain applicable to those same factors. No CCX reduction or physical performance advantage is asserted.

The complete campaign used 56 rounds, 31 accepted, 46,495 deterministic coordinate proposals and 13,120 random proposals, with 159 wider post-resynthesis shortlist candidates. Counts include preliminary audits and the subsequent corrected, confirmed ones; the final three unsuccessful rounds on each final binary are the effective stopping evidence. All 31 accepted checkpoint binaries were independently re-decoded and checked against the immutable root, and all final binaries were checked again at fresh simulator seeds. 7,936 checkpoint-native shots, 10,240 selected final native shots and 5,120 matched R5 shots all show zero value, phase or restoration errors. The 32 regression/control tests passed (5 new convergence controls and 27 prior controls), plus the separate real checkpoint stop/resume control.

The R52 coefficient preparation/cleanup and storage problem is unchanged: the local 288-wire block still needs explicit evaluated coefficient inputs and dirty-output accumulators. No full narrower decoder or improved contest score is claimed; R39+ remains the complete-decoder score reference.

## Run or resume

From repo root with Python 3.13, NumPy and the pinned original Kickmix:

```sh
export PYTHONPATH=.:scripts/research:"$OFFICIAL/kickmix"
E=docs/evidence/axiom-geo-r5-r52
B=docs/evidence/axiom-geo-r4-r52
python scripts/research/axiom_geo_convergence_loop.py "$E/binaries/primary-r5.kmb" "$E/summary.json" "$B/summary.json" /tmp/primary-loop --label primary --seed 540000
```

Use the same command to resume, without deleting the checkpoint directory. A deliberate new audit with larger budgets can use `--reopen --random-trials 640 --shortlist 10`; the immutable root and prior accepted chain remain intact. The optional `--max-rounds N` is a budget pause, and does not attest non-reducibility. Seeds for the other four cases are 540001–540004. The per-block checkpoint ZIPs contain the verified root, accepted rounds, state, and final KMB, plus a hash manifest. Extract one into a new directory and use it as the work directory to resume or reopen. Final native binaries are also committed separately. See `summary.json` and per-case independent review receipts for exact counts and hashes.

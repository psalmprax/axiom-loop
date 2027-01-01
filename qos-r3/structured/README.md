# R3 structured preparation admission and durable checkpoint

This adapter executes **proof admission**, not a new physics simulation or an
arbitrary-input unitary compiler. It accepts only six typed, frozen-sized
workloads (100K/10M ideal GHZ X/Z terminal observations, 100K pure phase and
10M connected phase chain), known initial all-zero state and no noise. It
does not materialize any expanded quantum gate rows. The compact descriptor,
semantic hash, policy, pass implementation hash, source-and-receipt pins and
every accepted/rejected event are bound in a durable JSON checkpoint.

The proof source trust root is hard-coded. GHZ proof uses doubling of the
root-correlated component into disjoint fresh zeros; the exact terminal
distribution is unchanged by replacing H+M with native MX on the 10M X arm.
Phase proof uses the disjoint invertible parity chart after uniform H
preparation, and an exact 16-assignment proof of cubic phase equality per
tile. A complement chart is admissible on the chain only; it trades 50K
two-qubit CZ for 50K single-qubit X at the same total count and depth 5→6.
The default strict Pareto policy rejects it (depth increases), preserving the chart incumbent. A separate explicitly selected weighted-multiwire checkpoint admits it lexicographically (CCZ, multiwire, total, depth), **not** unrestricted Pareto superiority. The ideal output
state is exact for every output coordinate; arbitrary dirty-input equivalence
is intentionally refused.

Existing source and actual R1/R2 evidence are hash-pinned and re-read on
checkpoint replay; no new native shots are claimed. 10M GHZ literal arm
is archived 64 shots per basis and exact-support arm archived8192, deliberately
separate. Native MX and rotated readout resource counts remain distinct.
A GHZ same-state proof does not imply matching sampled bitstrings for
different native circuits. The exact-support evidence is not reclassified
as literal simulation.

Each attempt is keyed by current descriptor hash and pass fingerprint.
A repeat at the same incumbent is skipped after deterministic verification
of the stored decision/proof; a previously incompatible pass can be tried
again on a new incumbent. Atomic file replacement, fsync and advisory
exclusive lock protect concurrent local writers. Replay reconstructs every
event from the registered proof procedure and verifies path bytes and hashes;
even a rehashed forged proof is refused. No arbitrary callbacks, unknown
code, untrusted certificate paths, unregistered passes, noisy descriptors,
or generic unitary claims can enter the adapter.

Trust scope: same trusted checker version and proof source tree must remain
available. Editing them causes fail-closed refusal, not migration. The hash
chain is not an external timestamp, signed adversarial audit log, or automatic
rollback detector. An attacker controlling trusted code and entire storage
could replace them both; an externally pinned head is needed for rollback
protection. The adapter does not provide authorization for shared filesystem
actors.

## Reproduce

From the repository/archive parent:
```
python qos-r3/structured/demo.py --output /tmp/structured-fresh
python -m unittest discover -s qos-r3/structured -p test_structured.py -v
```

Actual demo: 6 workloads plus one separate weighted-policy alternative, 10 restart skips, zero literal gate expansions,
zero fresh backend sample shots. Four GHZ depth improvements, two phase
chart improvements and one explicitly separate weighted-policy 10M complement upgrade. The default 10M chart remains incumbent; its complement is a verified but rejected tradeoff. The 10M complement pass
was first refused on the sandwich, skipped on restart, then independently evaluated on the new chart incumbent: rejected under strict Pareto while admitted under explicit weighted-multiwire policy. The compact descriptor sizes, complete event chains,
metrics, semantic hashes and head hashes are in demo-output/receipt.json.
14 tests cover malformed scope, source tamper, rehashed forgery, policy
binding, duplicate JSON members, process locking, incompatible/fresh
attempts, and literal/support evidence separation.

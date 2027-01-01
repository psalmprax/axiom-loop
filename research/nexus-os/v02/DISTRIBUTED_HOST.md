# NEXUS-QOS bounded host execution service

This is a real multi-process TCP service on IPv4 loopback, not a network driver in the native kernel, not native guest Python, not remote cluster orchestration. Only host structured classical workloads are implemented. The GHZ adapter uses the existing 40-wire independent-preparation stream; 10 million or one billion logical slots are **not simultaneous coherent qubits**.

## Build and reproduce

From this directory, Rust toolchain 1.85.1+ and Python 3.8+ (stdlib only):

```sh
rustc --edition 2021 -O -D warnings rust/nexus_distributed.rs -o nexus-distributed
rustc --edition 2021 -O -D warnings rust/stream.rs -o incumbent-stream
python tools/test_nexus_distributed.py ./nexus-distributed evidence/network-receipt.json
python tools/test_nexus_ghz_network.py ./nexus-distributed ./incumbent-stream evidence/ghz-network-receipt.json
./nexus-distributed probe
```

Actual invocation:

```sh
./nexus-distributed ghz --n 250000 --workers 4 --shards 4 --checkpoint /tmp/nq-ghz-checkpoint
./nexus-distributed ghz --n 250000 --workers 4 --shards 4 --checkpoint /tmp/nq-ghz-checkpoint
./nexus-distributed ghz-local --n 250000 --workers 4 --shards 4 --checkpoint /tmp/nq-local-checkpoint
```

`run --n N --mask M --workers K --shards S --checkpoint DIR` is a synthetic parity-count service: count integers i in [0,N) with odd Hamming weight of i & M. The independently certified binary-prefix count is much cheaper than the exhaustive enumeration and is preferred for that mathematical task. The synthetic workload exercises real network partitioning; it is **not the existing GHZ architecture benchmark**. The optional Python client launches the actual Rust executable, validates its JSON result, and does not provide a guest Python runtime.

## Protocol/read-only verification

- 112-byte exact frame with magic NQDS, version 1, kind, zero reserved bits, 128-bit random session, job/range/seed-or-mask/result/end/hash fields, HMAC-SHA256.
- Per-run 256-bit key and session via isolated child stdin, sourced from host `/dev/urandom`; never persisted. Loopback-only bind. Explicit EOF and strict length, authentication/session checks, bounded ranges, timeouts. One request per TCP connection.
- Request kinds 1 (parity), 3 (GHZ); reply kinds 2/4. GHZ fixed seed42, xorshift64*, high-32 threshold 3665983897, FNV64 of 40-bit all-zero/all-one words. Threshold independently checked by Python integer square root of the exact analytic expression.
- HMAC authenticates local frames and prevents accidental/tampered framing; custom dependency-free SHA/HMAC implementation checked against Python stdlib known digest and actual independent Python wire frames. This is not a security-reviewed production service; no TLS, no remote access, no Internet exposure, no hostile-host isolation claim.
- Signed corrupt worker output is refused by independent mathematical replay; disconnect is retried against other worker; each accepted shard is unique. GHZ full direct serial traversal verifies the per-range count/end/FNV and global ordered FNV without claiming per-shard FNV composability. Each network/local supervisor uses identical reference replay and immutable checkpoint I/O. Original incumbent independently checks both serial and all shards, at different verification work cost.
- Immutable manifest binds semantic workload and exact partition. Records created with create_new, file sync and directory sync; never rewritten. Stale workload or corrupted record fails closed. Crash during a record write may leave a partial record which is refused; automatic replacement of a damaged record is deliberately not allowed. To resume an intact checkpoint, invoke same workload/partition. Missing shard re-executed; existing verified shards are not sent to workers. GHZ intentionally independently recomputes all shots when validating existing provenance; this is **not** zero computational work on resume. The parity closed-form checker does not enumerate again but benchmark receipt includes an equal-work serial comparison afterward.
- Device probe detects host GPU/KVM device paths and tool presence, does not admit CUDA, QPU or VMware without actual verified device workload/boot evidence.

## Measured bounded host results

Three repetitions at each size, four workers/four shards; original untouched `stream.rs` independently compiled. Both new network and new local process modes have the same direct verification and persistence. Timings are wall-clock (internal Rust elapsed includes process creation, network or local subprocess, checkpoint, independent replay); one host, no universal claim.

| GHZ preparations | Zero / one | Whole serial FNV | TCP median | Local same-check median | Existing incumbent external wall median | TCP resume |
|---:|---|---:|---:|---:|---:|---:|
| 250,000 | 213,657 / 36,343 | 485772804975021846 | 6.97 ms | 3.05 ms | 5.44 ms | 0.85 ms |
| 25,000,000 | 21,338,812 / 3,661,188 | 11210605048768036333 | 109.80 ms | 111.95 ms | 236.54 ms | 88.32 ms |

All six network/local/incumbent outputs match exactly. Network is slower at 250k and approximately ties local at 25M. The original incumbent uses a different two-pass verifier; its time is not an equal-cost speed ratio. Do not select TCP as faster native code. Network provides actual service semantics and worker failure handling; keep local default. 11 malformed actual frames refused, both signed-error/disconnect fault modes independently retried, partial restart and corrupt checkpoint refusal passed.

Synthetic parity enumeration fresh at 1M loses to local serial; larger 20M/100M cases can beat serial enumeration on this host, but the analytic prefix oracle is much cheaper still. No architectural improvement claim on this basis.

## Limits

Local host TCP only; no physical distributed quantum cluster, external service, QPU/GPU accelerated workload, VMware boot or guest TCP stack. No 10M coherent-state simulation. Host probe detected no CUDA/KVM device, nvidia-smi/VMware tool, no admitted QPU. A bounded guest transport can later use a separately verified native virtio or emulated Ethernet driver and explicit RPC trust boundary; not supplied here. The code is standalone and does not alter guest kernel/user ABI.

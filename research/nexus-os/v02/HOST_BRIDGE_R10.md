# R10 verified guest-to-host execution adapter

R9 has read-only hardware inventory and an independently supervised Rust host
loopback network service, but no actual native guest entry point to that service.
R10 adds an **opt-in, bounded COM2 guest-to-host protocol**. The kernel polls the
second emulated 16550 UART without blocking the desktop main loop; no PCI device
writes, network driver, arbitrary host command execution, internet endpoint,
credential access or access to host files are exposed.

## Build and configure

The normal VM remains usable without the adapter. For a QEMU run add
`-serial unix:/path/to/bridge.sock,server=on,wait=off` AFTER the existing COM1
diagnostic serial. Explicitly connect the accompanying host adapter:

```sh
rustc --edition=2021 -O rust/nexus_distributed.rs -o nexus-distributed
python tools/host_bridge.py --socket /path/to/bridge.sock --worker ./nexus-distributed \
  --checkpoint /path/to/owner-controlled-checkpoints --log /path/to/new-log.jsonl
```

In the native terminal:

- `offload 10003 91` requests a supervised Rust process count of integers in
  [0,10003) whose masked parity is odd. The guest verifies by independently
  counting disjoint binary prefixes analytically, without enumerating inputs.
- `offload-ghz 250000` requests the established seeded 40-wire biased GHZ
  terminal stream: 250,000 independent preparations, 10,000,000 logical
  slots total. It is not a coherent 10M-qubit state. The guest verifies the
  full exact fixed-grid PRNG stream and ordered FNV receipt in bounded chunks.
  This proof deliberately repeats computational work, so no speedup is implied.
- `offload-status` shows the last operation state and verified count/N (and GHZ hash). Invalid bounds, unavailable
  UART, incorrect results, nonmatching identity, checksum errors and deadlines
  refuse without accepting a result. Only one request at a time.

The host uses the original Rust coordinator with up to 4 independently
verified workers on local loopback TCP; host paths are configured by the
owner and checkpoint names derived exclusively from admitted numeric fields.
The exact same workload resumes its immutable worker checkpoints in R10.
Guest verification is necessary even for correctly framed replies. Fixed
64-byte little-endian records bind operation, monotone request sequence,
inputs and output; CRC32 is error detection, **not authentication**. The host
has authority over the VM and may observe its requests or deny service.

Transport recovery is bounded: the host scans at most 256 discarded bytes
under one absolute receive deadline to reframe a later complete valid request
after a truncated earlier TX. The guest discards at most four complete,
CRC-valid, older-sequence replies while retaining the original deadline. A
stale reply alone times out; a following exact current reply is independently
verified. A bad CRC/current-sequence semantic error, future sequence, or
excess stale count is refused. A partially framed/integrity-invalid RX may
require an explicit channel reconnect; it is never silently accepted. Host
worker timeout kills/reaps the isolated process group and drains its pipes,
not only the Rust coordinator.
The host Unix socket must be local and access-controlled; do not expose it
to untrusted remote hosts. No TLS or real hardware trust is claimed.

The current adapter only supports bounded parity and GHZ40 structured
sampling. It is a functioning classical-host/guest transport proof, not
native TCP/IP, a universal external device backend, general quantum
simulation, or VMware-tested device connectivity.

## Independent tests

```sh
gcc -DNX_BRIDGE_HOST -std=c17 -O2 -Wall -Wextra -Werror -fPIC -shared \
  -fsanitize=undefined kernel/host_bridge.c -o host_bridge.so
python tools/test_host_bridge.py host_bridge.so ./nexus-distributed host-bridge-proof.json
# After building ordinary VM images, reproduce actual QEMU UART acceptance:
python tools/boot_host_bridge.py /path/to/NEXUS-KERNEL-flat.vmdk \
  /path/to/NEXUS-STATE-flat.vmdk ./nexus-distributed evidence
```

The host suite independently checks mathematical results, actual Rust
worker requests with real socketpair round trips, checkpoint replay, worker
corruption/disconnection retries, CRC-valid bad results, stale request,
partial/missing replies, partial-TX socket resynchronization, stale+valid and
stale-only replies, stale-budget and CRC-invalid stale refusal, worker
descendant timeout cleanup, timeout overflow, invalid request bounds,
unchanged outputs on refusal and corrupted checkpoint refusal.

# NEXUS-QOS native desktop 0.2

Original x86-64 UEFI operating-system research prototype. It is not a physical quantum computer or a universal 10-million-qubit state-vector simulator.

## Build and boot
```sh
make -C research/nexus-os/v02/kernel BUILD=/tmp/nx02-build PYTHON=python
python research/nexus-os/v02/tools/image_v02.py /tmp/nx02-build/BOOTX64.EFI /tmp/nx02-vm
```
The build uses a native freestanding C/assembly kernel. Host Python generates compiled NEXUS-Q presets and the font atlas, constructs disk images and runs independent acceptance tests; it is not the native runtime.

Open NEXUS-KERNEL.vmx with both VMDK descriptors and both corresponding flat disk files in the same folder. EFI firmware, 256 MiB memory, one virtual CPU, IDE storage and PS/2 input are expected. QEMU/OVMF was boot-tested; VMware compatibility is a configuration target, not independently tested. A dedicated journal disk is required for checkpoints; do not attach a real data disk in its place.

Desktop: use mouse or keys 1–5 for Overview, Circuit Lab, Jobs, System and Console. R runs again, P pauses, S saves, L recovers, T opens console, Escape closes it. These are native framebuffer screens. The OS is not a general application loader or production security boundary.

## Execution and validation

- V4-compatible bounded execution of compiled NEXUS-Q presets; dense exact cyclotomic probabilities for small circuits up to five qubits, and recognized structured wide templates. Sampling uses a 32-bit finite grid.
- 250,000 independent width-40 preparations = ten million logical slots, not ten million coherently entangled qubits.
- Separate ring-3 code/data mappings, own CR3 and NX, stack guard, timer interrupts, cooperative batch scheduler.
- ATA two-slot CRC journal, tested corrupted-newest rollback and cold restart.
- Mathematical cross-check: 100 randomized small circuits, 1,500 exact outcomes, three rejected malformed cases.
- Hosted boot checks: independent value/hash parity, blocked kernel-read and NX data-execution probes, mouse/keyboard, console, checkpoint and actual framebuffer capture.
- Rust local multi-process reference: deterministic disjoint PRNG ranges with logarithmic jump-ahead, strict aggregation and replay. Native CPU, no external dependencies. It covers the width-40 biased GHZ stream only.

```sh
rustc --edition=2021 -O --test research/nexus-os/v02/rust/stream.rs -o /tmp/nexus-stream-tests
/tmp/nexus-stream-tests
rustc --edition=2021 -O research/nexus-os/v02/rust/stream.rs -o /tmp/nexus-stream
/tmp/nexus-stream coordinate 250000 4
/tmp/nexus-stream coordinate 25000000 4
```

The latter performs one billion independent logical slots (25 million width-40 preparations). The Rust worker runs on the hosted classical OS, not inside NEXUS-QOS. Timings separate multi-process dispatch/aggregation and serial execution; replay is extra work. No quantum advantage or general classical speed superiority is claimed.

## Remaining
Full native V4 and arbitrary application/CPython loading; general process/virtual-memory management, preemptive scheduling and security audit; general desktop window manager; actual VMware boot; network-distributed execution; actual GPU/QPU integration and physical measurements; benchmark comparisons with equivalent classical algorithms. Existing hosted V4 GPU paths are preserved but not a native driver.

Hosted verification: [native v0.2 workflow](https://github.com/psalmprax/axiom-loop/actions/workflows/nexus-os-v02.yml).

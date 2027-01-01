# NEXUS-QOS native desktop 0.2

Original x86-64 UEFI operating-system research prototype. It is not a physical quantum computer or a universal 10-million-qubit state-vector simulator.

## Build and boot
```sh
rustup toolchain install 1.85.1 --profile minimal --target x86_64-unknown-none
make -C research/nexus-os/v02/kernel BUILD=/tmp/nx02-build PYTHON=python RUSTC="rustc +1.85.1"
python research/nexus-os/v02/tools/image_v02.py /tmp/nx02-build/BOOTX64.EFI /tmp/nx02-vm
```
The build uses a native freestanding C/assembly kernel and a freestanding `no_std` Rust sparse circuit engine in the isolated user program. Host Python generates compiled NEXUS-Q presets and the font atlas, constructs disk images and runs independent acceptance tests; it is not the native runtime.

Open NEXUS-KERNEL.vmx with both VMDK descriptors and both corresponding flat disk files in the same folder. EFI firmware, 256 MiB memory, one virtual CPU, IDE storage and PS/2 input are expected. QEMU/OVMF was boot-tested; VMware compatibility is a configuration target, not independently tested. A dedicated journal disk is required for checkpoints; do not attach a real data disk in its place.

Desktop: use mouse or keys 1–5 for Overview, Circuit Lab, Jobs, System and Console. R runs again, P pauses, S saves, L recovers, T opens console, Escape closes it. These are native framebuffer screens. The OS is not a general application loader or production security boundary.

## Execution and validation

- V4-compatible bounded execution of compiled NEXUS-Q presets; dense exact cyclotomic probabilities for small circuits up to five qubits, and recognized structured wide templates. The new kind-5 `NX_KIND_SPARSE` path evaluates validated Clifford+T/CCX/CCZ circuits on up to 64 wires when the exact intermediate sparse support stays within 32 labels, with at most 64 gates and 20 H/T/TDG factors. Out-of-budget circuits fail closed; this is not full V4. Sampling uses a 32-bit finite grid. The linked-byte host verifier exercises this same freestanding user image with an independent probability oracle; native boot acceptance checks `NX02:RUST_SPARSE_RING3_PASS`.
- 250,000 independent width-40 preparations = ten million logical slots, not ten million coherently entangled qubits.
- Separate ring-3 code/data mappings, own CR3 and NX, stack guard, timer interrupts, cooperative batch scheduler.
- ATA two-slot CRC journal, tested corrupted-newest rollback and cold restart. The new check independently replays the bounded GHZ40 prefix before accepting a persisted record, rejecting CRC-valid false counts, PRNG state or hash; the hosted acceptance also exercises a CRC-valid false latest record. The ABI-2 journal remains specific to the fixed GHZ40 preset, not arbitrary applications or a cryptographic trust boundary.
- Mathematical cross-check: 100 randomized small circuits, 1,500 exact outcomes, three rejected malformed cases.
- Hosted boot checks: independent value/hash parity, blocked kernel-read and NX data-execution probes, mouse/keyboard, console, checkpoint and actual framebuffer capture.
- Rust local multi-process reference (separate from the native sparse executor): deterministic disjoint PRNG ranges with logarithmic jump-ahead, strict aggregation and replay. Native CPU, no external dependencies. It covers the width-40 biased GHZ stream only.

```sh
rustc --edition=2021 -O --test research/nexus-os/v02/rust/stream.rs -o /tmp/nexus-stream-tests
/tmp/nexus-stream-tests
rustc --edition=2021 -O research/nexus-os/v02/rust/stream.rs -o /tmp/nexus-stream
/tmp/nexus-stream coordinate 250000 4
/tmp/nexus-stream coordinate 25000000 4
```

The latter performs one billion independent logical slots (25 million width-40 preparations). This particular multi-process Rust stream worker runs on the hosted classical OS, not inside NEXUS-QOS. The distinct no_std sparse gate executor is linked into the native isolated user image. Timings separate multi-process dispatch/aggregation and serial execution; replay is extra work. No quantum advantage or general classical speed superiority is claimed.

## Remaining
Full native V4 and arbitrary application/CPython loading; general process/virtual-memory management, preemptive scheduling and security audit; general desktop window manager; actual VMware boot; network-distributed execution; actual GPU/QPU integration and physical measurements; benchmark comparisons with equivalent classical algorithms. Existing hosted V4 GPU paths are preserved but not a native driver.

Hosted verification: [native v0.2 workflow](https://github.com/psalmprax/axiom-loop/actions/workflows/nexus-os-v02.yml).

## FHD mission control (native compositor refresh)

The guest now prefers a **1920x1080** graphics output protocol mode at UEFI startup, with 16:9 priority and bounded fallback modes. The renderer draws a real 1920x1080 framebuffer with an OFL Inter / DejaVu Sans Mono antialiased atlas. Smaller firmware modes are letterboxed and bilinearly filtered; the identical viewport drives pointer hit-testing. This is a startup mode preference, not a dynamic-resize or VMware graphics driver. The existing renderer source is preserved; `desktop_fhd.c` is the active native compositor.

- Five workspaces plus an overlay; actual source-derived gate trace with explicit GHZ fanout folding. Circuit tab A/B/C selects GHZ, Bell or phase job and displays all actual terminal outcomes. The chart compares observed finite-grid counts to the rounded ideal cyclotomic probabilities. No invented measurements.
- Independent stream slots = preparations times template width, **not** simultaneously coherent qubits. The 40-wire GHZ preset and separate successful bounded 64-wire Rust sparse probe are explicitly distinct. No physical QPU, GPU backend or hardware QEC validation is claimed.
- Keyboard and mouse controls remain native. Keys 1–5 switch workspace, A–C select circuit job, P pause/resume, R rerun, S save, L recover, T console and Esc close. The console is a read-only status view; the source panel is not an editor.
- `test_desktop.c` executes the real compositor and native preset math on the host for FHD/fallback visual preflight. It is not a VM boot. Hosted QEMU acceptance captures all five actual guest workspaces, the three circuit jobs, modal console, semantic mouse navigation, recovery, full native distributions, and original Rust isolation/checkpoint tests. VMware VMX and VMDK packaging is provided; actual VMware execution is not validated.
- Regenerate font atlas with `python tools/font.py kernel/font.b64 --base64-gzip --interdir <Inter-font-directory> --monodir <DejaVu-font-directory>` from this directory. Inter OFL and DejaVu licensing are supplied separately.

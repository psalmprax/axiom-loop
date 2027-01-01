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

## Native file services, terminal and bounded file-loaded execution

This research increment links a **separate freestanding Rust kernel service crate**, leaving the previously verified Rust sparse user image unchanged. A checked single-user-data-page copy capability refuses zero length, overflow, cross-page, code, stack and kernel ranges. The kernel verifies immutable gate/source job metadata, monotonic counts, status, exact output total and cookie on each user return. An additional process runs file-loaded programs in its own ring-3 address space. The Rust kernel service uses explicitly relocated GOT slots and compact reachable sections, preserving the original PE relocation and size guards.

The Rust **flat file service** stores two CRC-validated copy-on-write banks on the dedicated primary IDE slave, sectors 3–36. Journal identity and data remain sectors 0–2; FS callbacks refuse all other sectors and revalidate the dedicated disk before access. Virgin media alone can format. Each payload is at most 960 bytes and names at most 31 ASCII characters (plus leading `/`); seven ordinary files plus a reserved optimizer checkpoint fit the eight-entry volume. No hierarchical/POSIX filesystem, general VFS, adversarial media authentication, or access to host files is supplied. Open **Files** with key 6. Click a file row to preview its actual content. Open **Terminal** with key 5, Enter to edit a command, Enter to execute, Esc to cancel. Implemented commands: `help`, `ls`, `create /name`, `write /name TEXT`, `read /name`, `rename /old /new`, `delete /name`, `example /demo.nq`, `run /demo.nq`, `qec`, `mount` (non-destructive remount). Raw input is bounded; overflow and trailing argument violations are refused. The source view is a preview, not a general editor or shell.

The no-std NEXUS-Q parser accepts a bounded subset with all thirteen listed gate opcodes, width up to 64 and expanded gate count up to 64. File source is capped by the file service; guest execution further limits streams to 250,000 independent preparations, H/T/TDG denominator-growth gates to 20, and runtime sparse intermediate support to 32. Dense full-terminal distribution and fixed-seed trace comparisons permit optimization promotion **only for at most five wires** and a strict gate reduction; the exact compiler itself separately verifies whole-unitary rewrite certificates. Unsupported source and execution are refused. A single reserved receipt preserves the last source fingerprint, exact original and candidate descriptors, source-and-user-image build SHA-256, decision and native result. On repeat or cold restart, matching descriptor bytes and checkpoint integrity allow skipping duplicate comparison runs while the chosen program is re-executed and hash checked. FNV/CRC are integrity/cache keys, not malicious-storage authentication. No universal recursive improvement or arbitrary V4/executable admission is claimed.

The guest Rust QEC probe reproduces the archived terminal-only repetition model n=7 exact risk 122956/268435456. A raw span candidate checks the same exact decisions/risk with 1,021 vs 2,432 state visits; the conservative adaptive default retains dense at this size. No physical QPU or hardware error-rate improvement is claimed. Larger independent bounded selected-location circuit subset tests run on the host. See `rust/QEC-EXACT.md`.

Separate **host-only** distributed TCP service and optional Python client are runnable, with exact workload verification, authenticated bounded local messages, disjoint workers, resume and failure controls. Host local remains default; measured network timing does not establish a robust speed advantage. This is not a guest TCP/NIC driver or native Python. The host optimizer fleet performs actual four-track bounded incremental campaigns with atomic anchored resume, independently verified candidate admission, rejected proposals and no production default change; see `DISTRIBUTED_HOST.md` and `HOST_OPTIMIZER.md`. Physical GPU/QPU, native CPython, true arbitrary V4 loader, general filesystem, actual VMware execution and universal fault tolerance remain outstanding.

## Native desktop shell and NQL language expansion

The default desktop now has actual independently framed app windows, an original wallpaper, launcher, dock and desktop shortcuts, native mouse/keyboard focus, title drag, resize, maximize/restore, minimize and close. F11 restores the preserved full-screen scientific workspace. Files supports actual bounded single-line text edit/save and direct Run against native file content. See `DESKTOP_SHELL.md` for controls and artwork provenance.

NQL adds a typed exact bounded native Rust classical evaluator (integer/rational/Boolean, vectors/matrices, control flow) and a native typed circuit/field objective planning frontend. Classical source runs as a kernel service, not a ring-3 quantum job. Native objective proposals are never claimed APEDP-certified inside the guest: full phase-sensitive proof-producing objective discovery, GF(4096) exact algorithm synthesis and Python/OpenQASM developer interoperability run on the separate verified host tools. See `CLASSICAL_NQL.md`, `OBJECTIVE_LANGUAGE.md`, `OBJECTIVE-FIELD.md` and `DEVELOPER_WORKSPACE.md`.

## Scientific acceleration

Use `python -m axiom_loop.nexusq scientific --capabilities` and the bounded typed examples under `examples/scientific/`; `SCIENTIFIC_ACCELERATION.md` describes actual host Rust CPU kernels, independent exact verification, source pins, retention/abstention, and the native guest `science`/`simulate` commands. Symbolic repetitions are independent ideal preparations, not a simultaneous quantum state or physical hardware.

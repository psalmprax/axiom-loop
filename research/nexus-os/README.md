# NEXUS-QOS native OS and language — 0.1

This increment implements the first **hosted language** and **original native kernel bootstrap** from the master specification (1 January 2027). It is based on AXIOM-LOOP VQC V4 `353e252059c94f8562b8bda0b45afdecb5ec1577`. Existing V4 engines and all companion repositories are unchanged. No competition decoder, physical QPU results or research thresholds have been replaced.

## Two execution tracks (important)

- **Hosted NEXUS-Q** runs on existing CPython/Linux, lowers a typed program into the V4 exact simulator, and offers a local graphical Studio. The quantum engine is the existing mathematical V4 CPU engine. No native OS boot is required.
- **Native NEXUS-KERNEL** is a freestanding original x86-64 kernel bootstrap, currently written in C because the initial build environment has GCC/binutils rather than Rust. UEFI provides boot and graphics discovery. After successful `ExitBootServices`, the kernel uses its own reserved 64-page physical arena, performs allocation/exhaustion/reuse and framebuffer drawing, logs witnesses via serial, and halts. It does **not** yet run a user-space scheduler, Python, the V4 engine, or a full interactive desktop. It is not a Linux kernel or a Windows clone. It relies on inherited firmware page tables and stack; it does not yet reclaim firmware memory, provide interrupt/exception handling or isolate user processes.

## Hosted language

Grammar (whitespace and line `//` comments permitted):

```text
program     ::= quantum fn NAME ( ) [ -> bits [ INT ] ] { alloc stmt* terminal }
alloc       ::= NAME = qubits [ INT ] ( ) ;
stmt        ::= GATE ( wire [, wire]* ) ; | for NAME in INT .. INT { stmt+ }
wire        ::= REGISTER [ INT | LOOP_VARIABLE ]
terminal    ::= return measure ( REGISTER ) ;
              | ENSEMBLE = repeat_independent ( REGISTER , copies = INT ) ; execute_stream ( ENSEMBLE ) ;
```

Only one clean register per program, width 1–64; bounded constant half-open loops, no implicit cloning, no wire aliasing within an operation, no operations after measurement/stream consumption, exact supported gates H/X/Y/Z/S/SDG/T/TDG/CX/CZ/SWAP/CCX/CCZ. No classical general-purpose functions, arbitrary-angle rotations, mid-circuit measurement, mixed-state reset, quantum conditional control, finite-field syntax, `discover` syntax, or native machine-code generation yet. Repeated preparations are independent; the width limit is an upper admission bound, not a guarantee of affordable exact simulation of every 64-qubit circuit. Support limits can reject a circuit. `nexus-q/0.1` IR explicitly records zero initial state, terminal Z readout, wire-zero LSB and repeat count. All deserialized IR is revalidated. Numerical inputs and token/loop/gate/stream budgets fail closed. No `eval` or arbitrary code execution.

### Reproduce

From the AXIOM-LOOP root with Python 3.12 and these exact companion pins on the import path:

| Companion | Commit |
|---|---|
| AXIOM-GTC | `48bdba63f2eef0767a376922ddfc889f42065448` |
| APEDP (science) | `5816c65833db903f9b93568b71e165eb7bf28f36` |

Install pinned requirements from `research/nexus-qec/r9/requirements.txt` and `pytest==9.2.0`; for existing sibling checkouts set `PYTHONPATH="$PWD:$PWD/../axiom-gtc/src:$PWD/../science"`. Do not replace managed system Python. The hosted graphical app is an original local browser interface, not the native kernel framebuffer.

```sh
python -m axiom_loop.nexusq capabilities
python -m axiom_loop.nexusq compile research/nexus-os/examples/bell.nq > bell.json
python -m axiom_loop.nexusq run bell.json --ir --shots 1024 --seed 7 --certify
python -m axiom_loop.nexusq optimize research/nexus-os/examples/bell.nq
python -m axiom_loop.nexusq export-qasm research/nexus-os/examples/bell.nq > bell.qasm
python -m axiom_loop.nexusq import-qasm bell.qasm > qasm.json
python -m axiom_loop.nexusq run research/nexus-os/examples/stream_10m.nq --seed 42
python -m axiom_loop.nexusq studio --port 8751
```

Open `http://127.0.0.1:8751` on the same host. The Studio can load examples, compile typed IR, replay inverse-cancellation proofs, run bounded jobs, show actual counts and evidence JSON. It binds only to loopback, uses strict Host/Origin/token checks, permits one job at a time, and limits interactive runs to 10M independent slots. It does not expose a remotely accessible service or secure multi-user OS. OpenQASM 3 import/export supports only the closed register/gate/final-measurement subset; CCZ export uses H/CCX/H; independent stream metadata cannot be silently exported as a single preparation.

### Python interoperability

```python
from axiom_loop.nexusq import compile_source, execute
program = compile_source(open('research/nexus-os/examples/bell.nq').read())
receipt = execute(program, shots=1024, seed=7, certify=True)
assert receipt['certificate']['status'] == 'passed'
print(receipt['counts'])
```

`execute` records model, component sizes, seed/batch, slots, actual output-byte digest, timing, bounded histogram and explicit independent certificate status. Histograms with over 4096 distinct outcomes are omitted, not truncated and mislabeled. The digest is an integrity identifier, not authentication. APEDP certification is an independent exact check of the terminal Z probabilities for at most 8 wires and 4096 lowered gates; not a certificate of full phase equivalence. Y, SWAP, CCX and CCZ lower to the supported reference gate set through explicit exact identities (Qiskit operator comparisons exercise these lowerings separately). The optimizer uses adjacent inverse cancellation only; the proof binds original and final IR, independently replays each adjacent deletion, checks retained indices and interface, and uses exact full-unitary identities; independent Qiskit full-matrix tests check random held-out bounded instances. It does not claim general optimality or recursive self-improvement.

### Measured experiments

See `evidence/language-benchmark*.json` for actual host timings. Both 10M and 1B experiments execute a width-40 biased GHZ preparation 250,000 and 25,000,000 times respectively; the native C and fallback paths independently match direct V4 same-seed, same-batch output digest. Zero nonzero/non-all-ones words, 36,719 and 3,660,444 all-ones words respectively. The 1B experiment hashes 200 MB (8-byte words), with 2 MB maximum output array per 250,000 preparation batch. This is **not** a billion coherently entangled or simultaneously resident qubits and not physical quantum acceleration. Total wall time includes compile and receipt accounting, direct streaming has different overhead. No performance superiority claim over classical computation.

## Native image

```sh
make -C research/nexus-os/kernel BUILD=/tmp/nexus-kernel
python research/nexus-os/image.py /tmp/nexus-kernel/BOOTX64.EFI /tmp/nexus-vm
```

Outputs: `BOOTX64.EFI` (relocatable x86-64 EFI application), `NEXUS-KERNEL-flat.vmdk` (70 MiB GPT/FAT32 EFI system disk), `NEXUS-KERNEL.vmdk` (monolithicFlat descriptor), `NEXUS-KERNEL.vmx` (VMware x86-64 EFI VM config with 256 MiB RAM, 1 CPU, no network), `manifest.json` (hashes). Source is built twice and PE bytes compared. Independent reader verifies protective MBR, both GPT CRCs/tables, mirrored FAT32, directory and reconstructed EFI payload. Host C tests exercise actual arena routines, memory-map reservation validation and clipped framebuffer pixel drawing; they do not prove EFI boot or device behavior.

**VMware trial (not verified locally):** extract all files to the same folder (do not rename the extent). Open the VMX in VMware Workstation/Fusion on x86-64 with EFI, Secure Boot disabled for this unsigned experimental image, no network. Use a disposable VM, not production hardware. Check `nexus-serial.log` and the display. Expected ordered markers: EFI_ENTRY, EXIT_BOOT_SERVICES_OK, ALLOCATOR_PASS, FRAMEBUFFER_DRAWN, KERNEL_READY. The kernel halts intentionally rather than offering login. Power off the VM when finished. Do not boot this as a bare-metal OS. Actual cold boot, VMware graphics and hardware compatibility remain pending until observed; disk format validation is not boot validation.

### Emulator acceptance

The new workflow `nexus-os-v01.yml` performs independent QEMU disk format comparison, boots an OVMF VM, checks the exact markers and three expected framebuffer pixels through QMP, and archives both serial trace and screenshot. It also reruns all VQC V1–V4 and language tests in native and fallback modes. Locally no QEMU or OVMF binaries were available; hosted results must be retrieved before asserting actual boot. Even a QEMU success is not a VMware success. Rust bootstrap remains a later explicitly chosen implementation track; the current C bootstrap is original.

## Workstream coverage

| Workstreams | 0.1 outcome |
|---|---|
| OS01 | Full bootable Linux reference appliance not yet made |
| OS02 | Hosted execution interface with versioned receipts; persistence across restart pending |
| OS03 | Reused pinned GTC/APEDP; full five-repo live acceptance not rerun here |
| OS04 | Bounded local job lock, explicit resource cap; distributed/fair scheduler/leases pending |
| OS05 | Graphical Studio with real V4 operations; native interactive desktop pending |
| OS06 | Deterministic receipt/manifest integrity; checkpoint/restore service pending |
| OS07 | Strict supported OpenQASM 3 subset |
| OS08 | CPU bounded independent stream; distributed execution pending |
| OS09 | Native framebuffer and host tests; real GPU/VMware display pending |
| OS10 | Independently replayable exact local rewrites; autonomous discovery service pending |
| OS11 | Physical QPU connection pending |
| OS12 | VMDK/VMX built and format-verified; VMware import/boot/OVA pending |
| NK01 | Original UEFI bootstrap built; QEMU/VMware boot acceptance separately required |
| NK02 | Serial/UEFI handover path; interrupts, exception and timer handling pending |
| NK03 | Reserved physical page arena, validated allocation and bounds; own virtual pages pending |
| NK04–05 | Process/thread scheduler, syscall isolation pending |
| NK06–07 | Native quantum memory/quantum-aware scheduler pending (V4 hosted only) |
| NK08–09 | Native filesystem, input/network/storage drivers pending |
| NK10 | Native framebuffer routines; window manager and input pending |
| NK11–12 | POSIX/C runtime and native CPython port pending |
| NK13 | Shared hosted typed IR; native V4 service/IPC pending |
| NK14–15 | Native accelerator/QPU and proof-gated kernel optimization pending |
| NK16 | Native disk/VMX delivered, boot acceptance pending |
| NQL01–02 | Versioned executable grammar, bounded parser and diagnostics |
| NQL03–04 | Register-width/arity/alias/lifetime rules; rich classical/mixed-state types pending |
| NQL05–06 | Typed immutable circuit IR and direct V4 adapter; general FF/REV/CIRC lowering pending |
| NQL07 | Exact proof replay for local adjacent inverse cancellation |
| NQL08 | No general objective-driven synthesis syntax; bounded cancellation only |
| NQL09 | Python hosted module/CLI |
| NQL10 | Native execution pending |
| NQL11 | Verified restricted QASM interchange |
| NQL12 | Existing native C V4 execution exercised; direct language-native and GPU compilation pending |
| NQL13–14 | Physical QPU backend and equal-budget autonomous compiler improvement pending |
| NQL15 | Supported gate primitives only; broader scientific standard library pending |
| NQL16 | Local graphical IDE and receipts; step debugger pending |

M1 hosted language MVP implemented. M2 native boot artifacts implemented, actual boot and native OS completeness explicitly gated. M3–M8 remain incremental milestones, not assumed complete by 0.1.

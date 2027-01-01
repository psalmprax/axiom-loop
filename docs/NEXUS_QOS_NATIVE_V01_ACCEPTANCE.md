# NEXUS-QOS native kernel and NEXUS-Q — v0.1 acceptance

1 January 2027. Source checkpoint: [`3d4534392903b4c3bb29b3782b76379506bccf92`](https://github.com/psalmprax/axiom-loop/commit/3d4534392903b4c3bb29b3782b76379506bccf92). It is derived from the verified V4 stage checkpoint `353e252059c94f8562b8bda0b45afdecb5ec1577`.

## Actual verification

[Hosted acceptance run 53102103020](https://github.com/psalmprax/axiom-loop/actions/runs/53102103020) completed successfully, both `language-and-v4` and `native-boot`. The first run exposed a VMDK duplicate-extent interpretation defect; the corrected standard extent description was independently read as one 70 MiB extent and `qemu-img compare` reported identical raw and VMDK images. The final workflow reproduced EFI bytes with the same toolchain and independently checked the full native boot path.

Language regression (local): native CPU 229 passed; fallback 227 passed, 2 native-only skips. Includes 80 new tests: malformed syntax/IR and resource budgets, independent exact APEDP probabilities, Qiskit full-unitary gate lowering and cancellation comparisons, QASM subset interchange, HTTP authorization, native memory/framebuffer host tests and image corruption rejection. Host graphical Studio browser rendering was not tested because the Chromium wrapper's binary was missing; HTTP job interactions and JS syntax were tested. Hosted language job passed both test modes and the stream benchmark.

## Native kernel boot witness

QEMU TCG, OVMF, x86-64, 256 MiB VM, one vCPU; real framebuffer of 1280 × 800. The retrieved hosted trace contained the following ordered serial witnesses:

```text
NEXUS:EFI_ENTRY
NEXUS:EXIT_BOOT_SERVICES_OK
NEXUS:ALLOCATOR_PASS
NEXUS:FRAMEBUFFER_DRAWN
NEXUS:KERNEL_READY
```

The actual screenshot was retrieved, decoded, and inspected; native title, UEFI exit, green memory-test pass, 64 reserved pages and VQC userspace not loaded are visible. Independent QMP smoke checks verified three native palette pixels. This is a genuine boot of the **original C/UEFI kernel bootstrap** in QEMU, not a Linux desktop, not a native quantum-runtime result, and not an observed VMware boot. The initial Rust design was changed to C for the available toolchain. The kernel uses inherited UEFI page tables and stack, a reserved physical arena and static framebuffer; no interrupts, isolated processes, scheduler, filesystem, native CPython or V4 service are loaded yet.

The exact tested [native VM and evidence artifact](https://github.com/psalmprax/axiom-loop/actions/runs/53102103020/artifacts/18387086475) contains EFI binary, 70 MiB flat VMDK extent, descriptor, VMX, hashes, native boot JSON, serial and framebuffer. Original hosted archive SHA-256 `2e582649e2cc72e7c4256422865f30201449efa3dc9e6809d55bd8bc810fa12a`; all extracted VM file hashes were checked against its manifest. GitHub artifact retention is finite; the user-facing durable VMware trial package contains the same verified binaries and original receipts. No raw image is required in Git history; build instructions are source controlled.

## NEXUS-Q execution on Linux host, not native guest

| Workload | Template | Preparations | Invalid GHZ words | Native C path end-to-end wall | Direct V4 output |
|---|---:|---:|---:|---:|---|
| 10M | 40 | 250,000 | 0 | 0.069414 s | exact digest parity |
| 1B | 40 | 25,000,000 | 0 | 0.513570 s | exact digest parity |

2 MB maximum output array per batch; 1B hashes 200 MB of sampled output. All-one counts 36,719 and 3,660,444. Original receipts: `research/nexus-os/evidence/language-benchmark-native.json`, fallback receipt separately. These are structured independent preparations, not a globally entangled billion-qubit state, and not physical quantum advantage. V4 GPU/QPU, DQI scores, QEC and companion research results were not newly verified here.

## Remaining gate

M1 hosted language MVP passed. M2 original kernel boot/graphics passed under emulator; actual VMware target validation is outstanding. Version 0.1 intentionally halts after startup self-test. A VMware reference Linux operating system, original native interactive graphical desktop, user-level runtime, system calls and isolation, Python port, distributed jobs, persistent checkpoint/recovery and actual GPU/QPU are subsequent objectives. This increment preserves the existing runtime and verified research evidence; it does not certify the full 44-workstream plan.

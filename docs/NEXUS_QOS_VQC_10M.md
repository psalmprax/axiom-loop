# NEXUS-QOS VQC-10M — Virtual Quantum Computer and Graphical Operating Environment

**Design revision:** 1.1 | **Date:** 2027-01-01 | **Status:** first bounded 10M active-slot CPU runtime implemented and tested; complete VMware OS appliance remains unbuilt. See [runtime and benchmark evidence](../research/nexus-vqc/v1/README.md) and [1B scale design](NEXUS_QOS_VQC_1B.md).

## 1. Research baseline and objectives

Build a bootable, portable VMware virtual quantum computing appliance with a complete graphical desktop, a native quantum runtime, a virtual quantum processing unit (vQPU), deterministic memory management, a compiler, QEC, research control, and adapters for real QPUs.

The 10-million logical-memory research target is the origin of this proposal. Our earlier distance-51 modeled upper bound of 0.000000630055% for the specified 10-million-memory workload is a historical model result, not a measurement of a physical machine, not a demonstrated simultaneous entangled register, and not an error guarantee for this appliance. The VQC-10M design targets **10,000,000 addressable logical slots**; it must report active allocations, resident simulation state, distinct workload jobs, physical-resource estimates and actual device qubits separately.

R14 provides the existing bounded research foundation. See [R14 documentation](../research/nexus-qec/r14/README.md) at commit ff7bd670bbb11f9f73607db70212cc5e2d37207e. R14 measured 40,000 matching incremental syndrome updates, 19.48–28.76x incremental syndrome speedup, 58.42–64.96x selected rank-one full posterior updates, exact structured 256-qubit simulation, 64-qubit structured MPS simulation, and 29/29 targeted regression tests. The 6.19% relative reduction in simulated failures for the guarded common layout is conditional on the declared noise models and pilot costs. None of these metrics establishes a physical 10M processor or unrestricted large-state simulation.

## 2. System architecture

```mermaid
flowchart TD
    HOST[Physical host: CPU, memory, storage, optional GPU] --> VM[VMware virtualization]
    VM --> OS[Ubuntu Linux guest and KDE Plasma]
    OS --> GUI[NEXUS-QOS desktop and quantum applications]
    GUI --> API[Authenticated local quantum runtime API]
    API --> S[Job scheduler and virtual qubit manager]
    S --> COMP[FF/REV/CIRC and quantum compiler]
    COMP --> EXEC[Execution portfolio]
    EXEC --> CPU[CPU exact / stabilizer / sparse / MPS / QEC]
    EXEC --> GPU[Optional verified GPU compute backend]
    EXEC --> QPU[Authorized remote physical QPU adapter]
    S --> LOOP[AXIOM-LOOP research state and evidence]
    LOOP --> COMP
    EXEC --> CHECK[APEDP independent certificates]
    CHECK --> LOOP
    EXEC --> NOISE[MAG-GRAV noise and calibration]
    NOISE --> LOOP
```

Linux owns the guest operating-system facilities: process isolation, drivers, memory, networking, file systems, desktop login and package management. NEXUS-QOS adds quantum-specific user-space services and applications, not a replacement Linux kernel. A future native quantum device driver is optional; the MVP uses a versioned local API instead of pretending that the virtual graphics adapter is a QPU.

| Component | Role |
|---|---|
| AXIOM-LOOP | Persistent research controller, evidence admission, resource allocation, reproducible checkpoints |
| SCIENTIA-X | Program/circuit synthesis, XOR processor generation, candidate generation |
| AXIOM-GTC | Exact Clifford+T, tensor factorization, numerical and native kernels, QEC decoding |
| APEDP | Independent certificate validation, symbolic and numerical cross-checks, falsification |
| MAG-GRAV | Physics/noise models, causal pilot feedback and adaptive layout recommendations |
| NEXUS-QOS | Runtime integration, allocator, policy, queue, execution/provenance, desktop applications |

Synchronize companion commits with the tested repository pins. Preserve historical evidence and distinguish research candidates from admitted production policies.

## 3. Virtual quantum memory and execution

A 10M-address namespace is not 10M general-state qubits. Use 64-bit generation-tagged handles with allocation ownership and stale-handle rejection, paged metadata, lazy allocation, per-component simulation state, and bounded admission. Track entanglement components and explicit classical measurement dependencies. Allocation of an unused address must not materialize amplitudes. Releasing a live entangled qubit must declare measurement, reset, trace-out or approved uncomputation semantics; never silently discard coherence. No cloning of arbitrary unknown state.

Execution dispatch must report mode and limitations:

| Backend | Exactness / scope |
|---|---|
| Basis/permutation | Exact supported reversible classical operations |
| Stabilizer / sparse Pauli frame | Exact supported Clifford operations within resource bounds |
| Factored exact Clifford+T | Exact when factor/support growth remains bounded |
| MPS/tensor network | Exact for suitable bounded representations; approximations carry declared truncation/error accounting |
| Small dense statevector | Exact up to numerical precision and explicitly capped by available RAM |
| QEC analytical/Monte Carlo | Model-specific logical error estimates, seeds and confidence bounds; not a statevector |
| GPU | Actual enabled-device measurements only; no fabricated acceleration |
| Remote QPU | Provider/target-calibration-dependent physical jobs, explicit authorization and attested receipts where available |

Generic pure-state storage scales as 2^n complex amplitudes. Complex128 uses 16 bytes per amplitude, so 10M general entangled qubits are not simulable on an ordinary host. For illustration, 16 bytes of metadata per virtual slot would require about 160 MB (decimal) before allocator, process, simulator and OS overhead; actual representation must be measured. A 10M independent product-state model containing two complex128 amplitudes per slot would alone use 320 MB before metadata; it cannot represent generic entanglement.

Never silently replace an oversized exact computation with an approximate one. Predict resource cost, reject or explicitly negotiate an alternate mode, preserve diagnostics and verify any partitioning or circuit-cutting assumptions.

## 4. Graphical operating environment and design

### Desktop

Ubuntu 24.04 LTS guest with KDE Plasma 5/6 as provided by a pinned, supported distro package set. Use an original NEXUS-QOS visual identity: dark or light graphite, blue accents, readable typography, system tray, resizable windows, application launcher, taskbar, file explorer, settings, terminal, notifications, accessibility controls and keyboard shortcuts. The desktop should be familiar to a Windows user without copying Microsoft's visual assets or proprietary interface. Provide a standard browser, text editor, file manager and optional office tools; Windows application compatibility is not guaranteed.

### Native graphical quantum applications

| Application | Visual interaction |
|---|---|
| Quantum Desktop / Control Center | System overview, backend status, running jobs, active vs addressable logical slots, resource use, explicit simulator/QPU mode |
| Circuit Studio | Drag/drop gates, qubit wires, measurement and classical controls, QASM/QPY import/export, circuit resource estimates, undo/redo and error messages |
| Quantum Memory Explorer | Hierarchical ranges and paged/demand-rendered address grid; allocation owner and status; measured state when lawful/available; entanglement-component summaries |
| Quantum Architecture Designer | Interactive connectivity graph, route visualization, code geometry, layouts and gate schedules |
| QEC Observatory | Syndrome heatmaps, detection-event clusters, logical failures, confidence intervals, noise model and decoder comparison |
| Quantum State Viewer | Bloch spheres for single-qubit reduced states, probabilities, correlations, entanglement summaries, tensor graph; do not pretend arbitrary amplitudes can be inspected on a physical QPU |
| Autonomous Research Console | Candidate lineage, search budget, verification status, accepted/rejected evidence, pause/resume, checkpoint export |
| Hardware Lab | Calibration freshness, noise fits, simulated device layout, authorized physical jobs, shot counts, provenance |
| Experiment and File Manager | Projects, import/export, circuit binaries, audit records, experiment reports |
| Performance Monitor | CPU, system RAM, virtual GPU rendering, optional compute GPU, logical state size, queue length and real timings |

No full 10M-cell DOM or canvas render. Use viewport virtualization, server-side summaries and hierarchical drill-down; label aggregate/estimated state. Preserve numerical precision and provenance in CSV/JSON exports. Use separate indicators for "simulated", "modeled", "physical job" and "unverified"; a GUI must not present model predictions as measurements.

Proposed GUI implementation: Qt/PySide plus Qt Quick or a local web frontend, selected after a performance prototype. The standard desktop uses KDE; the quantum applications communicate with a permissioned local runtime IPC/HTTP interface, not direct uncontrolled access to memory or hardware. GUI and headless CLI/API share the same validation, authorization, state and admission services.

### Graphics and GPU computation are distinct

VMware SVGA virtual graphics can render the desktop, charts, interactive graphs, and supported 3D/OpenGL visualizations using a compatible guest driver and host settings. Configure compatible virtual hardware, install open-vm-tools-desktop and distro graphics packages, test display resize, input, and optional 3D acceleration. Software rendering remains a fallback. VMware Workstation 3D acceleration does not by itself expose CUDA or an unrestricted host compute GPU. Treat GPU compute as an independent capability; verify device enumeration, actual kernel execution, synchronization and numeric parity, using supported passthrough/remote GPU execution when available. Do not equate smooth graphical display with quantum speedup.

## 5. Initial appliance profile

| Item | Proposed development target |
|---|---|
| Guest | Ubuntu Linux 24.04 LTS, customized KDE Plasma desktop |
| vCPU | 8 (host permitting) |
| RAM | 32 GB (starting estimate, not a tested 10M workload requirement) |
| Disk | 100 GB expandable; monitor logs, benchmark artifacts and checkpoints |
| Desktop | KDE Plasma; independent app theme, software graphics fallback |
| Qubit namespace | 10,000,000 logical addresses |
| Deployment | VMware Workstation initially; ESXi compatibility separately verified |
| Export | OVA/OVF plus VMDK/native VM configuration where appropriate; SHA-256 manifest |
| Hardware adapter | CPU default, optional verified GPU and separately authorized remote QPU |

A proposed build pipeline uses an Ubuntu installation image with pinned package sources and dependencies, unattended guest provisioning, non-root services, a desktop launcher, automated smoke tests, configuration and checksum manifests. No hard-coded credentials, provider keys, model secrets or private experiments in a distributable image. Separate user data and reproducible system image. Before deployment verify licensing, guest/host resource limits, image integrity, application updates, restore and recovery.

## 6. Twelve implementation workstreams

| ID | Objective | Priority | Acceptance target (proposed, untested) |
|---|---|---|---|
| VQC-01 | Bootable OS appliance | P0 | Import and boot under VMware, log into functional desktop, reboot and recover |
| VQC-02 | 10M logical address space | P0 | Provision 10M unique valid handles; verify boundaries, alias rejection and generation integrity |
| VQC-03 | Sparse quantum allocator | P0 | Measure allocation, release, checkpoint, peak RSS and active-state growth at 10M namespace; no unsupported exact steps |
| VQC-04 | Compiler/runtime integration | P0 | Typed gate validation, executable supported circuits, exact/reference comparison and honest resource admission |
| VQC-05 | QEC and adaptive decoding | P0 | Independent replay of pinned R14 evidence, versioned models, fixed vs adaptive evaluation incl. pilots |
| VQC-06 | Distributed VM simulation | P1 | Partitionable benchmark with verified deterministic results, job/worker leases, bounded IPC overhead; no naive claim of shared global entanglement |
| VQC-07 | Desktop and management GUI | P1 | Working login, resize, keyboard/navigation, circuit edit/execute, 10M paginated explorer, graphical QEC and resource view; no mocked measurements |
| VQC-08 | Persistent experiment checkpoints | P0 | Atomic save, versioned receipts, verified restore, stale-head rejection and no duplicate completed work |
| VQC-09 | CPU/GPU/physical QPU | P1 | Backend capability enumeration; device-only GPU benchmarks and provider-authorized QPU runs; simulations explicitly marked |
| VQC-10 | Independent benchmarks | P0 | Live equal-budget test suite, baseline parity, exact/numerical errors, throughput/RSS/latency and scope |
| VQC-11 | Exportable VMware appliance | P0 | Reproducible build, import test, integrity manifest and operator guide; no secret material |
| VQC-12 | Autonomous incremental optimization | P0 | Reproducible proof-gated promotion on blind workloads, accounting for total compute and training/search overhead |

### Implementation sequence and independent gates

1. **Foundation:** runtime/memory API, namespace benchmark, supported exact modes, installer configuration, independent unit tests and GUI control-center skeleton.
2. **Functional appliance:** complete Linux desktop, circuit editor, backend integration, live memory explorer and checkpoint restore. Boot test must pass before calling it a VMware appliance.
3. **Research integration:** synchronized five-repository adapter, R14 replay, QEC visualizations, compiler and evidence-gated optimizer; disclose resource tradeoffs.
4. **Scale:** 10M address management and structured workload results, partitionable distributed test, measured UI responsiveness while tasks run, comparison to established simulators.
5. **Hardware and delivery:** optional GPU and authorized QPU validation, OVA/OVF/VMDK export plus import tests, integrity and operator documentation. Openly report unavailable hardware, not simulated hardware claims.

## 7. Benchmark and release policy

Publish raw timing, memory, confidence/error receipts, pinned source and environment, status and expected/observed outputs. The namespace count, independent memory trials, active qubits, maximally entangled component, simulated shot count, actual QPU physical qubits and logical code distance must be separate counters. The formerly quoted modeled 10M-memory bound must be independently regenerated under its exact assumptions before inclusion as a fresh result.

Do not claim 10M general logical-qubit computation, a 10M physical QPU, an operating system release, near-zero physical errors, or general RSI based on the architecture or screenshots. The original design revision created no executable. Revision 1.1 includes a tested CPU runtime and local graphical control center, not a boot-tested VM, ISO or OVA. Desktop/UI choices, 8 vCPU/32 GB/100 GB and release gates are design decisions subject to profiling and user approval.

## 8. V2 computational efficiency milestone

See [VQC-10M V2 adaptive runtime and benchmarks](../research/nexus-vqc/v2/README.md). Workloads remain bounded exact product Clifford and disjoint Bell components; V2 implements run/packed compression, batch interval compilation, native full materialization and adaptive fallback. Six final panels outperform the prior flat native CPU comparator, while independent optimized classical interval/packed references remain competitive or faster. No generic quantum advantage, VM deployment or 1B active-state claim.

## 9. Technical reference sources

- [VMware Workstation and Fusion overview](https://www.vmware.com/products/desktop-hypervisor/workstation-and-fusion)
- [KDE Plasma Handbook](https://docs.kde.org/stable_kf6/en/plasma-desktop/plasma-desktop/plasma-desktop.pdf)
- [Mesa VMware SVGA3D driver](https://docs.mesa3d.org/drivers/svga3d.html)
- [IBM Quantum simulation and debugging tools](https://quantum.cloud.ibm.com/docs/en/qiskit/debugging-tools)
- [AXIOM-QPU R14 verified research baseline](../research/nexus-qec/r14/README.md)

## 10. V3 factorized Clifford execution milestone

See [VQC V3 exact execution, independent verification and benchmark](../research/nexus-vqc/v3/README.md). V3 discovers circuit-connected components and canonical signed stabilizer states; supports independent repeated preparations with up to 64 qubits per template and arbitrary local X/Y/Z terminal measurements. Six 10M-slot workloads were materialized and independently validated. Warm RNG-inclusive throughput improved 44.72–189.75x versus Stim on these structured workloads; four of six workloads were faster than the strongest tested specialized classical comparator, with only modest wins on three and losses retained. These results remain classical structured simulation, do not establish universal quantum advantage, and do not establish a single ten-million-qubit entangled state. OS packaging and hardware validation are still separate.

## 11. V4 exact hybrid and one-billion-slot streaming milestone

See [VQC V4 exact hybrid execution](../research/nexus-vqc/v4/README.md). V4
combines V3 affine stabilizer execution with exact sparse tensor factors,
selective measurement-factor fusion and exact probability-translation
quotienting for Clifford+T/CCX/CCZ. Six 10M-slot workloads and an actual
1B-slot stream (25M independent 40-qubit non-Clifford preparations,
200MB materialized in 2MB output batches) were independently replayed.
A new exact prefix classifier and fixed structural dispatch improved
verified equal-wall-budget throughput by 15.884% against the previous
binary-search kernel; learned selection did not pass its stricter gate.
Compiler and QEC adapters are executable and bounded. GPU implementation
is unmeasured without an actual device. This is not a claim of a billion
simultaneously resident or globally entangled qubits, universal quantum
advantage, physical quantum performance, or a completed OS appliance.

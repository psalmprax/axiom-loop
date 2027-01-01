# NEXUS-QOS VQC-1B — billion-address scale design

2027-01-01. Architecture target, not a released billion-qubit simulator or physical machine.
This extends [VQC-10M](NEXUS_QOS_VQC_10M.md) and its [first runtime implementation and benchmarks](../research/nexus-vqc/v1/README.md).
The 10-million active-slot version is the first acceptance milestone; no promotion to one billion active qubits based on address-space size alone.

## Capacity versus execution

- One billion unique address positions fit in 30 bits. V1 uses 32-bit addresses with 32-bit non-reusing allocation generation tags, exposed as 64-bit handles. The generation limit is a hard rejection rather than wraparound; long-lived larger deployments need an extended lease/session version.
- V1 already accepts up to 1,000,000,000 address positions with lazy page allocation. Its benchmark tested the highest address (999,999,999) with **one** allocated slot. No 1B active allocation or calculation was performed.
- V1 exact fast state is a six-state product Clifford label or a label for one of four disjoint Bell components, not arbitrary superpositions or global entanglement. More general Clifford+T work runs in separate independently checked bounded jobs (8 qubits in this runtime). A 1B address namespace does not change this.
- Suggested staging: verify 10M live structured states, then 100M live structured states, then 1B on suitable infrastructure; test cross-partition jobs separately. No statistical logical-error guarantee carries over unchanged (even union bounds depend on number and dependency of events).
- A hypothetical occupancy bitmap needs 125 MB at 1B; 16-byte metadata example 16 GB; product complex128 amplitudes 32 GB. Current V1 9-byte resident page arrays would need 9 GB before page/index/allocator overhead and benchmark/reference state. A full dense product reference plus metadata needs at least 41 GB. A general statevector scales exponentially and remains infeasible.

## Architecture evolution

| Layer | 10M milestone | 1B milestone |
|---|---|---|
| Namespace | 10M active verified; sparse 1B far-end allocation | 1B many-leases allocation census, active and resident separate |
| Metadata | 64Ki-slot sparse pages; 9 bytes per resident slot | Hierarchical page directories, per-partition lease epochs, optional interval/bitmap compaction |
| Job scheduling | Single writer; GUI lock | Independent partition workers; durable lease protocol and deterministic event IDs |
| Quantum representation | Product Clifford states, disjoint Bell pairs, bounded exact isolated jobs | Expand supported structured components with explicit entanglement ownership and memory admission |
| Cross-partition gates | Not supported | Verified component migration/merge when feasible; reject oversized or unsupported state, no fake tensor partitioning |
| Checkpoint | Hash-bound atomic local snapshot | Chunk/Merkle inventory, content-addressed transfer and independently verified distributed restore |
| Desktop | Paged explorer, live control center | Aggregated occupancy, bounded drill-down, job scheduling visualization; never render 1B cells |
| Execution | CPU/native C, exact companion adapter | CPU/GPU/remote QPU portfolios with measured resource and correctness contracts |
| Research | Existing five-repo architecture with bounded GTC/APEDP bridge | Controlled proof-gated AXIOM-LOOP/SCIENTIA-X/GTC/APEDP/MAG-GRAV optimization, explicit total cost |

VMware initial development profile: 16–32 vCPU, 64–128 GB RAM, expandable 500 GB–1 TB disk for a candidate 1B structured workload including comparison and checkpoint headroom. These are engineering estimates, not measured demands. Prefer profiling and distributing independent workloads before increasing hardware. The guest OS remains Ubuntu/KDE with the same original desktop applications; underlying VM 3D graphics and compute GPU are separate capabilities.

## Scale gates

1. **10M:** actual allocation, all-address census, all-state reference comparison, 5M disjoint Bell pairs, exact bounded circuit reference, release/reuse, checkpoint/replay, GUI/API tests.
2. **100M:** measure resident array growth, many nonoverlapping leases, page churn, locality, throughput and checkpoint I/O; no failure or stale-handle alias; independently verify full state or a justified exact algebraic coverage plus randomized tests.
3. **1B:** stress 1B active allocated addresses in controlled supported workloads with calibrated resource admission (and reject insufficient RAM); across workers, validate no duplicated/dropped lease or event; demonstrate resume from partial worker failure.
4. **Scientific:** equal-budget best available classical baseline, error/approximation accounting, reproducible provenance, no unsupported performance superiority; hardware QEC claims require actual device evidence.
5. **VM delivery:** import and boot real VMware guest, verify desktop, end-to-end application, memory benchmark, snapshot recovery and OVA integrity; physical QPU access separately authorized.

The 10M and 1B targets are complementary. Start with the smallest implementation that measures actual functionality, retain a flat native classical comparator, and only expand the active workload count when the preceding scale gate passes.

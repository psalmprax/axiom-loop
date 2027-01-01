# NEXUS-QOS R9: exact scientific workstation increment

Base: merged stage efcfeff7499297a069e071aaeedcd93a436ebea2; the previous VM,
scientific dispatcher, compiler and QEC incumbents remain preserved. One
research PR, no direct stage changes.

## Native firmware
Scientific Studio is the seventh desktop application. It runs actual finite
integer matrix contraction, pure parameterized integer NQL, a local ring-3
example with exact independent-terminal factorization, and the existing
terminal-memory QEC witness. Discovery and recursive campaign controls
explicitly return HOST REQUIRED and never promote/execute a proposal without
the independent host checker. Mouse, keyboard, resize, clipping and old
desktop/file/editor/terminal behaviors are acceptance-tested. No physical
QPU, CPython, general executable loader or native TCP driver is claimed.

Terminal examples:
- `geometry /matrix.nq`, then `run /matrix.nq`: exact 8×8 matrix, batch8,
  512→72 multiplication-work proxy, all64 outputs separately dense-checked,
  setup and independent checking not included in that proxy.
- `parameter /formula.nq`, then `call /formula.nq 7 -3`: result −20.
  Checked i64, zero to eight arguments, finite pure integer syntax, no
  arbitrary call graph, loops or I/O in this new evaluator.
- `hardware`: actual CPUID, OS/XSTATE, and bounded virtual PCI config
  inventory. No MMIO or PCI data writes, device activation or calibration.
- `admit /sample.nq`: declared width≤4, all-to-all Clifford+T/CX target
  policy, not physical execution or hardware routing.
- `copy /a.txt /b.txt`, `stat /b.txt`, `snapshot`: atomic no-overwrite
  native user-file copy, exact content SHA256 metadata, bounded canonical
  snapshot digest. User create+data is now transactionally atomic, and
  optimizer metadata stays internally reserved. Snapshot is not a general
  filesystem or encrypted backup. Seven user files, 960 bytes each.

## Independent host research
- 112 fresh unplanted circuits, 85 exact Pareto promotions against the
  previous strongest portfolio; CCX122→118, gates1935→1612, logical
  depth1395→1113, T1747→1588, all ten protected metrics not worse. Search
  wall 11.37→20.89s; not a universal compiler speed claim. See
  r9_compiler/README.md. 336 declared target checks. Kernel target admission
  uses the exact same bounded ABI; signed-unitary host proof remains separate.
- CPU sidecar separate from frozen scientific router source, exact
  integer matrix and two-layer inference. Actual host 21 panels /448,512
  outputs; matched total median speedups dense4.435×, projective-dense1.645×,
  odd-tail2.603×, extreme2.253×. Narrow/sparse fallback, hardware feature
  and OS XSTATE gating. Full independent output replay costs separately
  reported; no general neural model, guest SIMD or GPU claim.
  Build and use `rust/geometry_cpu_harness.rs` to a separate shared library,
  then `python -m axiom_loop.nexusq.scientific.tensor_cpu_backend REQUEST OUTPUT --library LIB --source rust/geometry_cpu_base.rs`.
- 1,600 exact parameterized evaluator fixtures, 8,000 arithmetic operations,
  16 hostile refusals. Four actual scientific portfolio operations, 4 fresh
  then 4 replayed, one proposal-reuse promotion, restart with no duplicate
  work; corruption/stale and injected rollback controls. New source identity
  starts a distinct checkpoint lineage, existing evidence is unchanged.
- 1,904 independent filesystem process invocations, 720 random operations,
  178 exports, 124 boundary roundtrips, 29 adverse controls, 140 I/O,
  72 process-exit, 34 torn cuts. Atomic copy or create+data uses17-sector
  writes/2 flush vs34/4 old create-then-write, no half-created result.
  Model/regular-file test not physical power-loss certification.
- Native CPUID 48 feature cases, four PCI topologies, two null refusals,
  read-only guest capability test. PCI visibility is not physical access.

Evidence retained in evidence/ and r9_compiler/. Exact current runtime
artifacts and actual QEMU acceptance are produced by the existing NEXUS-QOS
workflow. VMware format packaging is not actual VMware runtime validation.
General OS services, native full scientific host portfolio, hardware-backed
QEC/actual quantum acceleration and arbitrary NQL are still incomplete.

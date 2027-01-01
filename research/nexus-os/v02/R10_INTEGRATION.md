# NEXUS-QOS R10 verified research workstation increment

Base exact previous PR15 commit cde344e87304d06e7a8400c5f195ff4e5f42dbaa.
R9 release, decoder and QEC incumbents, original user executor, frozen
scientific router and optimization source remain unchanged. Single existing
research PR, no direct stage changes.

## Native OS additions and actual guest acceptance

- Separate bounded hierarchical user volume at state sectors37..166
  (32 directories/files total, file size960 bytes, ASCII path max59,
  parent directories, atomic subtree rename, nonempty delete refused).
  Legacy flat sectors3..36 remain independent, checkpoint sectors1/2
  unchanged in scope; virgin format only, no destructive recovery.
  1,876 independently run cold native regular-file tests, 289 random
  operations, 658 fail/crash/torn cuts. Two independent bank CRCs and
  canonical hierarchy required. Full-bank65 writes/2 flush vs flat17/2,
  not claimed faster or physical-media fault proof. Native Explorer
  has volume switch, direct children, bounded search, six/page, true
  directory navigation, keyboard/mouse actions, direct responsive layout,
  exact file editor with compare-and-swap protection against stale saves.
- Native typed `control fn`: checked i64, parameters and lexical mutable
  locals, if/else, bounded half-open loops, explicit syntax/type/work/arithmetic
  refusal, no arbitrary calls, pointers or unbounded loops.
  1,721 fresh vectors,44,760 arithmetic comparisons,17,851 iterations and
  20 hostile controls with unchanged result buffers.
- Two preallocated isolated ring-3 dynamic queue slots, distinct user
  pagetables/data/stack, trusted bounded compiler output only, round-robin
  batches, pause/resume/cancel, monotone IDs, clear user pages on terminal
  lifecycle, bounded retained results. 512 actual native C executor
  matched panels,1,280 batches,2,816 lifecycle/adverse controls. No POSIX
  process loader, arbitrary executable, process persistence or general
  multitasking guarantee. Native guest acceptance tests actual two-slot
  pause/submit/full/cancel/reuse/resume and exact output hashes/counts.
- Bounded native exact categorical QEC model checker reads user files
  (max12 combined detector/logical bits,64 locations,256 alternatives).
  Independent selected and dense whole-mass/decision replay. 129 cases,
  94,080 masses per backend,21,203 decisions,26 hostile refusals. Native
  example risk5182/10010; visits4185 vs12288. No physical QEC result or
  claim of speed including independent checker.
- Optional actual COM2 guest-to-host verified transport for bounded parity
  and independent GHZ40 preparation stream; host may invoke existing Rust
  multiprocess loopback workers, guest checks exact closed-form parity or
  every biased stream draw/count/hash. Fail-closed stale/wrong/timeout,
  no generic network stack or actual hardware QPU/accelerator driver.

Terminal: `v2mount`, `v2mkdir /project`, `v2create /project/a.txt hello`,
`v2read`, `v2write`, `v2stat`, `v2ls /project`, `v2rename`,
`v2delete`, `control /f.nq`, `call /f.nq 6`, `v2control /project/f.nq`,
`v2call /project/f.nq 6`, `v2example /project/sample.nq`,
`v2run /project/sample.nq`, `submit /sample.nq`, `v2submit`, `jobs`,
`cancel ID`, `result ID`, `v2qec-example /project/model.qec`,
`v2qecmodel /project/model.qec`, `offload N MASK`,
`offload-ghz PREPARATIONS`, `offload-status`.
Flat R9 commands remain available. Native optimization cache identity
changes deliberately with new code, so previous native cached execution
requires new verification; R10 hierarchical run never writes that flat
cache. Earlier source/checkpoints preserved; host exact lineage below.

## Additive host research

- R10 wider exact CPU sidecar up to 256×256 by batch512; certified i16
  packed or AVX2 i32→i64 with scalar fallback, bounded signed overflow
  checks and independent integer oracle. 42 panels1,283,715 exact
  outputs; 256×256×512 actual tiled-R9 matched total6.33× kernel/packing,
  1.26× including shared independent verification. Existing R9 projective
  route retained for structured cases. No general AI/model or guest/GPU
  acceleration claim. Separate CLI `tensor_wide_backend`.
- R10 cached exact compiler search:124 actual R9 identity fallback
  replays,19 additional strict Pareto wins; CCX123→121, T2026→1959,
  logical depth1422→1396; warm1.258× and cold1.177× observed compiler
  speedups. Full signed proof and ten metrics componentwise protected;
  bounded circuits only, no universal gate minimum or hardware speed.
- Actual copy-on-write R9→R10 host optimization lineage validates original
  exact source/manifest and ancestry, preserves immutable origin, separate
  active child. Four parent fresh operations, two separate processes
  independently replay2+2, third0 repeats, one proposal-reuse promotion,
  hostile stale/child/origin/history refused. No arbitrary cross-domain
  optimization claim.

R10 does not establish a general-purpose OS, physical quantum computer,
10M simultaneously coherent qubits, unrestricted language or actual
VMware execution. Native full-HD QEMU and independently verified host
receipts are required, not inferred from source or host-only tests.

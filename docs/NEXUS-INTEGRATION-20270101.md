# AXIOM-NEXUS integration and native checkpoint corrective review — 2027-01-01

This research branch reconciles the two real histories: AXIOM-LOOP stage
`c6574b7d3af0c30efd1efec7374f8bff7f90d5c6` and the previous research PR #10
head `f5d3ef57b34aee0eddc62b1383a4d70b3d7f1360`. The merge retains both
parents rather than rewriting the research branch or modifying stage. The
production NEXUS package/ledger and the later VQC V1–V4, R7–R14 evidence,
native desktop and language source now coexist in the same research tree.

## Reproduction contracts

The historical NEXUS orchestration source pins remain unchanged: they bind
frozen evidence, not the current companion branches. `scripts/research-project-pins.txt`
contains the four current stage source revisions used by existing VQC and QEC
integration. `scripts/research-pr-pins.txt` is a distinct immutable candidate
matrix. Run the new `NEXUS exact candidate companion integration` PR workflow
or check out the listed revisions independently and run:

```
python research/nexus-qec/verify.py --companions --pins scripts/research-pr-pins.txt --companion-root /absolute/path/to/companion/checkouts --archive-identity
(cd research/nexus-qec && python test_portability.py)
```

This checks content identities and pinned companion source/receipt agreement;
it does not turn a candidate commit into a stage merge. The already delivered
R6 bundle remains the full private restore point. The frozen fleet and lineage
receipts are unchanged. The portable checkout has a different engine,
dispatcher, and geometry adapter source identity and contains no SQLite
checkpoint databases. A new run needs a fresh identity and appropriate lineage;
an archived anchor is not authorization to resume in this changed tree.

## Local verification performed

- 509 frozen source and evidence entries; seven archived track anchors; four
  exact current-stage companion source/receipt checks: passed.
- R6 optimizer 5 tests, independent verifier 7 tests, lineage positive plus 7
  adverse controls, geometry 4 tests, decoder 3 tests, joint 3 tests and five
  certificate groups: passed. Two additional portability/pin guards passed.
- Native mathematical reference: 100 independent randomized circuits, 1,500
  exact outcomes, three rejected malformed cases and all three existing
  deterministic preset references matched.
- Combined NEXUS-Q and VQC V1–V4 regression at the pinned stage companion
  revisions: 227 passed, 2 optional native-only skips for fallback, then 229
  passed using locally compiled C acceleration libraries.
- The native journal now verifies the fixed biased GHZ40 deterministic prefix
  before accepting a persisted record. A recomputed valid CRC is insufficient
  to admit altered counts, PRNG state or hash. Hosted C controls passed, as did
  two independently identical EFI builds and structural image checks before
  the sparse execution extension. The ABI-2 journal remains fixed-preset only.

The native boot workflows now also run on research PRs, and cold recovery
acceptance includes both accidental CRC damage and a CRC-valid semantic
negative control. A physical VMware machine is not available in this
workspace: actual VMware, GPU, QPU, native CPython, general application
loading and network-distributed execution remain outside the verified contract.
The direct QEC numerical bounds remain independent-categorical terminal-memory
model bounds; no near-zero observed hardware error or arbitrary live-state
fault-tolerance guarantee is implied.

## Native Rust sparse execution increment

The new freestanding Rust executor extends the native isolated user image
beyond the original five-wire dense and recognized GHZ template paths. It
supports validated Clifford+T/CCX/CCZ gate lists on up to 64 wires if at every
step the sparse exact support stays within 32 labels (64 gates and 20 H/T/TDG
budget). The compiler/runtime still rejects out-of-domain work; arbitrary V4
semantics and a general real-time application loader are not yet provided.

The linked user binary was checked as an RX-only statically linked image and
executed directly in a hosted fixed-address mapping: 160 independent random
circuits including 80 wider than five, 401 exact outcome checks, 10,054
finite-grid samples, six rejected malformed/out-of-budget cases and legacy
dense/wide parity. The width-64 sparse probe used 4 peak support, two distinct
labels and 4,097 samples with counts 3,519/578, FNV64 14042694340160001841.
Two Rust tests passed. Combined Rust + checkpoint-integrity EFI rebuilt
byte-identically (local SHA-256 `e4cbdfe37ec1217c8f40856a891367e009ace3157f0f1f9f962dab7832c652a1`)
and disk structure verification passed. Evidence is retained in
`research/nexus-os/v02/evidence/sparse-reference.json` and
`research/nexus-os/v02/evidence/rust-sparse-image-build.json`. The local
linked-byte test is not a separate ring-3 boot; the PR native workflow has
an actual QEMU marker gate for that and the CRC-valid semantic rollback.

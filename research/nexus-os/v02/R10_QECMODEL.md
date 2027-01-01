# R10 bounded file-loaded QEC model service

Additive `qecmodel.rs` is a sibling of unchanged `qec.rs` (exact R9 PR15 source SHA256 `63d5b6b809d62e187cbb37180affd67e8d672bc97235c2d0e07c05262a2fe979`). It admits caller-provided files, rather than a fixed demo, for an **ideal bounded categorical detector/logical parity model**. It does not derive noise catalogs from physical quantum hardware or certify hardware fault tolerance.

## Model format and constraints

ASCII whitespace-separated unsigned decimal tokens:
```
qecmodel DETECTOR_BITS LOGICAL_BITS NUM_LOCATIONS
DENOMINATOR NUM_ALTERNATIVES MASK WEIGHT MASK WEIGHT ...
... exactly NUM_LOCATIONS lines/blocks ...
```
Line breaks are optional whitespace. Logical bits 1..4; detector bits 0..11; combined bits ≤12. 1..64 locations, ≤64 alternatives per location, ≤256 total, each `u64` denominator positive and alternative weights summing ≤ denominator. Zero weight and explicit identity mask allowed. Duplicate signatures merge within a location; distinct locations are independent. Omitted per-location probability is identity mask zero. The source cap is4096 bytes; native file subsystem may admit less. No comments, floats, negative values, sign prefix, or trailing tokens; malformed or oversized inputs refused. Product denominators must fit u128 and original decoder's transition limit applies. A model's terminal joint probability is computed exactly as integer mass over the denominator product; MAP chooses smallest logical label on equal mass. The failure numerator equals denominator minus summed MAP maxima.

## Native integration

Copy `qecmodel.rs` and `qecmodel_abi.h` into v02/rust; `#[path="qecmodel.rs"] mod qecmodel;` as sibling after the QEC module, gated consistently with that service. `nx_qecmodel_eval` C prototype in header. Workspace271360 bytes aligned8 and static/heap in kernel (do not allocate this large region on process stack), receipt120 bytes and separate output decision array up to2048 bytes. Caller validates file/source, ownership and accessible memory. Function explicitly checks lengths, alignment, pointer-range overlap, multiplication overflow; on refusal receipt and output decisions untouched, scratch may mutate. Returns 0 success, -1 syntax/domain/capacity, -2 arithmetic bound, -3 transition bound, -4 pointer, -5 exact replay disagreement. The service runs selected and independently dense original algorithms from the same parsed catalog, checks full 128-bit joint distributions and all MAP labels, support/transitions/grouped counts, then emits denominator/failure lo/hi u64 and counters. FNV-1a hashes of source bytes, full little-endian 16-byte mass entries and decision labels are reproducibility diagnostics, not authentication. Expose status and exact lo/hi fields in the terminal. `qecmodel FILE` hook only publishes successful receipt; no claim of faster end-to-end execution because it also runs dense validation.

Fixture `example.qec`: detector8 logical2, 4 locations, 10 alternatives,1024 mass entries, support16,256 labels, exact denominator10010, failure5182, selected visits4185, dense visits12288, transitions84 both, mass hash9555199239802831278, decision hash15567473145155401509, source hash9248611743500828286 (includes newline). The case is merely one bounded model, not benchmark QEC code discovery.

## Build and verification
```
rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes -D warnings rust/qecmodel_harness.rs -o libqecmodel.so
rustc --edition=2021 --target=x86_64-unknown-none --crate-type staticlib -C opt-level=3 -C panic=abort -C overflow-checks=yes -D warnings rust/qecmodel_harness.rs -o qecmodel.a
python tests/reference.py
```

Both host actual native executable library and freestanding target compiled. Independent Python arbitrary-precision sparse propagation, compares **both full native selected and dense scratch arrays directly** and all actual MAP label outputs:129 model cases,94,080 mass entries per backend,21,203 decisions,5 denominators beyond64-bit,54 cases with fewer selected visits than dense. Full-support range, tie, duplicate identity, zero weight, 64-location and 128-bit cases covered.26 negative controls (malformed, unsupported bit counts, overweight, mask out of range, denominator overflow, source/token/alt cap, null/alias/workspace-size/decision cap) preserve receipt and decision output sentinel bytes. `reference.json` has per-source SHA and exact failure/denom, output hashes and counters. Firmware integration/boot separately owned by LOOP; no hosted library-only claim of actual boot or physical quantum hardware.

# Native exact bounded categorical parity decoder (research)

The Rust module `qec.rs` is a no-allocator, no-std-compatible service. It
implements the declared finite **terminal parity classification** model, not
physical quantum error correction hardware, a universal arbitrary-width
decoder, or an estimate of an entire noisy circuit. Each physical location has
mutually exclusive explicit alternatives `(signature, numerator)` over a
positive integer denominator; omitted mass is the zero signature. Locations
are independent. Detector bits occupy the low bits and logical labels the
remaining bits. The decoder returns exact joint mass and least-label MAP tie
break, and exact modeled Bayes failure `denominator - sum_s max_l M(s,l)`.

## Exactness and resource contract

- 0–12 detector+logical bits overall (at least one logical bit, at most four);
  up to 64 categorical locations, 64 explicit alternatives per location,
  2048 total; exact product of denominators must fit `u128`. Inputs with
  impossible masks, malformed/overlapping ABI regions, excess mass, arithmetic
  overflow or >4,000,000 nonzero transitions are refused. No approximate
  arithmetic, floating normalization, allocation, or fallback after refusal.
- Scratch requires precisely the first `2 * 2^(d+k)` `NxQecWide` entries,
  **32 bytes per joint state**; decisions require `2^d` bytes. Caller supplies
  accessible disjoint regions, checks returned status before reading anything.
  The full final joint distribution occupies the first state array. C ABI
  declaration in `qec_abi.h`. This module supplies no panic handler: link into
  the existing no-std service crate alongside its panic configuration.
- Dense incumbent visits every state per location, merging repeated signatures
  within the same location, including zero-mask probability. Raw prefix-span
  candidate enumerates the independent GF(2) span of all alternatives seen so
  far. A Gray-code traversal enumerates each span vector exactly once. Mass
  outside the span is zero; spans only grow, so clearing expanded span is safe.
  Optimized and incumbent arithmetic are identical. An independent integer
  Walsh-character product checks exact complete output masses instead of
  replaying the span algorithm.

## Incremental selection and measured evidence

1. Initial raw prefix-span candidate: all exact comparisons passed; host
   n3/n5 near-tie, n7 variable while n9 and projected sparse circuits saved
   work. No error-rate improvement because output decisions and masses match.
2. Adaptive candidate retained dense for ≤32 state tables and switched to
   contiguous full-rank traversal. Fresh comparisons preserved exact masses.
   Further strict disjoint holdout revealed n7 timing variability (earlier
   1.11×/1.14×, later 0.89× dense-over-adaptive). The claim of n7 acceleration
   was rejected rather than promoted based on operation count alone.
3. Final conservative adaptive gate retains dense for **≤128 states**, and
   for larger tables uses prefix spans with contiguous full-rank sweeps. It
   is deterministic, resource-structural, not fitted to risk labels. Raw
   candidate and dense remain callable. All three compare bit-exactly to the
   independent Fourier oracle. No incumbent rate/error claim changes.

Final seed `2027010137` replay (additional random and physical holdouts):

| Panel | Dense state visits | Final adaptive state visits | Exact model risk | Host dense/adaptive median |
|---|---:|---:|---|---:|
| n7 terminal repetition | 2,432 | 2,432 | 30739/67108864 | near-tie; dense retained |
| n9 terminal repetition | 11,776 | 4,093 | 3335243/34359738368 | 1.60× |
| R14 X 8-location strict heldout | 40,960 | 8,319 | 1877/5625000 | 2.80× |
| R14 Z 8-location strict heldout | 40,960 | 8,385 | 3373/2812500 | 2.76× |
| 120 random exact categorical holdout cases | 431,458 | 225,717 | identical per-case | not timed |

Timing is host Python ctypes dispatch plus native call, seven interleaved
batches, same preallocated buffers, not a guest timing or physical device
benchmark. Memory capacity is unchanged between variants. Raw span n7
visits 1,021 vs incumbent 2,432; no measured CPU speed promotion for it.
`state_visits` counts initialization, per-location clears and source scans,
normalization/MAP sweeps, final copy where needed. `transitions` counts
nonzero source×grouped-alternative updates. A smaller visit count is not a
runtime or error-rate guarantee.

### Exact source regeneration and physical-noise scope

- Existing LOOP `axiom_loop/vqc/hybrid_integration.py::repetition_trial`
  terminal independent X memory with ν-free Bernoulli probability 1/16,
  n in {3,5,7,9}, regenerated masks. n7 archived risk 30739/67108864 exactly
  reproduced (raw numerator122956/denominator268435456); independent
  binomial tail agrees. This is terminal-only, not noisy extraction or phase
  correction. Small guest probe uses 4 KiB scratch, 64-byte decisions.
- Archived actual R14 X/Z `.stim` circuits have 24 detector bits, one logical
  bit and 224 physical noise locations in the recorded source. Keep original
  full ideal Clifford/extraction sequence. For each panel, select **eight**
  actual physical locations (fixed ordinal development and random disjoint
  holdout), disable all other noise, project first ten detectors matching the
  historic integration scope. Use exact source p=1/1000 for X/Z and uniform
  depolarizing alternatives. For every selected alternative independently
  inject deterministic Pauli fault into original noiseless circuit; compare
  all detector/logical outputs to Stim's explanation of the original fault.
  Final four panels 208 deterministic injections, no mismatch. Exact APEDP
  `nexus_qwp_r14.py::exact_signed` agrees for every projected syndrome.
  Three earlier heldout selections excluded from final X/Z heldout; no
  signature or posterior label used in the selection. This is a faithful
  **selected-location submodel** of actual circuit noise, not the entire
  noisy circuit or original unprojected hardware experiment. A zero modeled
  subset risk is explicitly not a statement of perfect error correction.

The independent final replay checked 31,276 joint-state masses per each of
three variants in 120 fresh random catalogs plus all real-source arms.
Two native Rust unit tests pass; 13 negative controls (including duplicate
weight overrun, invalid signatures/metadata, denominator overflow, pointer
alias and work-cap exhaustion) reject correctly. Independent C host ABI
compilation passed; x86_64-unknown-none no-std static archive built. Actual OS
guest execution is a separate integration test, owned by the kernel team.

## Reproduction

Compile Rust 1.85.1 host tests and cdylib; tool `../tools/qec_reference.py`
accepts `--library`, `--source-root` (R14 binaries directory), `--loop-source`
(pinned LOOP tree with existing terminal receipt), optional `--apedp-source`
(pinned APEDP tree for independent Fraction signed oracle), `--seed`,
`--exclude-receipt` and `--out`. Use Stim 1.16.0 and numpy. Original source
hashes, exact physical alternatives, rational receipts, raw timing batches,
and rejected controls are recorded in the supplied report JSON. The decoder
makes no claim that an exact modeled MAP solution improves the actual physical
error rate or general logical fault tolerance.

# NEXUS-Q objective synthesis: exact GF(4096) multiplication

This is a **host-only** bounded synthesis adapter, not execution in the 64-gate
guest compiler. The supported objective is exactly
`field_multiply(GF<4096>,GF<4096>)->GF<4096>`, result equal to product,
minimize quantum gates / ancilla qubits / computational cost, certify exact.
The canonical encoding is GF(2^12) with polynomial 0x1053 in three 12-bit
polynomial-coordinate registers. Its reversible realization maps
`(a,b,z) -> (a,b,z XOR a*b)` for arbitrary dirty z. No hidden ancilla or
measurement/phase reset. Symbolic semantics are exact for the supported
CX/CCX gate class; this is not general quantum circuit synthesis.

## Actual source portfolio and promotion policy

The adapter loads the real archived rank42 term decomposition and 399-gate
moving-frame schedule, and conservatively converts both stronger R6
chart-specific circuits into the *same* polynomial interface, charging
conversion and inverse restoration. The independent Boolean ANF checker
rejects invalid source inputs before optimization.

| Canonical interface | CX | CCX | Primitive gates | Ancilla |
|---|---:|---:|---:|---:|
| schoolbook | 0 | 363 | 363 | 0 |
| rank42 reset | 1044 | 42 | 1086 | 0 |
| R6 chart 0 with conversion | 411 | 42 | 453 | 0 |
| R6 chart 1 with conversion | 439 | 42 | 481 | 0 |
| archived rank42 moving | 357 | 42 | 399 | 0 |
| selected candidate | 350 | 42 | 392 | 0 |

Primitive gate count is the declared unweighted computational-cost proxy;
actual runtime, fault rates, energy and T decomposition are **not** inferred.
A no-CCX-increase guard preserves the user's costly non-Clifford objective.
Schoolbook is a Pareto alternative with fewer total unweighted gates but
363 rather than 42 CCX; not claimed dominated, not promoted under this guard.
The original 321/329-CX counts in chart coordinates cannot be directly
compared with a polynomial-coordinate interface without basis conversions.

Rust searches bounded exact identities: adjacent commuting gates,
commuting involution cancellation, and transposition of a non-reciprocal
CNOT chain with compensation. Each candidate is derived from the incumbent.
Intermediate search may add gates to expose cancellations. Promotion
requires strict Pareto improvement and exact native proof; an independent
Python checker then replays every literal gate as a polynomial over the
Boolean ring. An exact native proof is justified by the gate-family
invariants: input CX only within each input register, CCX only from one
input of each register into target, target CX only within target. Therefore
linear source restoration, linear dirty-target map and 144 basis products
determine all outputs. Python ANF independently checks this directly,
including arbitrary dirty targets. CX/CCX are permutation matrices with no
phase, hence equality on every computational basis vector gives unitary
equality on arbitrary superpositions within this exact gate semantics.

## Measured run

Five actual rounds of 100,000 trials each, distinct deterministic seeds.
Generation 1: 399→394. Generation 2: 394→392. Generations 3–5 plateaued,
retaining 392. A new process resumed generation 3, preserving its exact
three-round history and starting generation 4 at 392, not 399.
No error rate or CCX reduction. 7 fewer CX (1.96% of original CX);
1.75% fewer total gates. Search latency recorded in the receipt, not a
claim of runtime acceleration. No global optimum/quantum advantage or
complete official-decoder promotion.

Independent checker: all 36 output ANFs match; analytically covers
2^36 = 68,719,476,736 input/dirty-target basis assignments, not native
executed shots. 256 actually executed random dirty-state comparisons,
392/392 isolated-gate omission mutants rejected, 5 malformed shape
controls rejected. Two Rust unit tests and five Python unit tests passed.

## Reproduction and restart

From checkout root with Rust available:
```sh
rustc -D warnings -C opt-level=3 -C overflow-checks=yes \
  research/nexus-os/v02/rust/objective_field.rs -o /tmp/objective_field
python research/nexus-os/v02/tools/objective_field_synthesis.py \
  --repo-root . --binary /tmp/objective_field \
  --checkpoint /tmp/field-checkpoint.json \
  --trials 100000 --rounds 3 --receipt /tmp/field-run1.json
python research/nexus-os/v02/tools/objective_field_synthesis.py \
  --repo-root . --binary /tmp/objective_field \
  --checkpoint /tmp/field-checkpoint.json \
  --trials 100000 --rounds 2 --receipt /tmp/field-run2.json
NEXUS_OBJECTIVE_REPO=$PWD NEXUS_OBJECTIVE_BINARY=/tmp/objective_field \
  python research/nexus-os/v02/tools/test_objective_field_synthesis.py
```
Checkpoint replay binds original source files, exact algorithm and binary
hashes, objective signature, best circuit digest and actual recomputed cost,
and validates generation/last-lineage consistency. It uses a Linux advisory
file lock and fsync+atomic replacement. Source or binary revisions refuse
stale resume; no silent cross-version migration; no claim of cryptographic
authentication against a maliciously rewritten entire checkpoint. The
supplied checkpoint is evidence, not a writable production checkpoint.
Different compiler versions or source paths may require fresh checkpoint
rather than reusing the supplied binary hash.

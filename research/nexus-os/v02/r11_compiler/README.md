# R11 exact structural compiler and bounded wider transfer

Base: exact R10 integration commit f265ae22b6cddcc6eed322da88ec1f69aab67850.
The prior R9/R10 source and old receipts remain unchanged. The primary
scope is exact host compilation of width 1–4, not hardware execution or
a whole large competition decoder.

## New structural methods

For monomial gate blocks, determine the exact reversible basis permutation
and signed eighth-root phase table. Factor into classical permutation and
phase on either input or output coordinates. Exact subset Möbius expansion
synthesizes representable phase terms (including global phase), using
single-wire phase gates, parity-based even quadratic phase, CZ and CCZ.
Unsupported phase terms are refused. Affine maps are synthesized by exact
GF(2) row elimination; nonlinear acyclic coordinate toggles are synthesized
by reverse dependency order. A separate repeated-control conjugation route
uses exact local signed tables. Every candidate requires complete APEDP
signed full-unitary proof plus independent Q(sqrt2,i) operator replay.
No protected native/logical resource may worsen.

R11 reconstructs the exact prior R10 fallback in each request with the
same cached Rust service and candidate ordering. It memoizes immutable
same-input/same-candidate proofs and metrics only within an invocation,
including reuse of actual prior APEDP certificates. An independent exact
operator check is required for accepted candidates. Final evidence
replays every selected APEDP proof and independent operator outside the
timing measurement. No cross-request proof reuse.

## Final fresh matched evidence

Two warm panels (64 width2..4 length10..32 and 40 width3..4 length20..40)
and 12 cold requests. All random supported mixed gates sampled uniformly,
no engineered identities or filtered losses. The actual R10 algorithm
reruns independently on every input; R11 reconstructed exact selected
R10 circuit and APEDP proof **116/116**.

| Metric | R10 | R11 |
|---|---:|---:|
| Additional strict wins | — | 30/116 |
| CCX | 138 | 136 |
| CCZ | 107 | 100 |
| Native T/TDG | 1988 | 1925 |
| Native CX | 2165 | 2097 |
| Native depth | 4193 | 4033 |
| Logical gates | 1874 | 1857 |
| Logical depth | 1291 | 1258 |
| Workspace sum | 367 | 367 |

Warm full matched wall 23.626→22.506s, **1.050×**. Cold full matched
wall 2.473→2.375s, **1.041×**. These modest local savings are not
universal acceleration. Warm processes of both arms opened and closed
for each independent panel; shared setup/shutdown time split equally.
Interleaved arm order, prior commutation and structural lookup caches
cleared per arm; timing includes prior portfolio and all accepted proof
computations. Earlier preliminary 64-case evidence retained separately;
final fresh seeds are 20270101467, 20270101473, 20270101489.

## Separate larger-width transfer and actual archived arithmetic

- Fresh eight width5/6 mixed circuits compared with actual supported older
  native LOOP and GTC routes and projected <=4-wire GEO windows. R10's
  native dictionary does not support width5/6; this is not claimed to
  beat an unavailable R10-wide incumbent. 2/8 improvements; 384 full signed
  independent basis columns, native T-depth42→41, native depth144→143,
  gates/Toffoli unchanged.
- Actual archived 889Q decoder rank42 GF4096 multiplication component,
  polynomial 0x1053, 36 wires and arbitrary dirty target. Original
  399-gate archive and later 392-gate objective checkpoint both
  independently verified by full 36-output Boolean ANF over all 2^36
  basis assignments, not simulated shots. R11 examined1,407 actual local
  proposals, admitted8 window transformations, and checked global
  component Pareto metrics.

| Field component | Earlier 392-gate incumbent | R11 |
|---|---:|---:|
| CNOT | 350 | 350 |
| CCX | 42 | 42 |
| Ancilla | 0 | 0 |
| Logical depth | 119 | 114 |
| Explicit lowered native depth | 394 | 392 |
| Native T-depth | 126 | 126 |

R11's full 36-output ANF equals original field multiplication and all
256 fresh dirty basis cases pass. This is only the archived arithmetic
component, not a new whole-decoder binary, official score or validated
900Q change. Exact 900Q Library artifact materialization unavailable
because workspace directory reservation failed; no reconstruction
or claim was made.

Five focused tests passed, including 160 random independent signed
factorization cases, negative wrong-global-phase and unsupported-phase
controls, affine/triangular reconstruction and genuine nonlinear
conjugation. Complete raw exact benchmark evidence saved separately.

## Portable reproduction

ROOT=repository checkout, APEDP/GTC trusted exact checkouts, NATIVE
previous compiled native discovery and GEO binary directory. Reuse
the pinned R10 native solver; no new native binary required.

```sh
ROOT=$PWD
R9=$ROOT/research/nexus-os/v02/r9_compiler
R10=$ROOT/research/nexus-os/v02/r10_compiler
R11=$ROOT/research/nexus-os/v02/r11_compiler
TMP=$(mktemp -d)
rustc -D warnings -C opt-level=3 -C overflow-checks=yes "$R10/monomial_r10.rs" -o "$TMP/monomial-r10"
export PYTHONPATH="$R10:$R9:$ROOT/axiom_loop/nexusq/scientific:$ROOT:$APEDP:$GTC/src"
python "$R11/test_structural.py"
python "$R11/run_bench.py" --library "$NATIVE/libnexus_discover.so" --geo "$NATIVE/geo-driver" --native "$TMP/monomial-r10" --seed 20270101467 --cases 64 --out "$TMP/fresh.json"
python "$R11/run_bench.py" --library "$NATIVE/libnexus_discover.so" --geo "$NATIVE/geo-driver" --native "$TMP/monomial-r10" --seed 20270101473 --cases 40 --long --out "$TMP/long.json"
python "$R11/run_bench.py" --library "$NATIVE/libnexus_discover.so" --geo "$NATIVE/geo-driver" --native "$TMP/monomial-r10" --seed 20270101489 --cases 12 --cold --out "$TMP/cold.json"
python "$R11/run_wide.py" --library "$NATIVE/libnexus_discover.so" --geo "$NATIVE/geo-driver" --out "$TMP/wide.json"
python "$R11/field_windows.py" --original "$ROOT/research/narrow889-multirow/rank42/literal-ops.json" --incumbent "$ROOT/research/nexus-os/v02/evidence/objective-field-multiply-checkpoint.json" --out "$TMP/field.json"
```

Actual source hashes and raw evidence are bound in evidence-summary and
SHA256SUMS. Wall clock varies; verify exact gates, proof, and protected
metrics rather than requiring identical timing.

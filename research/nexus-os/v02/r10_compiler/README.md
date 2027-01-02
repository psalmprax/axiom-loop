# R10 exact compiler: reusable synthesis dictionary, verified R9 fallback

Base: exact merged/published R9 source at PR15 commit
`cde344e87304d06e7a8400c5f195ff4e5f42dbaa`. The R9 monomial solver,
R9 host compiler, and prior scientific compiler are unchanged. This additive
host service is not a physical quantum computer or unrestricted compiler.

## Implementation

- Rust persistent bounded protocol caches a width-specific exact monomial
  permutation/phase dictionary. R9 mode uses the exact same candidate
  generation, ordering and strict Pareto/proof gates as published R9.
- R10 tries up to ten-gate monomial windows, permits H gates only when
  disjoint with the entire monomial support (and checks exact global phase
  after transporting them), and proposes bounded five-gate words via two
  prefixes taken from original window gate shapes plus an exact lookup
  residual.
- R9 fallback is independently reconstructed, not a weaker reimplementation
  of the incumbent. Every actual candidate must preserve APEDP and
  independent Q(sqrt2,i) full signed operator, every logical/native
  resource metric non-increasing, at least one strict improvement over
  reconstructed R9. If no approved improvement the exact R9 result remains.
- Host session caches only dictionaries, never proof decisions or addresses;
  source executable selected by trusted configuration. One process per
  session, at most four dictionaries, each request/response/work budget
  bounded. Bad/short/malformed requests fail closed. Native service is
  host-only; no kernel/physical execution claim.

Callable `compiler_r10.optimize(request, library=..., geo_driver=...,
native_search=..., session=...)` supports the exact existing scientific
operation request and result schema. Optional `NativeSession` amortizes
dictionary construction across requests. Full final proof is mandatory
for each independent input.

## Actual fresh matched benchmarks

All original lists are unplanted uniformly sampled mixed supported gates.
The full actual R9 algorithm was run independently on every input; R10
reproduced the exact selected R9 circuit and APEDP proof on **124/124**,
before considering R10 proposals. Interleaved arm order, prior commutation
cache cleared before every arm, same local host. R9 and R10 timing each
includes the entire actual prior portfolio, native search and exact proof.
Warm batch includes native process startup and shutdown once; cold panel
starts/closes process on every request.

| Panel | Promoted | R9 CCX→R10 | R9 CCZ→R10 | R9 native T→R10 | R9 logical depth→R10 | Full wall R9→R10 |
|---|---:|---:|---:|---:|---:|---:|
| fresh64 seed20270101431, width2–4 length10–32 | 7/64 | 44→44 | 42→40 | 742→724 | 629→617 | 10.967→8.273 s |
| fresh48 seed20270101437, width3–4 length20–40 | 9/48 | 70→70 | 71→68 | 1125→1104 | 666→657 | 16.907→13.889 s |
| cold12 seed20270101443, width2–4 length10–32 | 3/12 | 9→7 | 10→8 | 159→131 | 127→122 | 2.508→2.131 s |

Warm aggregate **1.258× speedup**, cold panel **1.177× speedup**.
19/124 strict additional wins; all other cases retained R9.
CCX 123→121, CCZ123→116, native T2026→1959, logical depth1422→1396,
allocated width unchanged. This is measured compiler latency, not
quantum hardware performance. No universal acceleration or global gate
minimum. All exact selected output metrics and per-case timing saved.
Cache 416 queries,399 hits,17 dictionary builds across the three
independently executed sessions, including 12 cold per-case processes.
Four Rust unit tests and five Python focused tests passed, including
cache/output identity, H-gap exact transformation, global-phase negative,
native malformed/truncated inputs and invalid session identity.

## Portable reproduction

Prerequisites: Rust1.85.1, earlier R9 source, existing admitted APEDP/GTC
and LOOP native discovery/GEO artifacts. Set ROOT, APEDP, GTC and NATIVE
paths to the actual trusted checkouts/artifacts.

```sh
ROOT=$PWD
R9=$ROOT/research/nexus-os/v02/r9_compiler
R10=$ROOT/research/nexus-os/v02/r10_compiler
TMP=$(mktemp -d)
rustc -D warnings -C opt-level=3 -C overflow-checks=yes "$R9/monomial.rs" -o "$TMP/monomial-r9"
rustc -D warnings -C opt-level=3 -C overflow-checks=yes "$R10/monomial_r10.rs" -o "$TMP/monomial-r10"
rustc -D warnings --test "$R10/monomial_r10.rs" -o "$TMP/monomial-r10-tests"
"$TMP/monomial-r10-tests"
export PYTHONPATH="$R9:$ROOT/axiom_loop/nexusq/scientific:$ROOT:$APEDP:$GTC/src"
NEXUS_R9_MONOMIAL="$TMP/monomial-r9" NEXUS_R10_MONOMIAL="$TMP/monomial-r10" NEXUS_DISCOVER_LIBRARY="$NATIVE/libnexus_discover.so" NEXUS_GEO_DRIVER="$NATIVE/geo-driver" python "$R10/test_r10.py"
python "$R10/run_bench.py" --library "$NATIVE/libnexus_discover.so" --geo "$NATIVE/geo-driver" --r9-native "$TMP/monomial-r9" --r10-native "$TMP/monomial-r10" --out "$TMP/fresh.json"
python "$R10/run_bench.py" --library "$NATIVE/libnexus_discover.so" --geo "$NATIVE/geo-driver" --r9-native "$TMP/monomial-r9" --r10-native "$TMP/monomial-r10" --seed 20270101437 --cases 48 --long --out "$TMP/long.json"
python "$R10/run_bench.py" --library "$NATIVE/libnexus_discover.so" --geo "$NATIVE/geo-driver" --r9-native "$TMP/monomial-r9" --r10-native "$TMP/monomial-r10" --seed 20270101443 --cases 12 --cold --out "$TMP/cold.json"
```
Timing may vary; compare exact fallback identity and exact Pareto outputs
independently of latency. Raw receipts contain all generated input gates,
actual outputs, proofs, metrics, and exact source/binary identity. Raw
source/receipts archived separately, no historical benchmark rewritten.

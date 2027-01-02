# NEXUS-QOS R9 bounded exact compiler and capability admission

This additive host scientific backend preserves the existing scientific
compiler and its 60-case archive as the strongest matched incumbent.
No physical QPU, unrestricted compilation, or competition decoder claim.

## Compiler

The native Rust search represents a monomial quantum circuit exactly by
permutation and exponent of exp(i*pi/4) for every basis column (up to 4
qubits). It enumerates up to three gates for a lookup dictionary and tries
one-gate prefixes with exact inverse-composed residuals to extend the
search to four-gate replacements of contiguous windows of up to six
non-H gates. Dictionary selection is bounded, not globally optimal.
Additional H and SWAP conjugate-frame candidates are proposed. Every
candidate still needs complete independent APEDP signed-unitary and exact
Q(sqrt2,i) operator replay against the original. Every actual native and
logical metric must be non-increasing, with at least one strict improvement
over the strongest prior result. No changes to the earlier incumbent or
source archives.

### Two fresh unplanted panels
112 independent random mixed circuits, widths 2–4, lengths 10–32, all
supported gates uniformly sampled, no planted identities or filtered losses.
The exact earlier full portfolio was actually rerun with budget32 on these
same inputs (not its weaker underlying baseline).

| Metric | Prior full portfolio | R9 selected |
|---|---:|---:|
| Promoted circuits | — | 85/112 |
| CCX | 122 | 118 |
| CCZ | 91 | 76 |
| Native T/TDG | 1747 | 1588 |
| Native CX | 2145 | 1753 |
| Native depth | 4148 | 3429 |
| Native T-depth | 1037 | 928 |
| Logical gates | 1935 | 1612 |
| Logical depth | 1395 | 1113 |
| Allocated width sum | 335 | 335 |

Panel1 (seed20270101409):52/64 promoted; CCX68→66.
Panel2 (seed20270101417):33/48 promoted; CCX54→52.
All 112 independently certified. Native gate lowering counts are explicit
APEDP lowering resources, not physical fault-tolerant execution. The
compiler itself is **slower**: summed prior wall 11.37s versus 20.89s with
extra search, so no search-runtime advantage. Workspace unchanged.
No universal Toffoli minimum or hardware advantage claim.

## Freestanding capability admission

`target_admit.rs` exports `nx_target_admit` with existing packed NEXUS gate
IDs H=1 through CCZ=13. It checks declared logical width, exact supported
operation+wire tuples, nonaliased operands, max gate count and dependency
depth, no partial write on rejection. No untrusted hardware calibration or
physical execution. Host `admit_target` independently proves exact signed
full unitary and verifies declaration identity. Native guest can check
capability shape/resource only; it does not replace host verification.

Real selected outputs tested against three **predefined** capability profiles,
including actual earlier APEDP Clifford+T lowering:

| Profile | Native admit | Refuse |
|---|---:|---:|
| Full logical gate set/all-to-all | 112/112 | 0 |
| Native Clifford+T/all-to-all | 75/112 | 37 over 64-gate cap |
| Native Clifford+T/nearest-neighbor line | 38/112 | 37 over cap, 37 illegal placement |

All 336 native results match independent signed-unitary admission. Negative
controls include wrong global phase, unsupported operation/placement,
budget, width and target digest. Exact local source proves all successful
lowerings. No routing of unsupported interactions and no hidden resource
substitution. Native no_std x86_64-unknown-none archive compiled; ABI is
available but this research track does not claim integration or execution
inside the OS guest.

## Reproduction from repository root
Define APEDP and GTC checkout paths (trusted exact pinned sources), and
NATIVE as the earlier existing compiled discovery and GEO native libraries.
Use Rust1.85.1. The source folder is adjacent and prior compiler remains
unchanged.

```sh
ROOT=$PWD
R9=$ROOT/research/nexus-os/v02/r9_compiler
TMP=$(mktemp -d)
rustc -D warnings -C opt-level=3 -C overflow-checks=yes "$R9/monomial.rs" -o "$TMP/monomial"
rustc -D warnings --test "$R9/monomial.rs" -o "$TMP/monomial-tests"
"$TMP/monomial-tests"
rustc -D warnings --crate-type cdylib -C opt-level=3 -C overflow-checks=yes "$R9/target_admit.rs" -o "$TMP/libtarget_admit.so"
rustc -D warnings --test "$R9/target_admit.rs" -o "$TMP/target-tests"
"$TMP/target-tests"
rustc --crate-type staticlib --target x86_64-unknown-none -C opt-level=s -C panic=abort -C code-model=large -C relocation-model=static -C no-redzone=yes -C overflow-checks=yes "$R9/target_nostd.rs" -o "$TMP/target-none.a"
export PYTHONPATH="$ROOT/axiom_loop/nexusq/scientific:$ROOT:$APEDP:$GTC/src"
python "$R9/run_bench.py" --library "$NATIVE/libnexus_discover.so" --geo "$NATIVE/geo-driver" --native "$TMP/monomial" --out "$TMP/fresh.json"
python "$R9/run_bench.py" --library "$NATIVE/libnexus_discover.so" --geo "$NATIVE/geo-driver" --native "$TMP/monomial" --seed 20270101417 --cases 48 --out "$TMP/fresh2.json"
python "$R9/target_replay.py" --library "$TMP/libtarget_admit.so" --benchmark "$TMP/fresh.json" --out "$TMP/target.json"
python "$R9/target_replay.py" --library "$TMP/libtarget_admit.so" --benchmark "$TMP/fresh2.json" --out "$TMP/target2.json"
```
Original receipts bind actual source and binary hashes. Different wall-clock
timing is not a correctness defect; compare exact gates/resource/phase and
admission outcomes. All raw receipts and checksums preserved separately.

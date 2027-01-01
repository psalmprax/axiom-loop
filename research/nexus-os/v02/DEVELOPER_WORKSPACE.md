# Native NEXUS-Q host developer workspace

This is an additive host tool, not a native guest Python runtime, full OpenQASM implementation, arbitrary quantum state simulator or device connector. It calls the actual freestanding ABI compiler and sparse distribution core via isolated native subprocesses. No fallback to a Python simulation if compilation/execution fails.

## Build and run

From repository root, Linux x86-64, Rust target `x86_64-unknown-none`, GCC, Python 3.10+ and optional NumPy for independent tests:

```sh
D=research/nexus-os/v02
mkdir -p build/nexus-developer
B=build/nexus-developer
rustc --edition=2021 --target x86_64-unknown-none --crate-type staticlib \
  -C opt-level=s -C panic=abort -C code-model=large -C relocation-model=static \
  -C no-redzone=yes -C overflow-checks=yes "$D/rust/compiler_harness.rs" -o "$B/compiler.a"
rustc --edition=2021 --target x86_64-unknown-none --crate-type staticlib \
  -C opt-level=s -C panic=abort -C code-model=large -C relocation-model=static \
  -C no-redzone=yes -C overflow-checks=yes "$D/rust/sparse.rs" -o "$B/sparse.a"
gcc -std=c17 -O2 -Wall -Wextra -Werror -no-pie "$D/tools/compiler_driver.c" "$B/compiler.a" -o "$B/compiler-driver"
gcc -std=c17 -O2 -Wall -Wextra -Werror -no-pie "$D/tools/developer_sparse_driver.c" "$B/sparse.a" -o "$B/sparse-driver"
python -m axiom_loop.nexusq.developer_workspace --compiler "$B/compiler-driver" --sparse "$B/sparse-driver" \
  "$D/examples/developer/bell.qasm" --format qasm --trace
python -m axiom_loop.nexusq.developer_workspace --compiler "$B/compiler-driver" --sparse "$B/sparse-driver" \
  "$D/examples/developer/interference.nq" --trace --optimize
python "$D/tools/test_developer_workspace.py" . axiom_loop/nexusq/developer_workspace.py "$B/compiler-driver" "$B/sparse-driver" "$B/developer-receipt.json"
```

The Python module provides:

```python
from pathlib import Path
from axiom_loop.nexusq.developer_workspace import NativeWorkspace, strict_import_qasm, render_nq

workspace = NativeWorkspace(Path("build/nexus-developer/compiler-driver"),
                           Path("build/nexus-developer/sparse-driver"))
program = strict_import_qasm(Path("research/nexus-os/v02/examples/developer/bell.qasm").read_text())
source = render_nq(program)
compiled = workspace.compile(source)
exact_distribution = workspace.run(compiled.program)
trace = workspace.trace(compiled)
export_receipt = workspace.roundtrip(source)
```

The CLI outputs source/binary identity, actual native compiled gate list, independent exact operator-equivalence evidence, exact sparse terminal distribution, optional gate-prefix trace, and canonical QASM. Diagnostic errors are fail-closed. Native distribution refusal is explicitly marked and the debugger stops at the first unsupported prefix; it never silently truncates support. If an optimizer change touches more than four active wires and lacks the structural local equivalence certificate, this host adapter refuses it rather than claiming a proof.

## Interoperability and exactness

- Standard `OPENQASM 3.0;` + `include "stdgates.inc";`, one indexed quantum and one bit register, complete terminal measurement `c = measure q;`. H, X, Y, Z, S/SDG, T/TDG, CX/CZ, SWAP, CCX supported. CCZ exports as H/CCX/H with all eight local basis columns independently checked in Q(√2,i); the ordered sequence gives a full-operator identity including global phase.
- For small circuits (up to 4 active wires), an exact independent rational basis-column checker confirms the entire unitary, not just |0> terminal statistics. A wide sparse circuit can be audited structurally when only declared exact local rewrites occur.
- No arbitrary includes, parameters, custom gates, classical control, mid-circuit measurements, partial readout, reset, invalid register names, aliased or out-of-range operands, stream-to-QASM conversion, Unicode or unbounded inputs.
- Native compiler cap 4096 ASCII bytes, 64 gates, width1–64; native executor cap 32 support entries and 20 denominator exponents. Results are exact `(a+b√2)/2^exp` with integer labels (wire zero LSB). The debugger executes the actual compiled prefixes from a clean state, not destructive stepping of an in-flight quantum physical state or phase tomography.
- C driver validates request size, gates, padding, bounds, and returns fixed-size native array; Python validates response length, refusal unchanged bytes/tail, labels, positivity, normalization. Executable hash changes after workspace initialization refuse.
- The API explicitly operates on a single clean-state distribution. Use the separate validated host independent-preparation stream service for stream semantics. External device admission is not in this module.
- NumPy scientific interoperability example in tests builds independent gate matrices and crosschecks phase-sensitive columns and probabilities. No Qiskit/Cirq/OpenQASM external parser installed/tested in this environment, so full ecosystem compatibility is not claimed.

## Evidence

56 circuit fixtures (8 named examples, 48 new seeded holdouts); 418 full-column NumPy matrix comparisons and 418 exact-native probability entries, max independent numeric difference 8.88e−16; 23 actual prefix distributions independently checked. 18 negative controls refused, including phase mismatches even with equal terminal probabilities; direct malformed C ABI rejected; 6th independent H correctly refuses the trace due to support64 >32.

Four real CLI examples executed successfully: Bell outcomes 0 and 3 equal probability, carry outcome 7 with certainty, one-iteration two-wire Grover outcome 3 with certainty, phase interference (P_0=(2+√2)/4, P_1=(2−√2)/4). Exact receipt includes maintained sources and binary hashes. This is native freestanding core execution in hosted subprocesses, not a guest boot trace, native guest CPython, or physical GPU/QPU execution. No new mathematical breakthrough or performance superiority claim.

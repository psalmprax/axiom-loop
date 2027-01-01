# Bounded dynamic quantum NQL (R11 bounded native candidate)

Additive independent native Rust exact interpreter, no existing compiler, job
queue, runtime, or frozen receipt modifications. Native guest commands `dynamic-example PATH`, `dynamiceval FILE`, and `v3dynamiceval FILE` expose the exact ABI, with storage/read and parser bounds; actual hosted guest boot is required before promotion.

Syntax begins with a line `dynamic N`, 1<=N<=4, followed by separate lines
`H q`, `X q`, `Z q`, `S q`, `CX c t`, `M q`, or
`if r v X q`, `if r v Z q`, `if r v CX c t`. Registers are zero-indexed.
Condition r refers to a strictly earlier measurement; v must be 0 or 1.
No conditional H/S/measurement, no reset, loops, arbitrary external I/O,
or silently accepted directives. At most 4 measurements, 128 operations,
20 H gates and 4096 ASCII bytes, at least one measurement.

The initial state is |0...0>. Each unnormalized measurement branch stores
a complex Gaussian-integer numerator vector. All branches have a common
amplitude denominator sqrt(2)^h, where h is total unconditional H operations.
Measurement projects exact amplitudes onto each outcome; bit r in the branch
index records measurement r. Conditioned gates act only on matching branches.
The final exact joint distribution is sum of squared numerator magnitudes per
branch divided by 2^h. No post-selection or terminal normalization tricks.
All amplitudes are bounded by norm conservation; with h<=20 integer arithmetic
stays far below signed 64-bit overflow. The returned numerators sum to the
denominator; all unused branch slots remain zero. Final unmeasured qubits are
traced out by the sum of magnitudes, not implicitly measured. This returns joint
record probabilities, not conditional state amplitudes or random shots.

C ABI `nx_eval_dynamic_quantum(src,len,out)`: result size 152, fields version,
qubits, measurements, operations (u32), denominator (u64), numerators[16] (u64).
0 success, 1 invalid argument/text, 2 syntax, 3 unsupported bounds/type,
4 internal normalization failure. Output untouched on refusal; null, aligned
output, and overlap checks are included. Caller is still responsible for
actual readable/writable address mappings. Native stack state is 4096 bytes
plus small working storage; kernel must ensure safe stack/caller copy limits.
No external process isolation or scheduling semantics are implied.

Reproduction from v02 root using available Rust 1.85+ and NumPy:
```sh
rustc --edition=2021 --test rust/dynamic_quantum.rs -o /tmp/nxd-tests
/tmp/nxd-tests
rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes rust/dynamic_quantum.rs -o /tmp/libnxd.so
python tools/dynamic_quantum_reference.py /tmp/libnxd.so /tmp/nxd-receipt.json
rustc --edition=2021 --target x86_64-unknown-none --crate-type staticlib -C opt-level=3 -C overflow-checks=yes -C panic=abort rust/dynamic_quantum.rs -o /tmp/nxd-guest.a
```
Independent dense density-matrix oracle implements each measurement projection
and matrix conjugation rather than the native branch amplitude algorithm.
Scaled complex integer matrix entries are exact under the tested 20-H cap
(binary64 integer precision exceeds all intermediate sums). Test receipt:
605 cases, 10,158 operations, 5,082 branch probabilities, 21 hostile refusals,
four teleportation tests with corrective feed-forward and output verification.
The example teleports |+i> from q0 to q2, measures both Bell bits, corrects q2,
then reverses preparation and measures q2. All four Bell records have equal
probability 1/4 and the final record bit is always zero. This demonstrates
exact logical feedback only, not hardware, noise tolerance, arbitrary quantum
programs, speed superiority, or a new algorithm.

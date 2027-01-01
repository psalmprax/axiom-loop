# 10,000,000-qubit exact GHZ extension

This standalone workload extends the tested 100,000-qubit stabilizer backend
without changing its admission limits. It is not a generic 10,000,000-qubit
OS backend or an arbitrary quantum-state/vector simulator.

The actual coherent circuit is H(0), then CX(j-1,j) for j=1..n-1. In the X
measurement experiment append H to ALL n wires. The state prior to readout is
a single maximally correlated GHZ state
(|0^n> + |1^n>)/sqrt(2), not disconnected batches of qubits. Its Z distribution
is uniform over all-zero/all-one strings. The X amplitude of an n-bit string
x is 2^(-(n+1)/2)(1+(-1)^sum(x)), so the distribution is uniform over the
even-parity subspace. The all-zero support reference is therefore exact.

Two distinct execution methods:
- literal-stim: build a literal Stim circuit with all gates and all
  measurements, in contiguous target chunks; exact reference avoids full
  dense tableau initialization. CPU frame sampling generates full outputs.
- exact-ghz-support: analytically sample the proven GHZ state support from
  above; does NOT execute individual gates. This is a separate compressed
  state method; generates all n bits per shot and independently scans all
  readout bytes. Fundamental computational savings come from the special
  state structure. Arbitrary dense amplitudes are not simulated.

Each measurement row is bitpacked in little-endian bit order, zero padded;
all rows are hashed and global constraints checked, no sample rows stored.
The error metric is only the fraction violating the relevant ideal
constraint (Z equality or X parity). With zero violations in 8192 independent
shots per basis, simultaneous one-sided 95% confidence by Bonferroni has
upper bound 1-.025^(1/8192)=0.0450201297%. This is not hardware noise,
state fidelity, generic quantum error correction or an external advantage.

Dependencies: Stim 1.16.0, NumPy 2.3.5. Run:

```bash
python large10m.py --basis z --shots 64 --out literal-z.json
python large10m.py --basis x --shots 64 --out literal-x.json
python large10m.py --basis z --shots 8192 --method exact-ghz-support --batch 16 --out support-z.json
python large10m.py --basis x --shots 8192 --method exact-ghz-support --batch 16 --out support-x.json
python -m pytest -q test_large10m.py
```

The compact workload definition is intentionally separate from qos.circuit.v1
and the 100k OS admission registry. No claim is made of arbitrary 10M circuit
execution. No T/Toffoli gates are needed for this particular Clifford circuit.

## Measured CPU results

| Method | Basis | Shots | Full packed output | Constraint violations | Wall | Peak RSS |
|---|---:|---:|---:|---:|---:|---:|
| Literal Stim | Z | 64 | 80,000,000 B | 0 | 14.306 s | 1,076,158,464 B |
| Literal Stim | X | 64 | 80,000,000 B | 0 | 14.283 s | 1,170,472,960 B |
| Literal Stim, batch256 pilot | X | 256 | 320,000,000 B | 0 | 21.205 s | 1,780,297,728 B |
| Exact GHZ support | Z | 8192 | 10,240,000,000 B | 0 | 40.163 s | 92,540,928 B |
| Exact GHZ support | X | 8192 | 10,240,000,000 B | 0 | 52.554 s | 92,557,312 B |

The literal workload was optimized by building bounded chunks of literal text
and parsing once, not repeated Stim.append validation. A one-million-wire
profile reduced build from 26.43 s to about 0.54 s. The first slow builder
attempt was canceled before completing and is not reported as a result.
The literal batch256 pilot measured about 12.83 s per batch excluding build;
8192 shots per basis would project to approximately 410 s, exceeding the
current three-minute budget. Accordingly the <0.05% bound belongs only to
the separate exact-support sampler, not the literal Stim runs. The X pilot
does not replace the Z/X64 paired test. Thirteen independent small-reference
test groups pass. Source changes after the support runs affected only the
literal builder and literal batch admission, not support sampling or digest.

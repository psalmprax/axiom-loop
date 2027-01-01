# NEXUS-QOS R9 — portable binaries and first hardware-model validation

R8 mathematical evidence remains unchanged. This increment adds actual
portable circuit binaries, exact source replay, explicit circuit-level physical
noise modeling, a historical device target, and experimental falsification.
No real QPU was accessed, no hardware job was submitted, and the R8 modeled
bound is **not** transferred to these different noise models.

## Circuit binary inventory

- `binaries/{x,z}251.stim.xz`: actual distance-251 compressed Stim circuits
  for both terminal bases, each 126,001 physical qubit slots, 15,876,001
  measurements and 15,813,000 detectors. Stream-decompression and the full
  canonical flattened SHA-256 exactly reproduced the frozen R8 hash in each
  basis, not just a generator or parameter record. The full flattened text
  is multi-GB; the two compact archives total approximately 2.5 MB.
- Six genuine Qiskit QPY binaries for X/Z distance 3, 5 and 7 (17,49,97
  qubits), plus their noisy Stim sources. The QPY circuits lower X preparation
  and measurement to H and Z primitives, preserving measurement order.
  They are ideal circuits **not** embedded noise distributions.
- Two OpenQASM 3 source exports for d3.
- Two additional QPY binaries routed to the historical IBM Sherbrooke
  127-qubit target, with only native supported instructions and admitted links.
  These are not pulse binaries, firmware, or guaranteed runnable on a current
  device. Actual live backend compatibility and restrictions must be verified.

Export/replay receipts and SHA-256 manifest are committed. The source R8
proof and all existing DQI circuits remain immutable. To recreate an
actual compact Stim file:
```bash
xz -dc binaries/x251.stim.xz > x251.stim
python export.py --large x --out /tmp/x-large.json
```
The second command independently streams the full flattened circuit hash
against R8 (large memory/time requirement). QPY is Qiskit's portable binary
circuit format, not a physical instruction set.

## Hardware modeling: 1,773,568 noise-model shots

Five independent Pauli-noise models, both terminal bases, d3/d5/d7/d9,
32,768 shots per axis (1,310,720 shots). Four grid hardware profiles have
explicit H/CX/measure/reset duration, T1/T2 relaxation, asymmetric X/Z
Pauli-twirled channels, active gate error, readout/reset error and optional
simultaneously driven neighboring ZZ crosstalk. Idle decoherence is charged
at every lowered primitive sublayer. Thermal Pauli channel diagonals are
independently checked against Qiskit Aer's exact relaxation channel.
The actual sampler uses disjoint categorical probabilities; the matching
decoder's independent DEM factorization is an approximation where necessary.

Observed failure rate averaged over equally weighted X and Z terminal trials:
| Profile | d3 | d5 | d7 | d9 |
|---|---:|---:|---:|---:|
| R8 reference | 0.11749% | 0.01221% | 0.00305% | 0 observed |
| Optimistic grid | 0.23193% | 0.06866% | 0.00916% | 0.00153% |
| Nominal grid | 6.39191% | 7.35168% | 8.22601% | 9.13849% |
| Nominal + ZZ correlation | 6.87408% | 9.21478% | 11.19385% | 13.42926% |
| Stress grid | 22.89886% | 36.00464% | 44.37866% | 48.12775% |

These are sample estimates, **not** certified extreme errors. Exact one-sided
95% binomial upper limits are stored per axis, including zero failures.
The nominal and stress cases explicitly falsify an unconditional inference
that higher distance always reduces failure. At d9 correlation-aware
matching reduced nominal correlated failures from 8,801 to 7,000 across the
same 65,536 trials; it did not restore suppression.

### Controlled profile sensitivity

Six predeclared synthetic interventions at d5 and d9, both axes, 16,384
shots each (393,216 shots with independent seeds). At d9:
| Intervention relative to nominal | Mean failure |
|---|---:|
| Nominal (separate seed) | 9.20105% |
| Faster measure/reset | 4.59290% |
| Higher T1/T2 | 1.33362% |
| Lower CX error | 3.48511% |
| Lower readout/reset error | 5.21240% |
| Combined | 0.01831% |

The combined **assumed** hardware parameters improved the mean by about
502 times in this panel. These are engineering sensitivity experiments, not
achieved device modifications. At d251 the nominal ideal-grid schedule
duration is 621.44 us (X) with 2.47 us extraction rounds, excluding routing,
control/classical latency, additional preparation and networking. The
126,001 physical slots per memory and 1.26001 trillion slots for simultaneous
10 million memories are prohibitively large. No large-distance extrapolated
physical error estimate is made.

## Historical superconducting calibration / topology test

The public IBM Sherbrooke snapshot from 2025-02-26 is normalized to the
needed per-qubit/operation numerical values, with the original Git blob ID
`5791b9fa73079af21cc9da42088ef4080210655c`. It is not a current
calibration. Source:
https://github.com/Qiskit/qiskit-ibm-runtime/blob/main/qiskit_ibm_runtime/fake_provider/backends/sherbrooke/props_sherbrooke.json

| Historical property | Value |
|---|---:|
| Physical qubits | 127 |
| ECR directed links / admitted | 144 / 134 |
| Bad readout qubits explicitly excluded | 6, 84, 92 |
| Median T1 / T2 | 278.42 / 170.01 us |
| Median ECR infidelity | 0.77881% |
| Median ECR duration | 533.33 ns |
| Median readout error / duration | 1.97754% / 1216 ns |

Routed d3 circuits (17 logical-patch physical qubit locations) require 306
ECR gates per axis, vs 72 original CX operations, and about 83 us modeled
ASAP duration including reset/readout. Both native-gate QPY binaries were
loaded back and ideal Aer verified: all 512 X/Z trials had zero raw
detector or observable changes. Quoted timing uses recorded gate durations,
barriers, explicit dependencies and idle gaps; it omits device-specific
alignment, classical control and pulse overhead.

A second Aer run used the actual snapshot effective active-gate infidelities,
converted to depolarization, asymmetric readout probabilities, and
T1/T2-twirled idle gaps. Reset error was not supplied by the snapshot and is
left ideal. The fixed R8 reference decoder produced X 961/2048 and Z
856/2048 failures (46.92% and 41.80%). A separate fast Stim routed
Clifford replay with symmetric readout approximation, 32,768 shots each
(65,536 shots), confirmed poor performance: X 46.225%, Z 38.165%; the
matched correlation decoder did not improve these outcomes. The 4,096 Aer
noisy shots and 65,536 routed Stim shots are included in the total above.
ECR decomposition is independently unitary-checked. Active gate error is
not double charged with T1/T2 during gates; idle thermal is included.
The larger d5/d7 historical mapping attempts exceeded the bounded local
time budget; no routed d5/d7 success is claimed. Their portable ideal QPY
binaries are included for future routing.

## Reproduction and admission
Python 3.12 and pinned requirements. No account credentials required.
```bash
python -m pip install -r requirements.txt
python verify_manifest.py
python -m unittest -v test_r9
python hardware.py --shots 32768 --distances 3 5 7 9 --out /tmp/hardware.json
python sensitivity.py --out /tmp/sensitivity.json
python snapshot.py --shots 2048 --distances 3 --out /tmp/snapshot.json
python routed_stim.py --shots 32768 --distances 3 --out /tmp/routed.json
```
Export commands overwrite binaries in the working directory; use a scratch
copy for experiments. Different Stim SIMD builds may change seed-level
sample sequences; independent runs should compare statistical intervals
rather than assert byte-identical Monte Carlo results. All frozen evidence
is hash-pinned. No physical deployment, real-time decoder latency, RF pulse
design, coherent/leakage characterization, cryogenic/control system, or
noisy universal gate validation is implied.

Priority: redesign code geometry around actual native couplings and eliminate
SWAP overhead before escalating distance; use real calibration drift,
leakage/crosstalk data and device timing; validate a small live QPU
measurement with independent detector conversion and predeclared decoder
before drawing hardware conclusions.

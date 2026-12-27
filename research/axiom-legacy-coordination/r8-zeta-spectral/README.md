# R8 finite zeta-zero spectral connection and negative truth-table test

Numerically computed 36 selected zeta-zero heights with mpmath 1.3.0
(25 decimal-place working precision). Evaluate truncated known explicit
formula for the weighted prime-power counting function psi at half
integers x, not exact step-boundary values. The finite approximation is

  psi(x) ≈ x − 2 Re sum(exp((1/2+i gamma) log x)/(1/2+i gamma))
              − log(2 pi) − (1/2) log(1−x^−2).

Sieve plus prime-power log weights independently computes actual psi.
No inference about uncomputed zeros or proof of the Riemann hypothesis.
The computed frequencies are not trained on the tested intervals.
Twenty jittered-spectrum controls (matched number and local scale) plus
one uniform equally spaced spectrum use the same formula.

| x interval | simple x approximation RMSE | 36-zero RMSE | random-frequency median RMSE |
|---|---:|---:|---:|
| 500–4000 | 11.176 | 4.848 | 13.736 |
| 10000–30000 | 29.644 | 14.819 | 38.826 |
| 50000–110000 | 54.572 | 30.224 | 77.284 |

This is a numerical demonstration of the genuine spectral relation to
aggregate prime-power counts, not a discovery that the Riemann hypothesis
is true. Windowed 16/64/256 weighted counts are tested too: the 256-wide
window error reduces 16.836→7.264 in the first interval, but only
32.712→32.068 in the last. Finite-frequency resolution deteriorates at
large x. Individual prime prediction using one-step increments:
AUC .574,.520,.508 across the three intervals. A simple small-prime wheel
residue control achieves .965,.949,.943 (AUC counts ties correctly).
Thus the finite zero spectrum has poor individual prime discrimination
at higher x, despite accurately predicting aggregate oscillations.

Actual phase truth positions: 23 admitted nonconstant odd-phase tables
from the R5 frozen independent circuit panel, with no training or selection.
Mean absolute AUC deviation from chance .0556 for zero-spectrum scores,
.0771 for literal prime indicator, and .0794 under 100 random score
permutations per table. Only one nominal p<.05 out of23 tests (no multiple
testing correction applied). No general link to true positions.

## Quantum-style representation

The finite 36-mode sum is encoded as an ideal normalized complex
amplitude overlap with a fixed coefficient state and input-dependent
phase state, padded to64 amplitudes (six index qubits plus one interference
ancilla). The coherent overlap gives the same truncated formula on
512 numerical queries within 1.82e-12 absolute weighted-count units.
This is a virtual amplitude calculation, not a compiled efficient
state-preparation algorithm. At x=100000 ideal Bernoulli shot estimation
would need about254,464 shots for 1-unit RMSE, excluding state preparation,
finite-series error and all actual hardware noise. This makes the
precision cost explicit; classical exact/spectral arithmetic may win.

Reproduce with Python, numpy, mpmath:
- python zeta_experiment.py path/to/extracted/R6 receipt.json --zeros 36
- python spectral_overlap.py receipt.json overlap-receipt.json
- python -m unittest -v

Four tests pass. No papers consulted during invention, no claim of
Riemann-hypothesis verification beyond this finite numerical experiment.

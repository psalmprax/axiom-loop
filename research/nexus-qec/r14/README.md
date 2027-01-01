# AXIOM-QPU R14 — incremental quantum processor and guarded hardware co-design

2027-01-01. Research increment on R13, not a change to the incumbent
competition decoder, production policy, or physical quantum hardware.
The design uses addressed classical state, exact symbolic execution where
tractable, incremental syndrome and posterior updates, causal pilot feedback,
and independently replayable evidence. All timing below is local CPU timing.

## Workstreams and evidence

| Workstream | Implemented and measured | Scope |
|---|---|---|
| QWP-01 | Delta journal: 1,024 addressed 256-bit registers, 2,048 transactions, 8,192 writes; exact APEDP replay | Single writer, expected-head protection, not authenticated distributed storage |
| QWP-02 | Shared XOR processor: X 6,836 to 5,015 XORs, Z 6,924 to 5,023; 40,000 matching event updates, 19.48x/28.76x faster than full recomputation | Actual R13 fault-alternative parity maps; categorical sampling is separate |
| QWP-03 | Signed Walsh posterior: half the dense transform dimension (33,554,432 to 16,777,216), 1.86–2.16x full rebuild acceleration; no changed decisions relative to original reference | One logical observable, bounded model; numerical full-table checks and exact small rational checks |
| QWP-04 | Causal pilot-only controller, a common X/Z layout gate, hysteresis, out-of-bank discrepancy guard, exact state checkpoint/resume | Simulated stochastic drift; no physical feedback command |
| QWP-05 | Exact Clifford+T typed circuit execution and direct polynomial-ring reference, 18 circuits, 400 basis probabilities | Supported gate set; no unrestricted scalability claim |
| QWP-06 | 256 structured qubits, 128 phase-entangled Bell pairs independently checked, 384 factored support records; 64-qubit GHZ+T MPS with 504 complex entries, zero discarded norm in this case | Structure-specific; not a general 256-qubit statevector |
| QWP-07 | Processor compiler, native XOR-ratio convolution and adaptive common-layout search; QPY and Stim artifacts | Device graph simulation, not production hardware mapping for arbitrary devices |
| QWP-08 | Same evaluation shots and model bank across policy arms; declared frozen thresholds and fresh confirmation episodes | All pilot budgets, layout overhead and negative results retained; no claim of general RSI |
| QWP-09 | CPU benchmark, device-only CuPy benchmark implementation, time-bound calibration and chronological fixed-layout pilot/evaluation receipt contract | No GPU or QPU available; no live submission or provider attestation |

The native update applies a local factor ratio by XOR convolution to the
entire signed table, not merely to a preprocessing cache. Eight rank-one edits
per basis: X 34.849 to 0.537 s (64.96x), Z 32.512 to 0.557 s (58.42x).
Another test uses four rank-four and four rank-one edits per basis:
6.68x/10.34x improvement, no nontrivial decision disagreements.
Absolute mass error about 1.4e-17 in rank-one test, risk error <=2.23e-16.
These speedups are for the selected local changes, not complete quantum jobs.
At 4,194,304 states, eight four-term native updates took 0.023 s (one CPU
thread) and 0.030 s (four threads); multithreading did not improve this sample.

## Frozen adaptive-layout confirmation

The first adaptive decoder and first layout-transfer experiments failed
strict joint admission. A new search examined nine nominees and three finalists.
The subsequent 12-episode robust exploratory run improved counts but also
failed the simultaneous significance criterion. Those negative results are
preserved. The frozen policy (posterior >=0.995, predicted improvement >=0.015
in each basis and bounded model discrepancy) was then tested on 32 fresh
episodes per matched/transfer panel, 12 epochs per episode.

| Panel | Basis | Fixed layout failures | Guarded failures | Wins/losses/ties | Exact one-sided sign p |
|---|---|---:|---:|---|---:|
| Matched | X | 437679 | 406332 | 20/0/12 | 9.536743e-7 |
| Matched | Z | 411121 | 388499 | 20/0/12 | 9.536743e-7 |
| Transfer | X | 446207 | 414581 | 18/0/14 | 3.814697e-6 |
| Transfer | Z | 426801 | 405877 | 18/0/14 | 3.814697e-6 |

All four pass the declared 0.0125 simultaneous line. 1,721,808 to 1,615,289
failures, 106,519 fewer (6.19% relative; roughly 1.69 percentage points).
6,291,456 selected evaluation shots; 12,582,912 actual evaluation shots
across both layouts, plus 3,145,728 pilot shots. The four probes are extra
operational cost: 50% of selected evaluation volume; fixed comparator was
given the same model bank and pilots. The alternate layout costs 174 versus
168 ECR and 53.710 versus 44.971 microseconds, and 17 versus 18 physical sites.
It is selected in 68/384 and 83/384 epochs. These are modeled circuits under
historically anchored synthetic noise, not observed physical error rates.

Across all four campaigns, 25,165,824 evaluation shots and 4,816,896 pilot
shots were simulated (29,982,720 total; no actual trillion-agent execution).
Raw episode aggregates, seeds, binary digests, frozen plans and independent
receipt replay are in this directory.

## Reproduction and safeguards

Use the synchronized companion commits in scripts/research-project-pins.txt,
Python 3.12 and r9/requirements.txt; the R14 workflow lists the exact paths
and test command. Set OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1 and PYTHONPATH
to AXIOM-LOOP, R14/R13/R12/R11, companion source directories, APEDP root and
MAG-GRAV omega. Build the native library:
```sh
g++ -std=c++20 -O3 -fopenmp -shared -fPIC xor_delta.cpp -o /tmp/xor_delta.so
export QWP_NATIVE=/tmp/xor_delta.so
python verify_qwp_receipts.py
```
The replay validates receipt hashes, episode census, exact sign tests, artifact
hashes and frozen confirmation binding. It does not independently resample
every simulated shot or attest a provider. Additional exact certificates are in
APEDP's nexus_qwp_r14 implementation, and comparisons in execution.json,
full-delta.json, full-delta-mixed.json and the APEDP R14 evidence document.
The fixed common-layout live decoder replay in qpu_replay.py requires a
fresh compatible target calibration; it rejects synthetic plans unless explicitly
in test mode. A provider adapter and live adaptive layout switching still
require an authorized actual QPU, fresh calibration, and job receipts.
accelerator.py executes real GPU computations only if a CUDA device is present.
No GPU was present; no GPU timing was inferred.

Targeted R14/R13 regression: 29 passed. A much broader APEDP run (290 collected,
one skipped) reached the native GA test before the 180-second local limit;
its full outcome is unknown. The controller checks all recorded confirmation
guard actions and resumes deterministic state; this is not provider-attested
or a substitute for live hardware testing. Hosted CI must be checked separately.
No competition record, general hardware error bound, or near-zero physical
logical error is claimed.

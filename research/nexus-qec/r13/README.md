# NEXUS-QOS OMEGA-HW R13: hardware co-design
Experimental research; all quantum failure rates below are modeled, not QPU measurements.

## Reproduce and inspect
The native placement annealer, exact linear CNOT tree lowering, CSS core removal,
and independent verifier use the four pinned companion revisions in the R13
workflow. Run the workflow's focused tests first. Build placement.cpp with
`g++ -std=c++20 -O3 -shared -fPIC placement.cpp -o placement.so`. See the Python
entry points of joint_search.py, confirm.py, calibration.py and exchange_joint.py.
joint.json is content-addressed via receipts.load_joint(); the split parts retain
all original training/final records. Reproduction of the expensive search may
overwrite joint.json; use a scratch clone. Pulse receipts are in MAG-GRAV's
omega/evidence. Binary digests are recorded in the individual receipts.

## Results and admission boundaries
* 977 existing code witnesses, 966 distinct reduced bases, 67 exact factor
  reductions. 136 evaluated common X/Z designs, 17,272,000 native placement
  proposals. This is not a new literal ten-trillion-agent run.
* Common distance-3 contender rot-13-0-0: 168 ECR, 18 physical sites, 44.970667 us.
  X incumbent: 237 ECR, 17 sites, 68.174222 us; Z incumbent: 228 ECR, 17 sites,
  58.148 us. Width increases by one. Native binary checks and exact dirty-tree
  basis maps plus independent projected-mass bounds and fresh confirmation
  separate all eight X/Z strata at simultaneous confidence; 2,097,152 fresh shots.
* Resource-selected distance-4 CSS core: n=12, 363 ECR vs 699, 23 vs 25 sites,
  121.394 vs 211.627 us. BP-OSD sampled logical failures are mixed (X better,
  Z worse); no claim of circuit-level fault-tolerant distance or strict
  logical-error improvement. The other model-selected d4 contender is rejected.
* Historical IBM calibration sources are pinned by original source/blob;
  Brisbane, Kyiv, Osaka snapshots add cross-device replay. Calibration-aware
  placement improves both X/Z on Kyiv and Osaka, but Brisbane is mixed; increased
  route/site count can be justified by more favorable measured noise.
* MAG-GRAV optimized two waveform objectives, 3,843 proposals each. Balanced
  waveform reduces finite-temperature mean leakage 2.5114e-5 -> 5.1655e-6 and
  mean infidelity 0.00118408 -> 0.00113514, but worst infidelity increases.
  Both candidates meet synthetic bandwidth/slew/tail limits vs baseline;
  neither is a strict unconstrained error admission. Fabrication and
  temperature/filter tolerances are hypothetical, not measured process data.
* Exchange-native counterfactual: use actual Brisbane coherence/frequency data,
  two square-root iSWAP pulses per CNOT, exact ideal CNOT identity, projected
  Pauli twirl and gate-boundary absorbing leakage. Compare both waveforms on
  both mappings. This is not a measured exchange gate, not a reconstruction
  of IBM ECR, and assumes calibrated resonance and independent gate survival.
* live_contract.py freezes randomized interleaved X/Z candidate/baseline shots,
  rejects stale live calibrations, checks the native target and circuit digests,
  and independently decodes raw counts. It never submits jobs; synthetic replay
  is explicitly separate from externally supplied counts; provider authenticity
  is not attested. No real device job or fabrication measurement was obtained.
* No direct near-zero circuit error target achieved. No DQI circuit change,
  hardware or submission replacement, master merge, or alteration of APEDP
  governance. The new research candidates are not automatically defaults.

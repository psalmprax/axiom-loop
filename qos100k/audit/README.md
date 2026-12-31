# Independent virtual machine audit

This directory intentionally separates four claims: actual connected ideal
state samples, exact small-circuit semantics, complete measurement-free
reversible circuit optimization, and separately specified modeled-noise
QEC. No result implies arbitrary 100,000- or 10,000,000-qubit dense
statevectors, general universal speedup, or physical quantum hardware.

## 100,000-wire verified evidence

- Actual pinned Stim 1.16.0 stabilizer backend reexecuted both archived
  8192-shot GHZ Z/X panels and fresh distinct-seed 8192-shot panels. Every
  wire is involved in the complete connected CX spanning tree and measured.
  The independent streaming audit consumes all packed outcome bytes,
  checks Z equality and X even parity, hashes the exact bytes, checks
  nontrivial marginals and selected parity probes, and rejects low-diversity
  X output. All four executions had zero invariant failures. Each fixed
  two-witness family has simultaneous one-sided 95% Clopper-Pearson upper
  0.00045020129670868416 (0.0450201297%), below 0.05%. The displayed beta
  quantile is numerical; the strict threshold decision is exact integer
  comparison of the binomial CDF at 1/2000 against 1/(20×family size).
  This is a workload-specific ideal output invariant bound, not a physical
  noise, general fidelity, or universal algorithm error rate. Zero CCX/CCZ
  because the GHZ workload is Clifford; that is not a non-Clifford result.
- 55 fresh 2..12-qubit general Clifford circuits against actual Stim tableau:
  1,045 signed Pauli expectations agree exactly with independent dense and
  Heisenberg oracles. Max state amplitude deviation 6.05e-9 from Stim's
  complex64 statevector; separate numerical error, not stochastic error.
- 33 fresh 2..12-qubit exact tensor Clifford+T/CCX/CCZ circuits, 3,084
  independent amplitude checks (full vector for 2..8), max 2.01e-16,
  exact norm, atomic cap refusal.
- Actual 100k connected exact MPS phase-chain has 33,333 CCX and 33,333 T
  gates, 99,999 chain CZ edges, and independent verification of all-edge
  nonseparable phase witness, three exact amplitude receipts, full uniform
  transcript, and local-H nonuniform transcript. Independent analytical
  threshold (2±sqrt(2))/4 reproduces the latter exact bytes/digest.
  Single samples are not a statistical non-Clifford error-rate panel.
- Actual 100k-wire reversible compiler programs independently checked
  against all 1,171 specified block matrices using exact quadratic ANF for
  every output wire; source/optimized/strong agree, plus independent dirty
  128 basis lanes each. 1,268,458 source CCX→10,786 optimized CCX (the
  strongest comparison had 42,184 CCX); heldout1,202,942→12,142 CCX
  versus42,062 strong. Actual V2 independently exact across all100k
  wire ANFs, with 471,950 and531,562 CNOTs respectively. Same CCX count;
  no runtime superiority claim from the independent audit. sum of independent block ranks
  10,786 is also a lower bound for any measurement-free X/CX/SWAP/CCX
  implementation of this fixed Boolean map: each CCX adds at most one
  nonlinear Boolean quotient class modulo affine functions and output
  monomials across blocks are independent. Not an arbitrary quantum lower bound. All wires used, but the
  compiler workload consists of disconnected blocks, largest129, unlike
  the connected GHZ and tensor workloads.
- QEC eight actual circuit-level surface-memory rows ×200,000 shots
  independently replayed using pinned Stim/PyMatching and exact confidence
  calculations. d7 p=.001 per-logical X/Z upper0.0061393%/0.0053399%.
  Adverse p=.005 fails. 100k-wide union bound from those sampled per-logical
  bounds remains1; not a 100k joint noisy guarantee. Separately, independent
  16,384-pattern Hamming parity-check CSS census and exact rational
  composition confirms ideal recovery only, at p=.001 level2 4.9M
  physical data wires for 100k logical yield 0.0352166571% union upper.
  Reproduced actual73.5M physical draws and1.5M logical blocks in the
  independent fullwidth seeded sampler using separate syndrome table.

- Connected 100k pure-cubic hypergraph: actual baseline66,666 CCZ→33,333
  CCZ with66,666 added CX (total166,666→199,999, not total-gate savings).
  Independent all8 exact global Pauli means, fresh full-width dirty64 lanes
  (6.4M wire-bit checks); cubic contraction support rank99,999 proves
  33,333 is a minimum within any affine-diagonal CCZ phase-polynomial
  implementation of this fixed cubic map, not arbitrary quantum gates.

## 10,000,000-wire evidence

- The exact GHZ-support sampler (not literal execution) independently
  regenerated and hashed all 20.48GB of archived raw packed Z/X outputs,
  8192 each, identical digests/counters with zero invariant failures and
  strict exact CP upper0.04502013%. The literal actual Stim receipts for
  64 each have a separate upper5.6009% and do not meet0.05%; no independent
  literal replay was claimed in this audit. Preserve the method distinction.

- Root connected phase-chain source CCZ100,000→50,000, all 10M wires and
  9,999,999 chain CZ edges. Independent fully expanded gate hashes match,
  fresh full-width dirty64 lanes (640M wire-bit checks) restore every
  value and phase. All nine global Pauli means analytically derived
  from GF(2) derivatives without the producer's transfer recurrence.
  Query7 has exact mean +2^-50,000 because the 2k linear forms
  A_i=x[3i]+x[3i+1], B_i=x[3i+2]+x[3i+3] are jointly independent and
  each product parity contributes1/2. Independent six actual small
  producer executions match dense 3,344 full-state amplitudes and54
  Pauli means. This is a restricted symbolic phase-state machine,
  not arbitrary 10M Clifford+T. Cubic contraction support rank150,000
  proves50,000 CCZ is the minimum in the affine-diagonal phase-polynomial
  model, not unrestricted quantum/measurement-based gates.
- Actual 10M interned-tensor backend full measured transcript independently
  regenerated without importing MPS code: all10,000,000 raw bytes exactly
  match SHA534f428d..., 3,333,333 nonuniform conditionals, 6,666,667
  uniform,13,333,493 random bits,4,997,697 ones. For H at all nonadjacent
  targets, conditional right-neighbor threshold (2±sqrt(2))/4 with sign
  from preceding H result and left neighbor. Independent SplitMix64 and
  exact integer surd comparisons reproduce seeded transcript. One
  mathematical/model-specific measured transcript, not generic error-rate
  proof.
- Independent d15 phenomenological surface-memory bound: actual graph
  from separate X/Z circuits at independent data/readout Bernoulli .001
  and ideal gates/reset, 3360 detectors,9658 edges, independently
  reconstructed predecessor-list tilted-count DP with exact outward
  integer rounding and finite/tail/hash equality. Separate X/Z
  10M-logical union upper0.0003182155224180164=0.03182155%, requiring
  modeled4.49 billion physical data+measurement wires per basis.
  This is an analytical modeled memory protection bound, not a
  fully noisy 10M computation or physical simulation. Separate CSS
  ideal-recovery level3 3.43 billion physical data wires union upper
  0.0000000013852720418215352, level2 fails at10M.

## Fail-closed admission and reproducibility

Production ideal GHZ entry point is verify_pinned_ghz, which verifies
the actual local backend source SHA and identity/version; the injected
executor lower-level routine is only a unit-test seam, not an execution
attestation. Receipts/digests are not cryptographic proof of external
execution: the audit obtains streamed bytes from actual pinned backend
reexecution. It rejects zero/incomplete/overshoot shots, malformed
padding, wrong gates or workload hash, unsupported mid-circuit
measurements, disconnected/allocation-only claims, forged backend
source, changed metadata, allzero and duplicate X sample anomalies,
and wrong invariant signs. The threshold is defined only for
predeclared workload-specific failure events. Independent noise oracle
supports explicitly specified after-gate Pauli faults for deterministic
Pauli observables; unrelated noisy protocols fail closed.

Run from repository workspace using the same pinned environment:
- qos100k/venv/bin/python qos100k/audit/test_audit.py
- qos100k/venv/bin/python qos100k/audit/run_ghz.py
- qos100k/venv/bin/python qos100k/audit/dense_panel.py
- python qos100k/audit/tensor_panel.py
- python qos100k/audit/tensor_large_audit.py
- python qos100k/audit/compiler_audit.py
- python qos100k/audit/compiler_extended.py
- qos100k/venv/bin/python qos100k/audit/qec_audit.py
- python qos100k/audit/stream10m_audit.py
- python qos100k/audit/hypergraph100k_audit.py
- python qos100k/audit/tensor10m_audit.py
- qos100k/venv/bin/python qos100k/audit/qec10m_audit.py
- qos100k/venv/bin/python qos100k/audit/ghz10m_audit.py

Source snapshots, results and version pins retained in independent audit
manifest. Numeric runtime figures are observed measurements only.

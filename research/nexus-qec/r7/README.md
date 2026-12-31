# NEXUS-QOS R7 — integrated exact discovery and live logical computation

31 December 2026. R1–R6 source and evidence remain immutable. The five master branches preserve the pre-R7 synchronized stage commits. This increment targets the five outstanding capability and validation gaps. It is an executable research increment with explicit evidence boundaries.

## Actual implementation and measured evidence

| Workstream | Measurement |
|---|---|
| Autonomous exact linear synthesis | All 168 invertible three-wire maps solved on a bidirectional line. 752 total CNOTs, vs Qiskit level 3 1,139, Qiskit KMS 1,788, TKET CliffordSimp 1,231. Each output independently checked for unitary equivalence and local connectivity. This is a fixed small exhaustive family. |
| Live logical architecture | Three d3 rotated patches, 51 modeled physical qubits. Shortest remote logical CX preserving an unknown middle lane uses 4 rather than 7 nearest-neighbor logical CX operations. Each logical CX followed by a full extraction round. |
| Proof and regression | Six signed logical Pauli flows, all 8 inputs in each of X/Z bases, exact physical single-location fault signature lookup, all 7 nonzero logical parity projections independently audited. For each basis, 13,515 categorical alternatives in the shorter design, 22,056 in the original. The statement covers one physical location under the model. |
| Automated optimization | Five candidates, 12 actual accepted evaluation jobs, path-independent deterministic Pareto selection; original/selected evaluated on a separate final seed. Reopened checkpoint has identical receipt with no new completed evaluation calls. Full independent revalidation does recompute results. |
| Confirmation | 131,072 shots per arm/basis. Original 16,830 joint block failures across 262,144 independent X/Z trials, selected 6,898 (59.01% fewer). Shorter-only and native-X-only factors separately tested. This is sampling, not an extreme-error certificate. |
| Physical portability | Independent Qiskit Aer simulation of 51-qubit physical circuits passes; 16 routed trials on the same synthetic 51-node line also pass ideal replay. Mapping cost is large, varies by seed. The heuristic is retained as a candidate, not claimed universally superior. |
| Actual classical feed-forward | Two Steane-encoded lanes with two measurement-conditioned recovery cycles and transversal logical CX between them. 680 scenarios, 5,440 shots, no logical or syndrome errors; disabling feedback gives 32/32 failures in the negative control. Ideal extraction/correction and at most one injected data Pauli, not circuit-level noisy syndrome recovery. |
| Exact BB geometry discovery | Eight finite weight-5/6 panels over 3x4, 4x4, 3x5 and 3x6 tori. 1,489,224 ordered raw pairs reduced to 3,570 translation/swap representatives; 542 connected nonzero-dimension codes, all 542 exact minimum distances. Eight unique panel-frontier representatives independently confirmed using IBM's public MILP evaluator, including [[30,4,6]] and [[36,4,6]]. These are discoveries within this bounded search, not claims of mathematical novelty against the literature. |
| Equal CPU search | Four policies on 12 fixed 100 ms CPU budgets each, including construction and truth-table verification; packed eager median 1,633 verified tasks, strongest original policy median 1,167.5 on this host. Earlier incremental-only experiment did not beat eager on median. These are fixed representations, not general recursive self-improvement. |
| Decoder improvement | Matched confirmation of 65,536 trials: original exact-lookup + graphlike fallback 1,710 failures; exact-lookup + sparse full-hyperedge BP-OSD fallback 747. All returned physical error predictions satisfy syndrome parity. More CPU time means this remains an accuracy/latency Pareto tradeoff rather than automatic promotion. |
| Logical universal gate set (ideal resources) | Exact H, CX, and measurement-conditioned T injection on Steane codewords. All 256 Walsh coefficients, 256 CX cases, 16 physical readout branches, 128 single-readout corruption cases and 64 independent Qiskit 14-qubit coherent-state measurement branches pass. No certified noisy magic-state preparation or full noisy universal execution. |
| Direct memory bound at d101 | Both actual physical graphs independently rebuilt by [GitHub Actions run 53034850497](https://github.com/psalmprax/axiom-loop/actions/runs/53034850497) using the scaled exact conservative recurrence (384 steps). X 6.062312175159048e-25 and Z 6.061671376471e-25 probability upper bounds for 10 million memories; exact combined 1.2123983551630048e-24 probability (1.2123983551630048e-22%). The original 1e-23 probability target is met by 8.248x in this model, with 20,401 physical qubits per logical memory and 204,010,000,000 slots for simultaneous 10M memories, before control or other resources. Local X certificate and union independently match the hosted JSON byte-for-byte in value. Not an error bound on live universal circuits or QPU hardware. |
| Direct memory bound at d51 | Actual d51 X/Z graph regeneration and 160-step exact original recurrence: 6.298923510928268e-9 joint probability upper vs 6.300547854886302e-9. A 0.02578% certificate tightening, meaning the remaining ratio to 1e-23 is 6.298923510928268e14. Zeroing the remaining tail alone would still leave almost the entire gap. No live-gate, hardware, or arbitrary algorithm error certificate is inferred. |

Physical native counts in the confirmation arm: 927 → 684 two-qubit gates, 2,211 → 915 idle locations, 92 → 50 ticks, 51 → 51 physical slots. Native X reset/readout is explicitly assumed at the same modeled probabilities. Generic hardware lowering introduces physical H gates and SWAP routing overhead. Full physical gate count includes extraction.

## Industrial interoperability

The attachment's cited systems are independently developed. This increment runs public tools or matched open-source interfaces where they are actually accessible.

| Comparator | What actually ran |
|---|---|
| Google AlphaEvolve | Public architecture reviewed. No direct service/model execution or comparable end-to-end search budget is available. The local fixed-budget policy test is a transparent non-neural comparison, not AlphaEvolve. |
| IBM qcode-discovery | Public repo at da9178fd65ffc2eec3dab46089f9879eb02d4b23. Actual code construction and exact MILP (no early stop) for 8 frontier representatives. No LLM ensemble or proprietary credentials used. |
| Microsoft QDK-EC | Version-pinned binar rank checks for the same codes; paulimer signed Pauli images checked for all 168 linear maps, 1,008 generator comparisons. |
| NVIDIA CUDA-Q Logical | v0.2.0 preview, actual P0 program compilation and resource estimation: 7/4 logical CX operations on 3 logical lanes. No device claim or compiler superiority is inferred from this reconciliation. |
| NVIDIA TCBP-JOBS | Actual public NVIDIA DEM conversion source at 3e2180bc13a0ccb4db1ccb06d345a554a2aa5c38, exact matrix/observable/rate agreement on two joint circuit DEMs. Export of identical H/O/rates/syndromes to an optional local NPZ. TCBP-JOBS kernels and hardware latency require a GPU. The CPU LDPC BP-OSD comparator is labeled separately. |
| Quantinuum | Dynamic mid-circuit correction and negative controls reproduced in Aer, no Helios or QPU access and no claim of equivalent universal fault-tolerant execution. |

Primary external references:

- https://deepmind.google/blog/alphaevolve-impact/
- https://github.com/qiskit-community/qcode-discovery
- https://github.com/microsoft/qdk-ec
- https://research.nvidia.com/publication/2026-09_cuda-q-logical-retargetable-compilation-fault-tolerant-quantum-computing
- https://github.com/NVIDIA/cudaq-qec
- https://research.nvidia.com/publication/_tcbpjobs-gpu-accelerated-quantum-error-correction-decoding-and-noise-learning-near
- https://www.quantinuum.com/press-releases/quantinuum-demonstrates-first-fault-tolerant-quantum-computation-enabled-by-real-time-gpu-decoding

## Reproduction and safeguards

Use a fresh Python 3.12 environment. Install requirements.txt for the core or requirements-external.txt for the vendor checks. The external environment intentionally uses the newer SciPy dependency required by qldpc, independently of the frozen R6 environment.

```bash
python -m pip install -r requirements.txt
python -m unittest -v test_r7 test_extension
bash replay.sh /absolute/path/to/new-campaign
python validate.py --receipt /absolute/path/to/new-campaign/receipt.json
```

Clone the pinned public IBM/NVIDIA repositories outside this directory and run:

```bash
python -m pip install -r requirements-external.txt
python validate.py --ibm-source /absolute/path/to/ibm --nvidia-source /absolute/path/to/nvidia
python industry.py --nvidia-source /absolute/path/to/nvidia --out /absolute/path/to/export
```

The GitHub Actions R7 workflow independently repeats core and external tests. The separate high-distance workflow builds the actual X and Z graphs and runs the single-edge exact scaled nonbacktracking path recurrence on separate hosted CPU runners. It aggregates only completed same-distance axes with exact rational arithmetic. The conservative recurrence sacrifices R6's paired-path improvements to make higher distance feasible. It has an independent small exact test and a full d51 X replay. Distance 101 has now been evaluated directly in both axes; exact JSON receipts and job/artifact provenance are committed. Normal CI verifies the stored union arithmetic, and the separate high-distance workflow reproduces the full graphs. No extrapolated target attainment is admitted. Prepare and run extend.sh with the original sealed R6 graphs to reproduce the 160-step result. Large graphs and checkpoint databases remain outside Git. Existing R6 seven-track anchors continue to use their original sources.

The campaign is bounded, non-neural, independently checked optimization; reuse of a frozen choice or same-seed transcript is not new scientific evidence. The direct target is now met only for the modeled projected-MWPM terminal memory workload. The exact universal gate primitives use an ideal encoded magic-state resource, not fault-tolerant noisy magic-state production. No physical QPU, GPU execution, general equal-cost RSI, or extreme logical failure guarantee for arbitrary live algorithms follows from these records. The R6 conditional terminal outer-code composition is a different scope and must never be substituted for the direct target. Do not silently relax the verification model.

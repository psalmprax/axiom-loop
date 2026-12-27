# AXIOM-QDC R4 — algebraic workspace and multi-engine discovery
2026-12-27; exploratory, not preregistered or cold-reviewed. All eight workstreams were investigated together. No deployment, stage merge, competition replacement, protected holdout access or APEDP acceptance threshold change. See [R4 plan](AXIOM_QDC_R4_PLAN.md).
 
## Implementation and evidence

| ID | Implemented | Observed result / remaining obligation |
|---|---|---|
| R4.01 | Source-free bounded nonlinear ANF XOR and phase specification; shared-product synthesis; exact arbitrary-target and clean-scratch verification | 21 generated examples, 12–128 inputs; 9,415→5,214 CCX, 7→17 CCZ, 9,503→5,361 total gates, summed widths 1,302→1,398. Not arbitrary quantum algorithm invention. |
| R4.02 | Symbolic virtual accumulator plus checkpoint affine-dependence projection in five actual DQI windows | Pointwise scratch 60→49/54/54/41/40, full windows still peak at 60. No 889-qubit complete decoder or official new verification. |
| R4.03 | Unified source compiler portfolio (internal, Qiskit 2.6.3, TKET 2.18.6, PyZX 0.10.9); source fallback and exact selected-candidate admission | 26 reused R3 cases; internal 128 T / 428 CX / 933 gates / 315 summed depth, portfolio 122 / 262 / 774 / 212. Selected internal 10, Qiskit 9, PyZX 6, TKET 1. No universal external superiority claim. |
| R4.04 | Exact relative trace of U†V using affine path constraints and factorized parity phases | 5 mixed structured examples 16–256 qubits, max factor component 6, max work 25,472; 5 T mutations rejected. High-width connected factors and unsupported gates fail closed. No general polynomial-time equivalence claim. |
| R4.05 | Context-adaptive policy selection with charged baseline, training and search CPU | 3 seeds, 12 training and 24 evaluation cases per seed, 1.2 s nominal per arm. See budget table. Not strict equal CPU or open-ended RSI. |
| R4.06 | Deeper MITM, SU(2) commutator refinement, exact rational single-angle bounds and compositional Pauli products | 8 single Rz targets 1.549e-6–3.898e-6 upper operator-norm error, 518–602 T/Tdg; four rotations on four qubits at 9.791e-6 upper error, 2,260 T/Tdg, 10 CX, 5,136 gates. Not general SU(2^n) synthesis or T-optimal. |
| R4.07 | Exact iid Pauli maximum likelihood via integer convolution, code-orientation search and exhaustive selected decoding | 2,283 orientation probes, 6 selected exhaustive cross-checks. Channel-specific improvement for 6 and 7 qubits; no proof of novel code or real fault tolerance. |
| R4.08 | Actual CPU batch fault propagation and Qiskit statevector timing | 2,388 scalar cross-checks; 0.786–1.301 million enumerated faults/s, 17 statevector cases, 1.324× median speedup, 15/17 faster, max numerical difference 1.57e-15. Actual GPU/QPU execution unavailable. |

## DQI architectural experiments
The source is the existing 170,109,031-instruction 900-qubit R11 KMB with 840 data and 60 scratch qubits, SHA-256 `89c87e70e977f90065561ca4fa2fd68ba0e454b5c1bb81bc04c38a62c9da7177`. The bound lifetime scan supplies clean-start premises. Exact simulation relations preserve values, phase, scratch restoration and unchanged measurement/guard operations on the declared subspace. Virtual expressions must be materialized before unsupported uses. Projection inserts independently verified relation decompute/recompute sandwiches. The profile measures live original scratch intervals minus certified virtualization ranges (augmented trace for projection), not a newly allocated whole decoder. Pointwise witness 889 does not imply width 889. All five windows still peak at 60.

| Source instruction | Window start | Window end exclusive | Prefix-only live at witness | Combined live at witness | Combined CCX delta | Whole-window live peak |
|---:|---:|---:|---:|---:|---:|---:|
|112457060|112439919|112468755|49|49|+919|60|
|117696206|117680659|117706381|54|54|+28|60|
|158618161|158610171|158623173|54|54|0|60|
|165090751|165074136|165105821|51|41|+2430|60|
|169386551|169376900|169401621|51|40|+6487|60|

The combined experiment proves new usable local representations; it worsens local Toffoli cost and still needs simultaneous interval coverage and a global lifetime allocation. Retain the incumbent. No official simulator run for R4 because no full candidate was emitted. Negative results are preserved, not reinterpreted as a record.

## Total-budget adaptive compiler
CPU time includes direct baseline, training and search; replay time separately measured. No late candidate admitted after cutoff. Physical computation can overrun when an in-flight call finishes.

| Policy | CCX | CCZ | Total gates | CPU ms | Replay ms |
|---|---:|---:|---:|---:|---:|---:|
|Greedy|25662|78|26102|3615.887|72.162|
|Largest|21223|1|21852|3641.945|68.218|
|Random|23434|79|23836|3629.277|70.222|
|Uniform|22579|76|22998|3610.034|59.372|
|Adaptive|19700|67|20278|3664.995|54.889|

Adaptive training cost 838.631 ms, CCX improvement 7.18%, combined CCX+CCZ improvement 6.86% versus strongest fixed aggregate. Wins/losses/ties versus best per-seed fixed: 36/9/27 with lex gate objective. Adaptive actual search+training+baseline CPU 0.63% higher; including replay about 0.26% higher. Same generated task families, not a blind/cross-domain evaluation. Does not demonstrate strict budget equality or recursive redesign of its own engine.

## Quantum codes and execution
IID Pauli channel (I,X,Z,Y) = (9850,20,120,10)/10000. 4,096 graph proposals per n; orientation comparisons are bounded but graph search budget is additional. Five-qubit established perfect code, padded six-qubit comparator, locally oriented seven-qubit Steane comparator. Exact rational denominator/numerator in receipts.

| n | Baseline failure | Selected graph failure | Relative reduction |
|---:|---:|---:|---:|
|5|0.0021738862463|0.0021738862463|0%|
|6|0.0021738862463|0.001735807680208471|20.15%|
|7|0.001841520006226507|0.0013214573314267197|28.24%|

Six-qubit candidate regresses on both depolarizing and reversed-bias controls; seven-qubit improves on both in this panel. No novelty/equivalence-class exclusion or equal total code search budget demonstrated. Bare-ancilla two-round syndrome extraction still has logical ambiguities under modeled single faults (seven-qubit ideal final syndrome: 8→4; observed-only: 17→16). Not fault tolerant. CPU AMD EPYC 9V74, NumPy 2.3.5. Physical hardware absent; numeric statevector timing is a diagnostic not exact circuit proof, not QPU execution.

## API and replay
`compile_architecture(spec, portfolio=True)` dispatches bounded source circuits through the portfolio. Symbolic specification `axiom.qdc.symbolic/v1` uses input count, output lists of integer monomial masks (XOR semantics), and phase list; zero mask is the constant 1. Native dispatch checks ceilings. Arbitrary-angle and multiqubit Pauli-product synthesis callable via `axiom_loop.research.omega_qdc_angles_r4`. APEDP verification is separate from all proposers; the five Lean R4 identities are local algebra laws, not a full Lean proof of the compiler.

Reproduce panel scripts under `scripts/research/omega_qdc4_*.py` using pinned sibling repos. Replay all selected mathematical receipts and the optional exact DQI local transformations:
```sh
export PYTHONPATH="$PWD:../science:../axiom-gtc/src:../non-neural-program-search/src:../mag-grav"
python scripts/research/omega_qdc4_replay.py docs/evidence
python scripts/research/omega_qdc4_replay.py docs/evidence --dqi-source /path/to/r10-rebuilt-pruned.kmb --lifetimes /path/to/final.lifetimes.tsv
bash scripts/test_research_projects.sh
```
Ten compressed R4 evidence files in `docs/evidence/` bind selected gates, certificates, budgets, local DQI inputs and actual CPU timing. Timing is not reproduced by mathematical replay. Source and lifetime inputs must match SHA-256. Replay checks 21 symbolic, 26 selected portfolios, 5 traces, 16 rotations, 2,283 code orientations, 6 exhaustive selected code decoders, 2,388 fault patterns, 465 RSI selected cases and ten actual DQI local certificates. No new complete circuit. 

## Local validation
- Pinned cross-repository current integration: 189 passed in 28.85 s (exact published companion commit trees read back).
- APEDP prescribed regression: 315 passed in 113.31 s, 185 warnings (existing numerical domain/deprecation warnings; not a cold review).
- Focused five-repository R4 tests: 11 passed.
- Lean 4.24.0 kernel: eleven proof files, including OmegaQdcR4; all passed. Local identities are not a full Lean formalization.
- Full compressed receipt replay, including both DQI families against source and lifetime hashes: passed. Runtime tests and selected certificate counts overlap; do not sum them as independent proofs.
- Hosted CI and real hardware remain separate acceptance obligations; keep existing draft PRs.

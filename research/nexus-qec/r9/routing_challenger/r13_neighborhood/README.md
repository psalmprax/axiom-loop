# R13 native routing and exact synthesis: incremental research challenger

Pinned requested PR #15 ref 0dc5f95401d72b07e0b24e6f44a799d2be93f4fc. GitHub connector read exact blob hashes (see manifest) and they match local actual R13 X/Z binary/Stim and R9 simulation sources byte-for-byte. Previous 144 ECR challenger X/Z QPY from earlier isolated exact Clifford benchmark is input. The original R13 168 ECR common route and 18 physical sites remain unchanged. No GitHub writes. Complete 889/887 decoder score not addressed with this memory-extraction workload.

## Negative synthesis and scheduling results
- Forward/back 4/5/6-wire block Clifford AG/greedy synthesis, 5 relabelings, connected dirty-bridge expansion, signed tableau and target checks: 381 block occurrences, no strict ECR gain or globally admitted route.
- Exact local Clifford quotient BFS: native Pauli-axis quarter-turn symplectic transvections, output-local equivalence represented by the span of each pair of X/Z output columns. Every transvection independently checked against Qiskit Clifford. Bounded caps 3, 4 and 5, max bank 253,471 quotient states (including shallower depths), 410 + 160 + 160 repeated local block occurrences. No shorter witness in those search scopes. Not a global minimum theorem, and repeated occurrences are not distinct geometric structures.
- Dependency LP optimizes explicit unweighted or calibration-weighted idle spans at fixed ASAP makespan; independent schedule dependency/time bounds, noiseless operation equality and ideal detector verification. Candidate 144's own idle 433,657→338,716 (X) /338,773 (Z) ns; same schedule policy baseline original 168 is lower at 332,537 ns. X candidate scheduling worsened measured noise; Z improved; reject broad promotion. Separate noisy model evidence retained.

## Actual geometry search
Replayed 72 unique archived R13 rotated-layout source candidates with actual R13 lower function extracted unchanged by Python AST to avoid unused optional LDPC import; exact companion tree block verifier maintained. Previous 144 result reproduced.
Three one-step neighborhoods, 144 distinct mutations each per center (136 logical swaps +8 adjacent physical replacements), local native exact 2q synthesis. These are 432 mutation evaluations, not 432 unique global maps (centers/overlaps can coincide). Static resource filters only, no heldout noise used to select. First neighborhood finds 135 ECR in both X/Z (same 18 physical sites) but worse latency/idle. Second finds 141 ECR in both, resource vector improved; third from 141 finds no further contender meeting both-basis resource bounds.

## Fresh direct comparison vs previous 144-ECR candidate
Holdout seed 10872713 plus basis/stress offsets, 65,536 per basis/model/circuit. Original R13 168, previous exact144, new135 tradeoff and new141 resource challenger. Exact native 2q and optional 3q cleanup independently verified. All final ideal detector/observable samples zero, full signed local Clifford tableau equality, physical target and measurement census. Same historical R9 symmetrized readout and reference decoder throughout; does not replay R13 full posterior 8-stratum experiment. Synthetic ZZ per native entangler is artificial, not measured crosstalk.

| Metric | original168 | prior144 | low-gate135 | resource141 |
|---|---:|---:|---:|---:|
| ECR X/Z |168|144|135|141|
| active qubits |18|18|18|18|
| ASAP duration µs |44.971|43.755|44.267|43.143|
| idle active wire ns X |430,293|433,657|447,068|398,080|
| idle active wire ns Z |430,350|433,657|447,182|398,194|
| nominal X failures |19,042|17,980|17,493|16,829|
| nominal Z failures |17,543|16,024|16,148|16,282|
| synthetic ZZ X failures |19,364|18,155|17,780|16,929|
| synthetic ZZ Z failures |17,939|16,588|16,526|16,590|

141 X nominal and ZZ separate Bonferroni one-sided intervals vs 144; Z nominal slightly worse and ZZ essentially equal. Thus common 141 architecture not strictly admitted. 135 ECR is 19.64% lower than original168 but latency/idle worse than144 and Z nominal regresses. 141 beats original168 errors and resources aside from possible detailed metrics such as model-only; does not universally beat prior144. No physical quantum advantage, universal fault tolerance, new DQI decoder score, or mathematical global optimality claimed. Retain all negative candidates.

## Reproduce
PYTHONPATH needs exact source checkout's r9, r10, r11, r12, r13 folders; pinned companion repositories SCIENTIA-X src, APEDP repo root, AXIOM-GTC src, MAG-GRAV omega (the imports reach generic existing helper modules); use same Qiskit/Aer/Stim/PyMatching and NumPy/SciPy versions as prior archive. For prior input, extract previous R13 exact challenger ZIP to folder including r13_exact_blocks.py, r13_exact_3q.py, rot-13-0-0-X/Z-exact3.qpy. In fresh writable OUTPUT run scripts in order:
- multiwire.py OUTPUT PRIOR
- quotient_synthesis.py OUTPUT PRIOR; quotient4.py OUTPUT PRIOR; quotient5.py OUTPUT PRIOR
- idle_schedule.py OUTPUT PRIOR
- remap_search.py OUTPUT PRIOR
- neighborhood_search.py OUTPUT PRIOR
- neighborhood2.py OUTPUT PRIOR
- remap_holdout.py OUTPUT PRIOR
- neighborhood3.py OUTPUT PRIOR
All test results and emitted binaries retained. Admissible patch adds scripts to opt-in research folder without incumbent changes. No user-side execution or live QPU required for these bounded tests.

# R1 CCX runtime transfer and OS capability ABI

## Results

The local signed-reversible dispatcher is an experimental **kernel admission boundary**, not an operating system, sandbox or firmware. It admits a replacement only under an explicit trusted-reference digest, matching wire ABI and signed unitary action, exact clean-scratch restoration, independent bounded replay and a strict Toffoli-like improvement. Default requires no total instruction increase. A caller can explicitly authorize a bounded instruction addition; the policy is included in the receipt. Unsupported gates (notably HMR, measurements, feed-forward, arbitrary unitaries) are refused. No arbitrary code, memory pointers or opaque preaccepted certificates are executed. The caller still needs an external trust policy, process isolation and a real OS if deployed.

Proof A computes exact Boolean ANF for each output wire and phase parity in the quotient x_i²=x_i. Proof B independently bounds the degree d by gate syntax and evaluates all assignments whose Hamming weight is ≤d. Möbius inversion on the Boolean cube determines every coefficient of degree ≤d from these evaluations, so this is a complete equivalence check for the admitted class, not random testing. A bound that exceeds the budget fails closed. All data wires are arbitrary dirty inputs; zero-initialized scratch is explicitly listed and verified restored. Signed basis equivalence implies equivalence on arbitrary coherent superpositions; no global phase quotient is used.

The source-pinned Langlands-CCX R1 `controls.py` provides six local positive controls. Five purely signed controls are re-admitted; one is strict default (cancel), four require an explicitly declared extra-instruction budget of at most 2 (merge, fanout, phase_merge, mixed). HMR sink is refused since its classical measurement/feedback is outside this ABI. Each admitted control has independently checked phase-tamper rejection and complete local signed replay on the original Kickmix simulator at two new seeds, 384 total native basis executions (both versions). These are actual R1 source controls, not newly discovered full-decoder matching windows.

The pinned GTC exact Clifford-frame and factored-frame simulator each replay all five admitted rewrites across 12 and 64 wires. Scattered wires, a spectator entangled to a local register, and all other spectator wires in |+> introduce coherent nontrivial contexts. Two preparations (Hadamard, and Hadamard with local T phases) are tested. The independent small dense oracle matches signed vectors and Pauli expectations. 40 matched cases, 3,432 exact Pauli comparisons and 140→92 non-Clifford simulator updates. This is a structural local workload reduction, not a simulator wall-time or general quantum advantage claim; no full protected 64-data-qubit QEC or physical-device performance inferred.

The actual frozen hybrid model uses a stochastic 6×8×8×8 float64 kernel. Its multiplication recoder is compiled from learned modulo-8 addition/subtraction, not GF(2^12). Even GF(8) has characteristic 2 rather than 8. The model's own exact operator control has 1+1=2 while any characteristic-2 field gives zero. Therefore neither GF4096 multiplication/inversion nor the R1 root-membership phase/feedback capability is a drop-in replacement. The model capability check refuses all unproved alternate kernels, including those with matching metadata but lacking an actual semantic proof. The actual R6 model inference is rerun against the incumbent after this refusal; no weight or route changes, no CCX or speed gain claimed. No retraining, physical quantum speedup or general language-model result.

## Reproduction

From this directory (Python 3.13 is required for the pinned Kickmix ELF extension):

```sh
python -m unittest -v
python3.13 transfer_study.py --loop ../loop --kickmix ../assets/contest/kickmix/kickmix.so --out results
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python virtual_transfer.py --loop ../loop --gtc gtc --out results
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python model_regression.py --loop ../loop --gtc gtc --out results
```

Source revision for the R1 controls and the actual GTC simulator is checked by git bytes. GTC historical checkpoint revision is `eed94a2069f0011530ac3030bf68c30ec777ab29`; the R4 loader verifies committed archive parts, source pins, and all model weight digests. The generated inputs and GTC checkout are not delivery artifacts. Results are small JSON files and source/test modules.

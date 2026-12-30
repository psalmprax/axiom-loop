# R11 quantum-native dynamic factorized observables
This standalone Node.js experiment executes exact Heisenberg observables of Clifford+T circuits with tensor-product factors of Pauli coefficient maps over Q(sqrt(2)). It is classical research software, not physical quantum acceleration.
Cross-factor gates merge temporarily; exact rank-one checks split factors by previous cut or individual wire. All coefficient products use rational integer-pair arithmetic and every admitted split is checked entry by entry. The 8192 limit applies to admitted total support and Cartesian precheck, not a byte memory cap; gate branching can transiently generate more terms before refusal.
Controls: merged global sparse Pauli propagation; terminal-Clifford pullback then static component sparse propagation; independent dense statevector at small n; analytic nonzero block-circuit observables. The strong controls share the exact gate kernel; dense simulator is independent.
Run: node dynamic-factor.mjs > replay.json
The primary panel includes structured nonzero connected circuits, hostile noncommuting circuits, and random circuits. No universal speedup, no novelty theorem, no external Qiskit/Aer comparison.


## Proof-certified selective cuts
One-qubit local invertible conjugation preserves operator Schmidt rank across every bipartition. A two-qubit unitary can only change the rank of cuts that separate its two participating wires; otherwise its conjugation is invertible on one side of the cut. Accordingly, the guarded engine skips all single-qubit split probes and tests only the touched singleton cuts plus the prior merged partition for two-qubit gates. After a successful split, it recursively checks existing singleton partitions. Every actual split still has an exact coefficient-by-coefficient certificate. This does not discover arbitrary higher-rank tensor decompositions, and general non-singleton cuts remain limited to the previous merge partition.
Run: node guarded-factor.mjs > guarded-replay.json

## Fixed-signature cross-factor shortcut
For a CZ crossing two factors, constant X mask bits on the two touched wires make the conjugation a product of local signed Z-mask shifts. For CX the sufficient constants are the control X and target Z bits; the target X and control Z mask shifts and Hermitian phase sign similarly separate. The implementation exhaustively checked all 16 two-wire Pauli labels for each gate before the panel. Every actual shortcut tests the needed constants across all terms. This avoids allocating a Cartesian product; nonconstant signatures fall back to the exact guarded merge/split engine. Eight additional Cartesian-pressure cases include independent dense validation of every admitted result and retain two 14-qubit refusals.
Run: node shortcut-factor.mjs > shortcut-replay.json

# Bounded amplitude bridge quantum transfer

This is additional evidence, not part of the 1,000 counted cases. For a finite
unitary circuit, every gate tensor has outgoing and incoming wire-index
axes. On contracting all internal indices, the resulting output amplitude
is the usual product of unitary matrices applied to the input basis vector;
the proof is precisely multilinearity of matrix multiplication. Every gate
uses independent variable axes before/after, with no free copying of quantum
states. Index permutations and tensor-axis reorderings are checked by the
bridge's exact chart pullback.

The reference uses independent exact SymPy symbolic state-vector bit-index
updates (not the factor engine or its table enumeration). The circuit family
includes X, Z, S, CX, CZ, SWAP, CCX, physical Hadamard pairs, and exact rational
unitary rotations [[3/5,-4/5],[4/5,3/5]] and (3I−4iX)/5. For even H gate count
h, represent each H by the integer matrix [[1,1],[1,-1]] and include a global
rational factor 2^(-h/2); this exactly restores full signed amplitudes (not just
probabilities). For odd h a general nonzero amplitude is outside Q(i). The
adapter refuses such circuits, rather than rounding a radical or hiding
normalization error. This deliberately conservative rule does not claim
universality or mixed-state/channel support.

52 complete basis-state cases across 11 circuit templates, 320 complex
amplitudes and 320 Born probabilities, exact norm 1, 52 arbitrary chart
relabelings, 22 sign-dropping controls distinguished. Results:
amplitude-receipt.json and runnable amplitude_replay.py.

## Actual unchanged decoder transfer boundary

Verified restored direct GEO-Swarm100 raw KMB SHA
b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09.
Original archived native simulator SHA c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e;
original official verifier SHA f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65.
The actual decoder has 900 qubits, 317207 static Toffoli-like gates,
161250044 instructions. Restored from authorized frozen Library artifacts.
native_smoke.py uses the original official sampler and exact original
matched-panel seed to generate 2048 draws, then takes a 64-lane prefix
for quick replay. On this unchanged binary, 64/64 lanes had correct
syndromes, clean ancillas, correct MBUC masks and correct signed phase.
This is native frozen-regression evidence, not a new bridge-generated decoder.

The general Q(i) factor engine contracts finite amplitudes; the actual
DQI algorithm uses GF(4096) arithmetic, physical bit-level reversible
synthesis, mutable classical mask registers, measurement-assisted uncomputation,
guard scopes and width/liveness constraints. Q(i) and GF(4096) have different
characteristics; ordinary amplitude contraction is not an algebra homomorphism
that can replace finite-field arithmetic or prove native coherent restoration.
Moreover the factor engine limits complete assignment spaces to 200000,
far below the full 900-qubit space. Exact local graph equalities provide
a useful admission checker, but transferring them into the decoder needs
literal native synthesis, phase-aware semantics, actual source ABI and
matched official/counterexample panels. No automatic compiler gain,
physical-noise gain, or new score is claimed in this work.

The archive and raw KMB are temporary restored inputs; retain only source,
proof, log and receipt files in a compact evidence package.

Follow-up full 4,096-shot matched official-core replay (two native 2,048-shot
batches) also had zero value, exclusive phase, mask, or ancilla errors.
Both batches exactly reproduced archival RNG and HMR seed, error counts
and active Toffoli-like counts (645,937,431 and 645,919,208). Mean active
T=315394.6872558594, unchanged archival score 762519716997.3185, no new
score computed. This is the official sampler/simulator callback path, not
a fresh competition CLI/reaction-depth validation.

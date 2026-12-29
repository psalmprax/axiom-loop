# R39+ native tensor screening: negative result

Frozen R39 raw SHA-256 `85580d99b0d71753e4a07f346e532c00eee9e886ff7943755fc2df0b12872af7` independently verified. 900 qubits, 317,271 static three-wire costed gates, 168,219,242 instructions. **No candidate is emitted or promoted by this track.** R46's rank-84 runtime projection belongs to a distinct arithmetic architecture; it cannot be subtracted from R39's count.

## Exact bounded screens

`axiom_r39plus_tensor_pairs.cpp` searches stable two-term CP contractions with two common wire factors and the same captured guard scope. It requires the earlier CCX target unobserved, controls unchanged, or all earlier CCZ inputs unchanged. It considers 317,271 native CCX/CCZ, finds zero admissible proposals. The synthetic signed-basis tests verify a positive common-factor reduction within classical guard and HMR boundaries, and a negative intervening-observation control.

`axiom_r39plus_affine_tensor.cpp` instead tracks the transported linear controls and final output directions across X/CX/SWAP/CCX groups. It splits at non-affine/phase/measurement/guard boundaries and cap; rejects >128 active wire coordinates, >512 nonlinear injections, or any nonlinear dependency in CCX controls. For an admitted block the resulting polynomial is a sum of products of two affine forms times an output vector; merge terms sharing two factors, inspect common-factor binary matrix dependency, and inspect fixed-output alternating polar rank (lower degree terms left unoptimized). It transports candidate controls into final affine coordinates and refuses controls affected by output injection. This is a screen; no general CP optimality or native lowering of arbitrary certificates is claimed. On the synthetic positive test, transported product polynomial exactly matches all 64 arbitrary basis inputs; a nonlinear-dependent control is refused.

| Block cap | Admitted CCX terms | Common-factor groups | Fixed-output groups | Reduction |
|--:|--:|--:|--:|--:|
|500|229,315|16|13|0|
|1500|153,836|1,437|204|0|
|5000|61,922|361|97|0|
|20000|51,869|343|97|0|

Rows overlap and must not be summed. The 500 cap admits 72.3% of all source costed gates, excluding CCZ from its affine intervals; remaining terms may be nonlinear-dependent, separated by barriers or in oversized blocks. This is a bounded obstruction to these local methods, not a proof of global optimality.

## Previously speculative product-reuse proposals

`axiom_r39plus_reuse_falsify.cpp` replays the entire source with bit-sliced basis trajectories and independently generates valid GF4096 syndromes from distinct nonzero evaluation points and nonzero error values (weights 1–35), with random registered classical mask bits and zero unregistered bits/wires. The primitive 2 and modulus 4179 are verified by enumerating the nonzero field cycle. Every HMR uses independent random outcomes. For each of 13 previously recorded fingerprint proposals, compare the actual source CCX product with the proposed XOR replacement when its guard is enabled. In 512 valid trajectories, all 13 fail, with 509–512 enabled lanes and 12–46 mismatches per proposal. These are local counterexamples, not an official decoder quality metric or a full phase simulation. The false proposals must not be promoted; because AND chains have rare outputs, accidental equalities in a 64-lane discovery screen are not proofs.

## Reproduction

Compile the three C++ sources under `scripts/native` with `g++ -std=c++17 -O3`. Given raw R39 file `$SRC`, run:

```
./pairs "$SRC" /tmp/pairs.tsv
for cap in 500 1500 5000 20000; do ./affine_tensor "$SRC" /tmp/affine.tsv "$cap"; done
./reuse_falsify "$SRC" runs/axiom_r45/reuse_proposals.tsv 8 valid
PYTHONPATH=tests python -B -m unittest test_axiom_r39plus_tensor -v
```

Four independent synthetic test functions passed. See `runs/axiom_r39plus_tensor/receipt.json` and `valid_syndrome_reuse_falsification.tsv` for the actual source scan. The result directs further work toward algorithmic arithmetic redesign or higher-order nonlinear/measurement-aware tensor factorization instead of repeating local pair merges or speculative product reuse.

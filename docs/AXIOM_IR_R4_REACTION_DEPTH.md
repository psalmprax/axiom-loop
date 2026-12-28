# R4 independent memory-bounded reaction-depth metric

The R3 official `Circuit.reaction_depth()` call failed with `std::bad_alloc` under an 8,200,000-KiB virtual-memory limit. The inspected pinned Kickmix binary expands the compact KMB columns into one 64-byte operation per instruction before invoking its max-plus depth kernel. The compact input alone does not require that expansion.

The independent native evaluator reads each KMB v2 column through a fixed 64-KiB buffer and keeps only X and Z dependency depths for each qubit, one dependency depth for each classical bit, and a bounded nested condition stack. It deliberately does not alter or execute the circuit. Its recurrence was reconstructed from the official binary's transition behavior and checked against independent official API calls. The binary SHA-256 is `c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e`.

## Complete decoder measurement

| Binary | Instructions | Width | Classical bits | Reaction depth (independent) | Wall seconds | Maximum child RSS, KiB (running max) |
|---|---:|---:|---:|---:|---:|---:|
| R11 input | 170,109,031 | 900 | 106,028 | 19,628 | 2.40 | 11,264 |
| R3 candidate | 170,108,587 | 900 | 106,028 | 19,628 | 2.44 | 11,008 |

Both are hash-bound to the [full receipt](evidence/axiom-ir-r4/reaction-depth.json). The prior failed official run reached 5,225,356 KiB peak RSS, so the achieved memory footprint is dramatically smaller; this is not a matched successful runtime or memory-speed comparison. The first implementation pass measured 8,064 KiB running-max child RSS and 1.97–2.47 seconds; the table uses the fresh recorded receipt. No new qubit reduction, Toffoli reduction, or reaction-depth improvement follows from the 444 deleted CXs.

## Why the recurrence works on the scoped language

For each qubit maintain two nonnegative integer values (X_q,Z_q); for each bit maintain (B_b). They are all initially zero. The guard stack is initialized with zero and a push of bit (b) stores the maximum of the parent guard and (B_b). An instruction's individual classical condition, when present, contributes another maximum to the effective guard (g).

- CX from (a) to (b) updates (X_b) to (max(X_b,X_a,g)), and (Z_a) to (max(Z_a,Z_b,g)). CZ updates each endpoint's Z dependency from its counterpart's X dependency and the guard.
- CCX uses (g+1), increments the other relevant X or Z dependencies by one, and propagates maxima to the target X and control Z dependencies. CCZ similarly propagates the two other X dependencies plus one to each Z dependency. CSWAP uses the corresponding pairwise maxima plus one.
- Unconditional reset clears both qubit histories. An unconditional HMR writes (B_b=Z_q+1) and resets both qubit histories. Conditional HMR instead retains the prior histories and combines them with the effective guard. Unconditional constant bit stores clear the stored bit history; conditional stores and inversion retain the applicable maximum.
- Unconditional SWAP exchanges histories. Conditional SWAP takes pairwise maxima including the guard. Non-half-turn Z_POW increments the relevant dependencies; exact half-turns do not.

The result is the **terminal** maximum over all three dependency arrays. It is not the maximum over the entire trace and is not ordinary gate depth. For example, HMR followed by an unconditional overwrite of its result can return zero. The terminal semantics are important for exact agreement.

The state is (O(Q+B+G)), where (G) is maximum nested guard depth, plus fixed input buffers. The implementation uses bounded reads, validates section extents/counts, validates operation operands and condition indices, checks balanced guards, rejects unsupported opcode families and nonempty annotation metadata, and checks every column is consumed exactly. The evaluator imposes finite dimension/guard caps, accepts regular KMB v2 files only, and is not a general replacement for official file validation. The official reader previously loaded both complete pinned files; input metadata should still be independently validated when using a new source.

## Independent official comparisons

- 1,210 official small circuits (10 directed, 1,200 seeded random), comprising 161,494 operations, 33 observed opcode codes and guard nesting up to eight: zero discrepancies.
- Five balanced slices of the actual R3 decoder, totaling 4,100,006 operations. The exact official and streaming depths agree at all slices, including real nonzero depths 62 and 193 and guard nesting 14. Slices begin with zero histories and are separate valid KMB files; they are not whole-source prefix histories.
- 13 corrupted file/operand/guard/control cases rejected without a numeric result.
- 6 self-contained native pytest regressions passed.

## Reproduction

From the repository root, with the original official Kickmix binary supplied separately:

```bash
g++ -std=c++17 -O3 -Wall -Wextra -Werror -Wno-misleading-indentation scripts/native/axiom_ir_r4_reaction_depth.cpp -o /tmp/axiom_ir_r4_depth
/tmp/axiom_ir_r4_depth source.kmb
/tmp/axiom_ir_r4_depth candidate.kmb
PYTHONPATH=/path/to/official/kickmix /usr/bin/python3.13 -B scripts/research/axiom_ir_r4_depth_differential.py /tmp/axiom_ir_r4_depth
python -B scripts/research/axiom_ir_r4_depth_actual_slices.py candidate.kmb /path/to/official/kickmix /tmp/axiom_ir_r4_depth
python -m pytest -q tests/test_axiom_ir_r4_reaction_depth.py
```

The slice harness also uses NumPy. Neither private circuit binary nor official executable is committed. The source evaluator uses only standard C++ and POSIX file reads. No full-size official API/CLI reaction-depth call succeeded, and no new official competition submission, end-to-end verifier result, or leaderboard advantage is claimed.

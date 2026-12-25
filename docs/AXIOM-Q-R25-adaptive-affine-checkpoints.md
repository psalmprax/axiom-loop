# AXIOM-Q / DQI R25 — certified dynamic affine quotient checkpoints
Date: 25 December 2026. **Research modules, not a Kaggle submission.**

## Result
R25 targets the actual pinned 900-qubit GF(4096) DQI decoder (SHA-256
`a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3`).
It compiles 91 static spectator windows and three dynamic quotient windows
(93 distinct windows, since 103 appears in both sets). All 94 compiled
variants were checked. 36 static variants add no Toffoli gates; the other 55
have 81,580 combined additional static Toffoli gates if all are used, so are
excluded from the zero-overhead plan. Three dynamic variants add zero Toffolis.

| Dynamic source group | Source interval | Width | Source ops | Compiled ops | Source/compiled CCX |
|---|---|---:|---:|---:|---:|
| 103 | [123081366, 123081597) | 884 | 231 | 237 | 10/10 |
| 104 | [123089773, 123098133) | 888 | 8,360 | 17,667 | 183/183 |
| 131 | [148760025, 148808147) | 876 | 48,122 | 48,320 | 729/729 |

The admitted **local-only** plan selects 39 nonoverlapping windows, minimum
width 875, and accounts for 744,393 of 3,703,882 previously grouped decoder
peak steps (20.0976%). The remaining 2,959,489 grouped peak steps are not
covered by this plan. The count excludes the central scan that was handled
in earlier research. This is coverage of original peak steps in selected
source intervals, not a global qubit-liveness result. 282 binary module parts
(94 variants: encoder, reduced window, decoder) are included. Encoders and
decoders use the original 900-coordinate interface; physical interface
integration between adjacent windows is still necessary.

Independent verification: 18,048 actual-syndrome window-shot instances and
6,016 synthetic legal-subspace window-shot instances. These are repeated
window tests, not unique full-decoder shots. For static modules, an independent
raw KMB column audit checked every opcode and operand across 713,091 source
operations. The dynamic proof replay checked 2,385 materialization and cleanup
certificates and each of the 56,713 original operations, guard and phase
preservation. Dynamic KMB text round trips are exact. 200 small exhaustive
common-pivot tests and 310 actual boundary pairs were checked. Deliberately
modified gate and unverified-candidate admission were rejected. HMR phase,
classical destinations, and restoration passed all local samples. Source
input constraints follow from sound affine-support abstraction of the source;
the dynamic independent certificate checker separately verifies the local
transformation starting from those supplied constraints.

## New compiler
Represent a zero affine equation as a bit row over GF(2), with one constant
column. Maintain the independent rowspace, not a fixed allocation of omitted
wires. An unguarded CNOT transports its target coefficient into the control
column. A potentially nonlinear target requires intersecting the rowspace with
the kernel of its coordinate column, preserving other constraints. Unconditional
HMR projects out the old target and adds the clean-zero equation. Unknown
guards are handled conservatively. At every original gate, materialize only
needed operands and any previously missing pivot that would become dependent,
execute the exact gate (including the original inline guard), then clear and
release newly dependent coordinates. All frame transitions are X/CX gates.
Proof replay independently checks each materialization and cleanup equation's
membership in the legal rowspace, slot cleanliness, exact original gate,
classical destination and conditional guard, output interface, and inverse
restoration. Nested guard blocks and arbitrary non-monomial gates are rejected
by the dynamic compiler. The static compiler preserves nested guards verbatim.

## Falsification and limits
- 420 late control directions of the inspected R20 nonlinear core admit an
  oblique representation, but including the early controls yields a deficiency
  of twelve. Early virtual expressions reach degree four. No safe direct
  elimination or simple term reordering was found. R20's selective recovery
  still needs 336 gates; no gain from that shortcut.
- No pure sink lifetime eligible under the tested static predicate in the
  full source stream. Two-sided independent affine common-pivot screening
  finds no new >=12-coordinate compression window beyond the conservative
  stable-boundary screen. The exact matroid search was verified by brute force.
- The forward abstraction finds 232 of 312 screened groups with a zero
  minimum tracked affine rank at some point. This is a limitation of the
  abstraction, **not** a proof that no mathematical compression exists.
- The 216k-gate terminal gauge scheduling probe found a best peak of 892
  in its restricted rank model; no complete replacement was compiled.
- The full circuit still has maximum declared width 900. No new complete
  895/888Q candidate, no new official multi-salt full-DQI result, and no new
  combined Kaggle score. Retain the incumbent submission. These binary parts
  are not standalone competition submissions. No GPU or quantum hardware
  claim. Local tests use classical bit-sliced monomial/phase simulation.

## Reproduction
Unpack at the `quantum-lower-qubit` level and place the pinned source circuit
at `r2/dqi-optimized.kmb` (not redistributed). The pinned official Kickmix
and verifiers from earlier research are required for binary rendering and
regeneration of legal source inputs. The archive includes generated source
input samples and recorded checkpoints; no official verifier package or
benchmark data archive is redistributed. Repository module copies are under
`repo_modules/`; place them in the matching sibling stage snapshots
(`../gtc`, `../science`, `../nnps`, `../loop`), or use the verified stage
commits. Python assertions must be enabled.

```bash
g++ -O3 -std=c++17 r18/backwards2.cpp -o r18/backwards2
g++ -O3 -std=c++17 r25/affine_stream.cpp -o r25/affine_stream
g++ -O3 -std=c++17 r25/checkpoint_snapshot.cpp -o r25/checkpoint_snapshot
python r25/compile_checkpoints.py
r25/affine_stream r2/dqi-optimized.kmb r19/groups.tsv r25/affine-stream.tsv
# Source samples included; regenerate actual snapshots if desired:
mkdir -p r25/snapshots
for seed in 4813 91241 145721; do
  r25/checkpoint_snapshot r2/dqi-optimized.kmb r19/sample-$seed.bin r25/snapshots/$seed r25/cuts-preview.txt $seed
  r25/checkpoint_snapshot r2/dqi-optimized.kmb r19/sample-$seed.bin r25/snapshots/$seed r25/dynamic-cuts.txt $seed
done
python r25/verify_checkpoints.py
python r25/dynamic_affine.py
python r25/verify_dynamic.py
python r25/boundary_screen.py
python r25/repository_verify.py
# Set PYTHONPATH to pinned Kickmix; use compatible Python interpreter.
python3.13 r25/render_modules.py
python r25/audit_binary_slices.py
python3.13 r25/render_dynamic.py
python r25/admission.py
```

Remaining priorities: nonlinear invariant transportation at zero-affine-rank
cuts; whole-program physical scheduling including conditional phase and
measurement, with exact resource accounting; official full-size multi-salt
verification and incumbent score gate. No forced promotion.

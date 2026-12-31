# NEXUS R2 quantum: joint 887Q terminal query (private artifacts)

The new native component composes the prior projected history guard, dirty P32-borrowed 32-head endpoint query, zero-safe normalization, terminal coefficient map, exact leading D35 recurrence, and coherent endpoint-unit guard, then reads a selected diagnostic parity and reverses the complete schedule. It does **not** substitute the full old key reconstruction/closing/gauge/scan path. It is not a complete 887Q decoder and does not qualify as a benchmark submission.

## Results

| component | width | forward T-like | roundtrip T-like | roundtrip instructions |
|---|---:|---:|---:|---:|
| projected history + endpoint units + terminal coefficient query | 887 | 7,194 | 14,412 | 509,170 |
| plus exact leading D35 test | 887 | 9,924 | 19,872 | 678,012 |

Each component ran on 54 captured actual F1+52 original-prefix states (48 strict traps, 6 regular controls) and 1,024 seeded synthetic dirty seam states, two independent simulator seeds. All 2,156 signed lanes restored every physical input and every scratch bit with exact selected diagnostic phase. Every one of the 96 trap/seed instances matched all four independently archived terminal denominator coefficients. The stricter form checked numerical D35 against every admitted actual fixture and its zero/nonzero against the independent host recurrence on all 2,156 lanes. Omitting the selected phase probe yielded 324 detected discrepancies. Tests compare fresh executions of these frozen cases, not unique unseen trap inputs.

The projected history guard remains sufficient, potentially refusing valid candidates. Actual selection now also checks both endpoint units and D35. The recurrence `(n,d) -> (d,n+P_i1*d)` starts `(1,v0)` and uses one 12-bit clean word plus the retained v0 physical word. Thirty-two steps are undone after a dirty-carry zero test. A 42-term bilinear GF(4096) tensor is verified over all 144 polynomial-basis input pairs, then emitted with reversible input/output parity frames and no additional multiplication workspace. Terminal coefficients use `d0=c*u0`, `d1=u0+c*u1`, `d2=v0+v1`, `d3=v0`, with c=3104. The recurrence and coefficient map are actual native instructions, not just resource estimates.

The native roundtrip cost is an **added component** cost, not a measured decoder speed/score improvement. The actual LOOP full-official gate refuses it. No universal superiority claim. No repository modifications by this track.

## Reproduction

`quantum_upgrade.run_study(repos)` takes a path mapping for pinned source repositories and `quantum_artifacts` for the private artifact directory. It regenerates and executes the strict component in a temporary directory, verifies exact binary SHA256s, and requires the actual official promotion gate to refuse the component. Required paths are listed in `quantum_upgrade.REQUIRED`. Missing private assets produce explicit `excluded=True, passed=False`; public CI must exclude rather than pretend to execute them. The simulator extension requires Python 3.13 and NumPy.

Original assets from Library (`AXIOM-889Q-887Q-Trillion2-Campaign-20261231.zip`, `AXIOM-VQCC-Pinned-Official-Verifier-Kit.zip`, `AXIOM-Narrow-Decoder-889Q-Multirow-885Q-Research.zip`, `AXIOM-R13-Multirow-Cost52-F1-889Q.kmb.gz`) are restored to `assets/components`, `assets/contest`, `assets/narrow`, and `assets/f1cost52.kmb` respectively. Extract `strict-native-fixture-receipt.json` from `assets/components/AXIOM-Trillion2-Terminal-Selector-Squarefree-ABI.zip` and place in assets root. Do not copy private binaries into GitHub.

`joint_seam.py` is the native driver; `quantum_upgrade.py` is the NEXUS integration adapter; `nexus-r2-quantum-receipt.json` is the successful adapter result. The exact emitted component KMBs are private evidence. The driver validates original simulator and verifier binaries and original F1+52/frozen fixture hashes; it slices the native prefix at the existing balanced 15,220,793-instruction cut and reads the actual 864 live quantum state before evaluating the composed component with private classical scratch.

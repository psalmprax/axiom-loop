# External constructive proof baseline: Mathlib itauto (calibration only)

26 December 2026. **No production selection, checkpoint modification, stage merge, or general theorem-proving/quantum advantage claim.** The previous independently confirmed classical fallback is unchanged. The existing six constructive formula families were already disclosed, and all prior panels sampled those same six skeletons. This is a stronger external *calibration* comparison, not a held-out family evaluation.

## Fixed sources and environment

- AXIOM-GTC `8002303893c8d3fafc5f124a7fcdad2ff363562a`, exact archive tree `cc933680eba50aeaac7442b2bf660c70231ec81e`; fixed `forward_then_classical`, node cap 128, seed 261264, frozen memory and native binary verified by the engine.
- AXIOM-LOOP `97cd0f5e1115234249ffc6ae6e17afd9785a0a06`, exact tree `188c6ecf45cdbb85e08f93fbc38e9da06327e29f`, `runs/cross-verified-pilot/confirmation-panel.json.gz`, compressed SHA256 `55892ac670243f26ac8c3c5ae3d72670701253cea2ab4474a386021bedd653ca`, raw SHA256 `e31a1fdc64fa082c3bd538adb369d43a68743043970e0b072cf10e24c5bb2759`.
- Mathlib v4.19.0 `c44e0c8ee63ca166450922a373c7409c5d26b00b`, original `Mathlib.Tactic.ITauto` built from source with the eight exact revisions from its original lake manifest (SHA256 `5c6421b650bc87a2427a892a39e5522dc44543ca4ac1bd6e9f08d536c044a752`). No changes to the external tactic. Plain `itauto` (not `itauto!` or `classical`), 200000 heartbeats. Lean 4.19.0 official release SHA256 `6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe`.
- One AMD EPYC 7763 shared CPU host, Python 3.12.16 / Torch 2.10.0+cpu, single-thread math environment, Lean `--threads=1`. Five interleaved repetitions after warmup. No energy/RSS measurements. Wall clock variability reflects shared-host scheduling; no equal hardware-time tiers or statistically certified speed ratios.

## Results

| Scope | AXIOM classical fallback | Mathlib itauto |
|---|---:|---:|
| Positives (24 per family, 6 families) | 144/144 | 144/144 |
| Negative controls with independent Kripke witnesses | 36/36 not proved | 36/36 tactic failures |
| Axiom-free accepted proof declarations (positive-only audit) | 144/144 | 144/144 |
| Full 180-case batch median | 0.1415 s (warm typed checker only) | 9.1007 s (Lean process, elaboration and kernel) |
| Positive 144-case batch median | 4.0921 s (warm search, explicit proof export, Lean process/kernel) | 8.2652 s (Lean process, proof search and kernel) |
| Lean import-only median (positive run) | not needed for explicit core proof terms | 0.8795 s |

Positive-only AXIOM pipeline was **2.02x faster** in this particular batch workload; its warm search/typed-check median was 0.0476 s and its core proof kernel subprocess median 4.0420 s. The external tactic proved every theorem without supplied certificates; the AXIOM engine also searched each formula rather than reading supplied proofs. Negative rejection is checked independently by witness, not inferred from timeout. Full 180-case timing columns have different verification scope and must not be used to claim a fair speed ratio. Positive-only runs both include kernel verification, but AXIOM's already-loaded model/index excludes initialization, and Lean includes importing Mathlib while the explicit terms require only Lean core. This is not a cold-start comparison or a comparison to optimized persistent Mathlib services.

## Reproduction

The exact executed scripts and compressed timing receipts are in [`runs/itauto-calibration`](../runs/itauto-calibration). In a temporary scratch root, unpack the pinned AXIOM source archives as `gtc/` and `loop/`, the Lean release as `lean/`, and Mathlib v4.19.0 as `mathlib/`. Populate `mathlib/.lake/packages` by fetching each exact manifest Git revision, prepend `lean/bin` to PATH, then run `lake build Mathlib.Tactic.ITauto` from Mathlib. Install CPU torch into `deps/` and copy both scripts to the scratch root. Run each with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=$PWD/deps:$PWD/gtc/src python run_compare.py` and replace the filename with `run_positive.py` for the kernel-inclusive positive comparison. The first script checks all 36 stored invalid witnesses and all 144 Mathlib axiom declarations. The second additionally generates all 144 AXIOM proof terms and checks their axioms with the pinned kernel. Both use the same fixed published formulas; actual raw repetitions and audit logs are retained.

Next gate: freeze both search policies and compare on entire previously unseen proof skeletons, hard positives and invalid controls, matched time caps, including startup/import and persistent-engine controls. Do not select or tune on the final panel. No hybrid advantage is inferred; the retained classical fallback produced these results.

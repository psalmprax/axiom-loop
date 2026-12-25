# ArtCog-inspired cross-repository research: verified status

25 December 2026. All changes are isolated, research-only feature branches and draft PRs targeting stage. No stage or master merges, deployments, frozen benchmark edits, or new production defaults.

## Published changes and local regression evidence

| Repository / PR | Verified code head | Local relevant tests | Research result |
|---|---|---:|---|
| [AXIOM-GTC #4](https://github.com/psalmprax/axiom-gtc/pull/4) | 3c6e9125f661b0e44ec976157c6e68cad0dd1409 | 27 Python + 2 C++ | 65,536 BF16 words round-trip; synthetic weight storage −24.72%; exact bounded incidence and streamed BF16 studies below |
| [AXIOM-LOOP #4](https://github.com/psalmprax/axiom-loop/pull/4) | e531be2c7bb5d7c9d5155aefe2b85b945f9fc73f | 27 Python | Exact trace accounting and persistent evidence; online ridge readout compared against matched full refits |
| [APEDP #97](https://github.com/psalmprax/science/pull/97) | 68984364024aff3a410ce5256dd57a697583780f | 24 Python | Claim comparison catches changed assumptions; no proof verdict change; actual trusted Lean export still required |
| [SCIENTIA-X #52](https://github.com/psalmprax/non-neural-program-search/pull/52) | 99917e2cdcf3cc27d66422b6b3c578be15765e98 | 9 Python | Exact output and ranking preserved across eight synthetic panels; promotion gate failed |
| [MAG-GRAV #2](https://github.com/psalmprax/mag-grav/pull/2) | acdede8e8f1456d710255e075146c7e8b34662eb | 12 Python | Generic normalized shared-gain uncertainty controls; not physical validation |
| [AXIOM-Q / AXIOM-LOOP #3](https://github.com/psalmprax/axiom-loop/pull/3) | c0793ade4626eb36d6485dedee52a585f5d02a15 | 6 Python | Verified local resource portfolio, 600 synthetic circuit windows |

**Independent second-pass verification on six actual shallow checkouts: 105 Python tests and two native C++ contracts passed, zero failed, zero skipped in the final relevant-test tally.** Initially 14 NativeNeoX tests skipped. Isolated CPU torch and Transformers install, native library build and then matched-thread OpenBLAS build resolved those skips. The OpenBLAS package uses prefixed symbols; local build mapped the two called symbol names through CMake flags without changing source. This is a local compatible BLAS configuration, not the hosted CI image. No model weights downloaded; native NeoX tests create small synthetic model configurations. APEDP tests report existing trustee-signature mismatch warning; no override. Full repository suites and hosted CI not certified.

## Key experiments

- **GTC**: independent synthetic dictionary codec reduces BF16-like encoded weight bytes 24.72%. Repeated data 40.48%; uniform expands 0.117%; zlib stronger for some inputs. Exact structured F5 zero-dot incidence matvec at 15,625 coordinates is 111.55× / 65.32× faster for two bounded integer magnitudes versus projective grouped direct NumPy integer reference. Small cases lose. Exact equality checked; not general matrix multiplication or a GPU comparison. Streamed exact BF16 256×512 dot: 24.73% storage reduction, 91.1% lower incremental traced peak allocation versus full decode, 3.6% slower median; not process RSS or full model. Exact batch-order invariance and one-time binary64 rounding checked.
- **LOOP**: trace repricing and persistent versioned evidence. Real equal-time guidance crossover blocked pending matched measured scorer timings. AC06 fixed-random-feature cumulative ridge on built-in sklearn digits: 58,050/58,050 test predictions match batch ridge refits, max logit error 4.30e-13; ~22.45× fewer training-row traversals; ~89.8% smaller persistent statistics versus retained feature+label history at final sample count. Preliminary 2.86–2.97× update+solve time, not end-to-end LLM or backprop training result. Ordinary ridge, not replication of ArtCog's unreleased architecture.
- **SCIENTIA-X**: exact shared expression evaluator confirmation slowdowns at 0/25/50% intended sharing: 0.467×/0.560×/0.722× speed ratios vs plain tree, 90% sharing 1.270×. Traced memory rises at all levels. No default integration. Keep negative result for future routing decisions.
- **APEDP**: independent typed claim structure fixtures test quantifiers, premises, implication, domain, inequalities, constants and missing provenance. This catches changed statements but cannot confer theorem validity. Live result blocked without independently reviewed reference and authenticated elaborated Lean export.
- **MAG-GRAV**: generic dimensionless fixture only. At 10% shared gain uncertainty, 96/96 uniquely classified vs 40/96 raw pairs; independent resets invalidate cancellation. No equal-cost advantage at ≤5%. No hardware, field effect, force or levitation claim.
- **AXIOM-Q**: actual pinned compilers/referees evaluated on 600 synthetic 2–7-coordinate windows. 20,136 direct basis/phase checks. Portfolio including source fallback reduces static instructions 6,880→6,581 (−4.35%) and Toffoli-like instructions 1,467→1,452 (−1.02%), 58 selected local width reductions. Costs include encode/core/decode, but original external interface width retained. No full decoder or official competition record; current full decoder target remains unmet.

## Open research gates

| Track | Remaining requirement |
|---|---|
| AC01 storage | Reproduce on approved original model weights; compare strong codecs including metadata and true RSS/VRAM |
| AC02 runtime | Native fused tile decode/accumulate integrated with supported runtime; CPU synthetic stream pilot slower |
| AC03 structure | Test on real structured workloads and competitive specialized baselines; no universal speed claim |
| AC04 accuracy | Full model logit/quality/batch-invariance and throughput evidence versus identical reference |
| AC05 search reuse | Fresh held-out guidance crossover at real matched scorer price; no extrapolated solves |
| AC06 online learning | Drift, forgetting, comparative learned features and broader tasks; private ArtCog demo unavailable |
| AC07 quantum | Complete DQI decoder including all peak workspace and terminal arithmetic, ≤889 qubits goal; official multi-salt verification |
| AC08 cost | Same-host CPU/GPU figures, end-to-end RSS/VRAM and energy measurement, full CI and independent release review |

## Reproduction: exact branch checkouts

- GTC: `python -m pytest -q tests/test_artcog_lossless.py tests/test_artcog_incidence.py tests/test_artcog_streamed_dot.py tests/test_hybrid_native_neox.py` with native library and CPU Torch 2.10.0, Transformers 4.57.1, safetensors 0.6.2, accelerate 1.10.1. Native CTest passes both contracts. Matched-thread OpenBLAS via local scipy-openblas32 0.3.34.481.8 and symbol-prefix mappings; OPENBLAS_NUM_THREADS=2.
- LOOP: `python -m pytest -q tests/test_artcog_crossover.py tests/test_artcog_online_readout.py tests/test_budget.py`
- APEDP: `python -m pytest -q tests/test_artcog_semantic.py tests/test_lean_model_conformance.py tests/test_formal_and_applied_audits.py`
- SCIENTIA-X: `PYTHONPATH=src python -m pytest -q src/test_artcog_structure.py src/test_scientia_x_real_allocation.py`
- MAG-GRAV: `python -m pytest -q omega/test_artcog_physics.py omega/test_phase_robustness.py` using sibling GTC src.
- AXIOM-Q: `python -m pytest -q tests/test_artcog_ac07_portfolio.py`

GitHub Actions refused to start jobs for each of the five repositories due to the account billing lock (verified exact-head job annotations). No claim that hosted CI passed. User can resolve billing at https://github.com/settings/billing before rerunning CI.

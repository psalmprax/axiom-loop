# AXIOM-OMEGA R1 — bounded collective research orchestration

25 December 2026. **Experimental, opt-in and not an official submission.**
Five real repositories integrate through typed mathematical contracts:
SCIENTIA-X conjecture/path search; AXIOM-GTC lowering/Gaussian baseline;
APEDP independent graph proof and hypothesis falsification; MAG-GRAV finite
minimax probe design; AXIOM-LOOP complete bounded campaign, scalar circuit
verification, strict resource selection and replayed persistent memory.

## Workstreams and exact scope

| ID | Delivered R1 | Remaining boundary |
|---|---|---|
| O01 | infer affine output and phase from n+1 observations | nonlinear hypotheses need wider discovery |
| O02 | exact finite Cayley graph proof, exhaustive affine model check | independent Lean formalization absent |
| O03 | synthesize shortest CNOT paths in known gate alphabet | not a novel universal algorithm |
| O04 | verify complete n<=4 logical-wire circuit, optional clean ancillas; screen larger real modules by windows | no whole large decoder allocation |
| O05 | atomic single-writer journal, hash chain, semantic replay and reuse | no concurrent/distributed journal or trusted authentication |
| O06 | independently reject nonaffine phases, dirty scratch and forged replay | broader nonmonomial/measurement proof open |
| O07 | charged graph enumeration+proof edge budget, cache, lower-bound pruning, source fallback | no matched wall-clock superiority claim |
| O08 | mathematical interfaces across all five repos, exact map reuse, wire renaming | no demonstrated broad cross-domain discovery |
| O09 | transfer previously verified paths into later tasks, reverify on replay, no self-modifying code | no recursive general compiler improvement |
| O10 | Gaussian baseline, 192 seeded circuits, competition-derived actual module windows, sampled official-reference simulation | official full verification and leaderboard win absent |
| O11 | exact bounded minimax experiment design for phase-defect hypothesis bank | finite deterministic models only |
| O12 | executable five-repo campaign and experiment runner | general autonomous research not demonstrated |

## Measurements

Complete linear graph: 20,335 states (1+6+168+20160); 242,940 independent
edge checks (0+12+1008+241920); diameter 9 for 4 wires. Graph proof establishes
optimal CNOT-path length for each invertible linear matrix, not total quantum
cost with phases/translations, or unrestricted gates.

Two 96-case panels, original CNOT-equivalent counts 1114/1104; Gaussian
selected 534/564; adaptive selected 392/393 (26.59%/30.32% below Gaussian).
Adaptive full gates 469/474 vs Gaussian 610/642. All 192 selected circuits
passed exhaustive independent scalar replay (2304 legal assignments per arm).
Construction+proof graph work 485856 edges per adaptive panel, versus zero for
Gaussian; local timings are not matched-compute performance, caches may warm.
Synthetic source has intentional redundant CCX pairs; no inference of general
Toffoli optimization. Two nonlinear phase controls falsified on first
minimax-selected probe, even though sparse affine probes agreed. Journal reload
replayed two events; second source with same matrix/different translation used
memory, four CNOTs instead of six, no graph work budget. Journal both rejects
hash corruption and rehashed false accepted output.

Real 36Q public inverse-sqrt baseline (source provenance in previous public
manifest; source artifact not redistributed): 33,470 lines; 8,186 affine windows;
907 distinct normalized source windows, 12,860 exhaustive basis checks;
1,528 changed windows. 18,646→16,463 CNOT-equivalent (Gaussian 16,916).
2,585 fewer source lines (7.72%); 36 qubits, zero Toffoli-like reduction.
The materialized local candidate hash was d2578f707629b8e145bb7cac85ed7d4c86129871335a6bedfc0ad27dbd00d26a.
Actual Kickmix simulation with official inverse-sqrt reference math, two seeds
23019 and 901781, 1024 shots each, zero mismatch in phase, restored input,
clean scratch and same Toffoli-like, T-like and rotations. Official all-input,
all-shot verification not run; no score improvement or new submission.

Real R27 DQI 892Q terminal module: 682,591 lines, 229,736 affine windows,
205 distinct normalized windows, 3022 independent basis checks. 89 changed
windows, 68 fewer lines; CNOT-equivalent 864493→864337 vs Gaussian 864406.
No Toffoli-like or width savings; no whole decoder verification. Exact
wire-renaming reuse explains distinct vs total window counts. Measurement and
conditional control lines retained byte-for-byte, as are unsupported gates.

Local verification: 20 new focused unittest methods across 5 repositories and
15 preexisting regression tests (12 AXIOM-Q + 3 GTC GF2), all passed. Existing
AXIOM-Q model and verifier modules byte-matched stage Git blobs. Hosted CI and
full repository suite not certified. Research-only branches, no stage defaults
or original submission modified.

## Reproduction

All five repos: branch `research/axiom-omega-r1-20261225`. From axiom-loop,
with companion repos as siblings:
```
export PYTHONPATH=.:../axiom-gtc/src:../non-neural-program-search/src:../science:../mag-grav
python -m unittest discover -s tests -p test_omega_campaign.py
python -m unittest discover -s tests -p test_axiom_q.py
python -m scripts.omega_campaign_study
python -m scripts.omega_real_affine_study /path/to/public36.kmx --width 36 --output /new/path/candidate.kmx
python -m scripts.omega_real_affine_study /path/to/A-measured.kmx --width 892
```
For paired actual pilot use Python 3.13 and the authorized local competition
verifier and Kickmix package on PYTHONPATH:
`python scripts/omega_invsqrt_paired_pilot.py /path/to/public36.kmx /path/to/candidate.kmx`.
JSON receipts accompany this report. Further work must focus on nonlinear
arithmetic, genuine larger-width optimization, measurement semantics, formal
proofs and official matched external benchmark scores, rather than relabeling
these bounded achievements as general autonomy.

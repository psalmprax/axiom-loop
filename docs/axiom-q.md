# AXIOM-Q research integration — Q01–Q12 (2026-12-25)

Research code, not a Kaggle submission. Four repositories participate explicitly:
APEDP (`apedp_dyn.quantum_invariants`), SCIENTIA-X (`scientia_x.quantum_basis`),
AXIOM-GTC (`axiom_gtc.gf2_quadratic`, `gf2_schedule`), AXIOM-LOOP
(`axiom_loop.quantum`). MAG-GRAV is not needed for this abstract circuit domain.
No claim of autonomous LLM training acceleration or new mathematical theorem.

| ID | Implemented / evidence | Boundary |
|---|---|---|
| Q01 | Immutable typed circuit contract; four actual module imports | Local cross-repository execution, no distributed orchestration |
| Q02 | Whole bounded circuit width, Toffoli count, depth, cost; strict two-salt promotion gate | Official metrics only for complete official receipts |
| Q03 | Exact GF(2) quadratic rank and joint tensor factoring; moving parity frame | Real GF(4096) 42 Toffolis unchanged; 1262→483 gates and depth 481→181 |
| Q04 | Clean ancilla elimination; global bounded update synthesis; tested existing R20 cores | Full DQI still 900q; local 888q cores do not establish lower whole width |
| Q05 | Checkpoint identity, atomic write, event hash chain, deterministic resume, explicit counterexamples | No distributed or authenticated ledger |
| Q06 | Smoothed answer, improvement and continuation estimates; held-out reliability/Brier | Calibration small, answer correctness mostly constant, no broad generalization |
| Q07 | Actual online outcome updates and incumbent-conditioned expected gain | Fixed heuristic still outperforms EGD on both pilots |
| Q08 | Independent scalar exhaustive checks; typed degree-2 proof; compiled binary paired simulations | Only supported gate domains; wider general HMR/rotations require separate verifier |
| Q09 | Actual DQI cores, invsqrt and 15 chemistry loaders tested with shared transformation | Invsqrt -126 gates, no Toffoli/depth/width improvement; others no savings |
| Q10 | Ten policy/repository-prefix arms on two 12-circuit held-out seed groups | Matched attempt caps, not matched wall/CPU time; family split not independent of exploratory tuning on first group |
| Q11 | Official prior invsqrt/chemistry 2 salts; DQI both 102400-shot checkpoints validated and scores reconstructed | Final DQI official receipt generation killed; no promotion |
| Q12 | Autonomous exact synthetic circuit synthesis; real DQI arithmetic primitive and inverse candidate compiled+tested | No superior complete competition circuit demonstrated |

## Reproduce

From parent directory containing the four checkouts (`science`, `nnps`,
`gtc`, `loop`), with Python 3.12+:

    export PYTHONPATH=gtc/src:nnps/src:science:loop
    python -m unittest discover -s science/tests -p test_quantum_invariants.py
    python -m unittest discover -s nnps/src -p test_quantum_basis.py
    python -m unittest discover -s gtc/tests -p test_gf2_quantum.py
    python -m unittest discover -s loop/tests -p test_axiom_q.py
    python -m axiom_loop.quantum.benchmark --output adaptive.json --seeds 3 --budget 8 --test-seed 9200

The real-tensor experiment requires R20 A-field.json / A-pure.json.
The full official audit requires authorized original competition artifacts,
the R4 candidate and official software, prior records and the full DQI
checkpoint. Use Python 3.13 for the official Kickmix wheel. Commands and
hash-pinned evidence are in the separate AXIOM-Q research archive.
No competition candidate is promoted.

## Scientific acceptance

Use the full competition cost, not gate count alone. Assume no candidate
advantage on ambiguity or partial evidence. The 900q DQI baseline has
one value error and no phase errors in each 102400-shot salt; reconstructed
scores approximately 305.7323B and 305.7303B. The 888q R20 staged candidate
remains 900q globally, so reject promotion. A fixed heuristic, not the
online probability scheduler, remains the best initial control policy.

Companion stage commits for this historical checkpoint (the separately observed
[stage snapshot](STAGE_REPOSITORY_SNAPSHOT.md) is not a replay pin):

- science: c3dea41a183697a0a457cd484e8852f22c6699fc
- non-neural-program-search: a8c30cb327f1615443b6598fb7c7b5322dc6b2cd
- axiom-gtc: 0b28d24ba3d9bbef1157128299b402754a01c03a

The fixed heuristic is the default; EGD and transfer remain opt-in research
policies. On fresh seed group 9200, mean bounded objective reduction:
conventional 0.00%, APEDP 8.12%, APEDP+GTC 44.01%, APEDP+SCIENTIA 19.74%,
full uniform 45.83%, full heuristic 46.52%, adaptive EGD 45.83%, adaptive
EGD+transfer 45.13%. These are toy circuit results, not competition scores.

Independent peak screen: both R20 cores have control+survivor rank 900,
including the late-control+survivor span. This rejects static linear
coordinate quotient for these original control forms. It is not a
general lower bound on nonlinear reversible circuits. The exact
dynamic 888q replacement remains useful, but the complete decoder
requires new nonlinear factorization and global workspace scheduling.

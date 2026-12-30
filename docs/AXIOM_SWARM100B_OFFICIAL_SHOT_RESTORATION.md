# Official-core shot verification restored

The 100B report's incomplete official shot regeneration is resolved. The original workspace had been reset and the competition simulator/verifier were not included in retained research packages. Raw frozen decoder binary identity and local ANF replay had passed; this was missing test infrastructure, not a decoder failure. Kaggle API downloads required account authentication. After authorized Kaggle sign-in, the official Data page's Download All → Download as zip function returned the original archive. Its SHA256 is 908ed2e587ca4ed500ddac7b6da4b473af3c8779c983d5022de620b357791a30. The original simulator and DQI verifier match the previous pinned hashes exactly:
- Kickmix: c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e
- DQI verifier: f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65

Both immutable 900-qubit Swarm100 binaries were verified against original raw SHA256. Linux x86_64 CPython3.13 (NumPy2.2.4/SciPy1.15.3). Independent actual native execution reran the original 4096-shot matched panel per decoder. Both produced zero value, raw phase, mask, and ancilla errors, exactly reproducing the previously measured activity counters. A new preselected seed 301230112743 then produced another matched 4096 official-sampler shots per decoder, also with zero errors. In total 16,384 actual shots in this restoration.

| Decoder | Original matched 4096 | Fresh matched 4096 | Fresh partial-core score (lower better) |
|---|---:|---:|---:|
| GEO Swarm100 | 0 errors | 0 errors | 762512123417.7656 |
| Bridge Swarm100 | 0 errors | 0 errors | 762512214316.4248 |

Both preserve 900 qubits and 317,207 static Toffoli-like gates. Scores are partial official-core estimates using the official sampling, native simulator, confidence bound and repetition formula. This is not the complete 102,400-shot official CLI run, reaction depth reporting, or a Kaggle-hosted leaderboard submission. No new decoder candidate or stage/competition change.

For subsequent environment resets, retain the authorized private official verifier/simulator kit (with original Apache-2.0 notices) and the two frozen compressed circuit artifacts. The kit ZIP is hashed 40c229d252813a22e9b7bc73294ba482c1c693e4925ffed664f2b50467cb6538; the restore script checks that archive, its individual members and both frozen hashes before rehydrating a local environment. Kit and raw binaries remain separate private artifacts; no credentials or official competition data are published here.

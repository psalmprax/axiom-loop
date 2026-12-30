# Specific official weight-29 counterexample: chart-rescue follow-up

Input is exactly the source batch34/lane392 of the prior fresh 102,400-shot core panel, weight29. Reconstructed the unchanged official RNG stream, the original support/value sequence, syndrome vector and original mask SHA256 9082023a70c248a20c26859d1217e503ec38f6cc60482340287768581ba11ba9. Reconstructed expected phase is true. Exact source and runtime hashes pinned in failed_chart.py.

All12 chart transforms were independently reconstructed using literal GF4096 multiplication and the correct dual mask; required phase was unchanged. For each of three simulator seeds (original official seed and two independent seeds), ran 2048 lanes on the actual frozen 889Q decoder: interleaved copies of each of the 12 chart inputs, with original lane392 preserved as k0. This gives **6,144 actual native lane replays of 12 distinct semantic chart inputs**, not 6,144 distinct errors. Original seed/lane exactly matched captured syndrome-bit error list and raw phase outcome.

| Chart | HMR lane replays | Any syndrome/ancilla/mask/phase failures |
|---|---:|---:|
| k0 | 516 | 516 |
| k1..11 combined | 5,628 | 0 |

All516 original-chart lanes have exactly 412 wrong syndrome bits, with the **same bit-pattern hash** across every lane and all three seeds (d5b517478c5ffd61a322fbce53f463c231e3f70e5841d6433bd386c141afaaab). Thus the value-restoration failure is reproducibly deterministic in this experiment, while the phase error is HMR-seed/lane sensitive: 83,94,86 errors per 172 copies, respectively. Original lane392's phase error was false, true, false across the seeds. No mask or ancilla restoration errors for any chart.

Each nonidentity chart restored exact syndrome and expected phase for every repeated lane and seed tested. This is strong evidence for a *specific* chart-dependent solver defect in the current narrow circuit, and a useful target for chart-aware redesign. It does not show general covariance or justify fixing the global chart: on the earlier frozen570 adversarial panel, k1..10 all introduced 12 new value failures and k11 traded failures. No extra-coherent chart selection/synthesis or 885Q decoder generated here, no new benchmark admission. A legal reversible branch-predicate is still needed before compiling an adaptive rescue into a complete decoder.

Evidence: failed_chart.py, failed-chart-receipt.json, failed-chart.log. Reproduction requires the same frozen R13 raw binary, official runtime, full receipt and official failed-case receipt in the parent directory. All code and receipts preserved with separate SHA256 manifest.

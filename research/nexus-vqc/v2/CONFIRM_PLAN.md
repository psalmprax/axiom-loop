# Confirmation after the exploratory interval benchmark
The initial interval runtime beat the flat C reference, but lost to the independently
optimized classical coordinate compiler. V2 now adds batch compilation of all range
boundaries and an exact packed binary collapse/lazy Clifford relabeling representation.
Freeze confirmation with fresh range seeds 1701891 and 1915073 and fresh tape seed
20270129. Keep 10M states, nine trials, same global 12-gate word, 64 three-gate range
operations, same full readout and equality tests. Use the strongest flat native
histogram / cached count where legitimate, retain independent coordinate compiler,
and add a separate ideal packed flat baseline on measured-binary workload. Include
packed conversion/write/readout cost in product/Bell measurement comparisons.
Report every outcome including losses. No tuning after fresh confirmation.

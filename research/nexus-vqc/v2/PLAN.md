# Frozen local efficiency comparison — VQC V2
2027-01-01. Exact CPU-only engineering experiment (not a quantum speedup claim).
Primary: 10M active slots; uniform composed Clifford sequence and 64 heterogeneous range
operations, each including full ordered 10M-byte output AND state census. Compare V2
adaptive to C flat native copy/apply (strong existing kernel), and separate classical
coordinate-compressed compiler (range-boundary partition + vectorized gate labels +
fill). The latter represents a competing structured classical implementation.
Measurement panels: product with common independent per-address binary tape,
Bell pairs with common independent per-pair binary tape, and a high entropy measured
array followed by uniform gate composition. Include all state copies, full outputs and
counts; setup/reset identical starting states outside timing, tape generation outside
both and reported separately. Every output byte and count checked each trial.
Nine trials per panel, rotating order, retain all elapsed times and process peak RSS.
No artificial parallelism; OMP/BLAS threads 1, all CPU comparisons same process.
Two range corpora with disjoint RNG seeds; report both. Admit a bounded performance
improvement versus an arm only if outputs match and median is >10% faster; also
report win count and slowdown if not. No claim over best possible classical method,
and no claim of physical quantum acceleration.
Checkpoint comparison: same 10M six-cohort state; both write atomic file/fsync/hash;
flat raw NPZ and compressed NPZ baselines carry single lease metadata, verify
full restore/bytes. No speed claim about fragmented checkpts without data.

# Finite stochastic instrument and robust recovery transfer

The tests use a 3-data-bit repetition code with X-only data errors, ideal syndrome extraction followed by a noisy two-bit report, a deterministic single-bit-or-identity recovery selected from that report, and one independently modeled failed recovery. This is a finite stochastic model, not fault-tolerant circuit-level quantum error correction; it does not address phase errors, physical measurements, coherent control or leakage.

For a fixed report policy r and an error pattern e, report flip h, ideal syndrome s(e) and recovery-failure branch f, let e' denote the final bit-error pattern. Exact outputs are
  R(r)=sum_{e,h,f} P(e,h,f) 1[e'=0],
  L(r)=sum_{e,h,f} P(e,h,f) 1[wt(e')>=2].
R is full restoration probability; L is majority-decoding logical error probability. For each of 96 scenarios, enumerate all 4^4 deterministic policies and select maximum R subject to L<=L(standard), including standard itself. Feasibility guarantees no model logical regression and no restoration regression. Independent literal finite sums check the same outputs as local scalar contraction. This is an optimization of a recovery policy, not a new stabilizer code.

For robust recovery, each 32-family model is a convex hull of three specified joint-law vertices on error/report patterns with fixed recovery-failure probability. Each vertex law in the experiment is formed by independent data and report patterns with correlated errors allowed *within* each pattern; their mixture may couple the two patterns. Since R and L are linear in the joint law, the vertex constraints imply R(r)>=R(standard) and L(r)<=L(standard) for every convex mixture. A linear functional attains its minimum on at least one vertex, so max_r min_v R_v(r) with vertex non-regression is the exact minimax solution within the 256 deterministic policies. This guarantee does not extend to an arbitrary product of independently interpolated marginals, changed recovery-failure rates, or noise outside the convex hull. There are 96 vertex checks and 96 additional fresh mixtures.

Density-instrument tests use exact Q(sqrt(2),i) amplitudes. Both sides of a density matrix use a shared classical noise branch and shared measurement report. Independently mixing the bra and ket noise choices generally yields a different map; 12 explicit counterexamples reject that error. Independent exact dense statevector ensemble agrees with all 384 density entries. Only the stated two-qubit model is certified.

All these tests are additional to the 1,000,000 mutually exclusive mathematical inputs. No physical hardware, new complete native decoder, fault-tolerant threshold, or fresh model training is claimed.

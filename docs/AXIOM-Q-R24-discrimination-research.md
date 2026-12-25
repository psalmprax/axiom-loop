# AXIOM-Q R24 — coherent discrimination and ensemble/phase synthesis (MP11–18)
2026-12-25. Research artifacts, **not a competition submission**.

## Findings and scope
- Exact legal-domain Boolean interpolation over GF(2), vector coefficients contracted from immutable classical mask bits and shared conjunctions. This is coherent basis-state phase synthesis, not a destructive measurement of the quantum syndrome. The complete finite-domain checker verifies each legal phase for every classical mask and all input restoration, including illegal inputs for restoration only, and cancels all fresh HMR outcomes. The checker rejects deliberate phase and measurement-correction mutations.
- Checkpointed support subspace projectors use the R23 support-multiplicity theorem. In a chain of n prefix controls, build the first h, retain the checkpoint flag, measure/uncompute h-2 older flags and reuse those wires for the tail. On reversal, erase the tail, regenerate h-2 ancestors, erase the checkpoint, then erase ancestors. The planner selects a single global scratch budget using the full scaled-program score proxy Q² times expected Toffolis. This trades h-2 extra CCX for a smaller peak across all supports; exact compiled phase and restoration proof is independent of the planner.
- Full DQI: block reciprocal polynomial reduction of q(x) modulo the monic locator P(x), no error root/value reconstruction. For a block r*x^L + b, the high quotient is reversal of trunc_L(rev(r) * inv_series(rev(P))), then new r=b+trunc_L(quotient*P). Truncated Karatsuba implements the two products. Independent long-division and every weight 0..35 checks plus two fixed-seed official-distribution samples. Scalar-product schedules are not reversible gate counts; even the most optimistic schedule remains far above the existing ~315398 mean Toffoli with a rank-42 multiplier proxy. Locator generation and full reversible implementation remain unresolved.
- Chemistry: tight frame Q satisfying Q Q^T=I preserves the augmented Gram exactly in mathematics. LP over finite candidate directions minimizes the sum of column L1 norms squared (LCU objective). Across nine groups, 8910 pairs screened, 288 pair and 432 triple LPs. No positive reduction; 46-column exact split control preserves Gram and passes both salts but costs more. Numerical rank 45 for all nine augmented factors rules out exact 44-column representations of those fixed Gram matrices; does not rule out a different Hamiltonian factorization within tolerance.
- Inverse square root: share unconditional Walsh parity terms globally. For block selector s and parity p, s*(-1)^p=(p XOR s)-p. Collect the negative p phase coefficient modulo 2^64 across all blocks, then synthesize the block-selected positive terms. This preserves the R22 polynomial phase exactly, reducing distinct expensive rotation instances from 28635 to 16295. All 3133452 legal inputs independently simulated with input/scratch restoration. Unmodified local official verifier passed both salts at **one shot per input** (not default 64; deterministic measurement-free circuit), identical scores. Still 62.68× the 36Q incumbent cost.
- The full-size DQI replacement is classical only; the scaled DQI compiled files are **not** valid full-size Kaggle submissions. The full chemistry and inverse-sqrt candidate scores are worse. No new combined score or leaderboard claim; retain incumbent.

## Results
The audit consumes the actual binary hashes, independent proof records and all official receipts; the R23 reference is matched by problem spec. The 8 scaled candidates (5 ANF, 3 checkpoint) have 1,638,400 total verified shots across two salts each, four clear improvements vs R23. The GF8 n6 checkpoint control is byte-identical to R23; no promotion. See summary.json.

## MP status
MP11/MP12 coherent syndrome-subspace and direct support-functional synthesis implemented and verified on scaled examples.
MP13 nonlinear replacement: exact scaled polynomial and checkpoint schedules, full-size block remainder classical only.
MP14 alternative chemistry frames screened; candidate fails score gate (negative research result).
MP15 fixed-Gram rank bound measured; lower-rank full chemistry not established.
MP16 exact diagonal phase compiler and full input coverage; no new competitive inverse-sqrt score.
MP17 combined official resource score evaluated with correctness as hard constraint.
MP18 actual official local scaled DQI and full chemistry at two salts; full inverse-sqrt at two salts with nondefault one-shot-per-input. No full-size new DQI circuit, no combined promotion.

## Reproduce
From quantum-lower-qubit with pinned r4 official Kickmix + verifiers, sibling repository snapshots and R22/R23 artifacts:
```bash
source r24/env.sh
/usr/bin/python3.13 r24/run_anf.py
/usr/bin/python3.13 r24/run_checkpoint.py
/usr/bin/python3.13 r24/run_block.py
/usr/bin/python3.13 r24/ensemble.py
/usr/bin/python3.13 r24/compile_shared.py
/usr/bin/python3.13 r24/verify_shared.py
/usr/bin/python3.13 r24/test_r24.py
# For each scaled circuit: use --m, --n, --degree, --r per receipt; --salt r24-a/r24-b
# checkpoint salts r24-cp-a/r24-cp-b
/usr/bin/python3.13 -m dfthcsos.verify r24/chem-ensemble --salt r24-a
/usr/bin/python3.13 -m invsqrt.verify_submission_invsqrt r24/shared23.kmb --shots-per-x 1 --batch-size 14308 --max-workers 4 --salt r24-a
python r24/audit.py
```
The official verifiers and their licensed datasets are not redistributed here. R22 Walsh coefficients and original chemistry circuits required for reproduction are referenced by the previous evidence archives.

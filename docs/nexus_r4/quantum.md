# AXIOM-NEXUS R4: remove the redundant leading-coefficient guard

## New exact invariant

At the 15,220,793-instruction original F1+52 889Q prefix seam, R2 had borrowed P32 zero words for terminal endpoint passes. The infinity endpoint B initializes d=1 whenever the projected-history guard accepts P32=0. Its first 32 head steps are

    (n_i,d_i) -> (d_i + p_i1*n_i, n_i).

The pinned **actual endpoint binary** was segmented into 32 groups by head wires; for each group an independent arbitrary-dirty Boolean ANF evaluation checks preservation of every head bit and the two whole n,d words. All 1,536 output-bit equalities hold. The proof does not depend on frozen test labels, and n,d outputs are independent of all e inputs. The prior normalization implements v0=d32/n32 when n32≠0; a fresh independent native basis audit covers every 4096 scalar and 13 numerator basis cases, both endpoint normalizers, 53,248 lanes. The n,d recurrence is invertible for every head value. Applying the existing inverse leading recurrence to (1,v0) exactly returns (n0/n32,1/n32), since the initial d=1. Hence

    D35*nB = 1

on every selected, nonzero-nB input. D35≠0 follows from the existing P32-zero and nB-unit conditions; no hard-coded support, inferred label, or test-fitted threshold is used. The native redundant path removes the entire lead recurrence and combines the remaining guard bits. The internal D35 flag q882 is now clean, and q883 retains the same selected-terminal semantics. No full ABI replacement is claimed.

The P32-zero precondition is essential: if d starts with any other dirty field value, the identity is D35*nB=d0 rather than 1. Fresh native adversarial tests force nB=0 on the guarded history, and independently dirty P32 to trigger guard rejection.

## Actual recompiled measurements

| Component | R3/R2 T-like | R4 T-like | Reduction |
|---|---:|---:|---:|
| R2 joint terminal roundtrip | 19,872 | 14,332 | 27.878% |
| R3 complete selected point roundtrip | 22,640 | 17,033 | 24.766% |
| Incremental point query | 2,768 | 2,701 | 2.421% |

Width remains 887 physical qubits. Phase-paid HMR pebbling replaces the original dirty 12-control test and clean endpoint-unit predicate cleanup. The R3 point phase uses 8 available clean helpers, retires two early prefix nodes with HMR and conditional CZ phase payment, and recomputes them during cleanup. The point roundtrip now uses only 13 T-like gates for its selected root predicate instead of 80, removing 67T. R2 endpoint unit checks replace 10 inverse CCX with HMR and conditional CZ each. No additional quantum wires. Classical measurement bits are internal scratch beyond existing IDs.

All four frozen point selectors (0,1,4,3238) ran against their actual pinned R3 counterpart, with identical value, scratch and signed root-membership phases. Total 14,768 signed matched lanes include archive actual54 and dirty1024, 512 new adversarial dirty states, and 256 genuinely distinct new legal shift-orbit syndromes from 16 archived source words (disjoint from archived syndromes; fresh masks, two seeds). All 256 fresh legal prefix states were selected; all 2,048 new independent point pairs passed. Overall 2,432 independent support pair checks, 54 actual positive roots, 54 omitted-root detections, 1,931 omitted-HMR repayment phase discrepancies, all legitimate lanes zero observed errors. There were 4,480 exact scalar D35*nB=1 checks and 2,040 guarded nB-zero refusals. The scalar invariant was established with the fixed endpoint/chart normalization contracts and exact binary block proof; the finite native basis audit is not an exhaustive 24-bit nonlinear input test. Fresh orbit cases are new shifts of known source words, not universal fresh-support proof.

## Remaining architecture / exact negative cost

R3 polynomial head-retirement proof remains valid: when D mod q≠0, recover P from Y=qN+PD by modular inverse, then N by monic q division. All 1,536 actual selected seam steps pass and 51 deliberately singular collision controls demonstrate local information loss when D mod q=0. The final polynomial bank 852 bits plus 48 preserved endpoint/carry bits naively exceeds 887. The new invariant identifies nB as mathematically reconstructible from the final leading coefficient, but does not yet clear nB coherently while preserving every rejected branch or price such retirement. This is a path toward the missing liveness reduction, not completed architecture.

Unrolled 4095-point root-only diagnostic scan still costs 11,074,927 T-like operations before actual amplitude evaluation/closing. Do not promote this as a competition decoder. The complete 889Q source is the donor prefix whose native states were tested, not a complete decoder with this R2 experimental guard inserted. Thus no full 889Q or 887Q competition score change has been measured, and the 5607T reduction applies only to the scoped R3 component. The incumbent remains unchanged.

## Reproduce

Python 3.13 + NumPy for original native simulator, Python 3.12+ for adapter and unit tests.

    python quantum_r4.py /path/to/assets /path/to/output

The runner verifies all 18 private artifact pins before importing simulator/verifier, re-executes the exact endpoint ANF proof, independent normalization basis audit, native matched signed tests, and polynomial proof audit, then emits canonical JSON and native binaries. Private assets restore R2/R3 archives under r2/ and r3/; original competition kit under contest/; Trillion2 archive under components/; frozen narrower archive under narrow/; strict-native-fixture-receipt.json at root; F1+52 gzip decompressed as f1cost52.kmb. All input paths/hashes are in r4-quantum-artifact-pins.json. Input simulator and complete decoder are never republished.

Public unit tests check endpoint inverse identity, essential dirty d0 guard, fail-closed component scope and replay coverage. Point the private receipt test at completed output using NEXUS_R4_QUANTUM_OUTPUT.

Deliver private evidence: four r4-redundant-point-*-roundtrip.kmb, terminal-redundant-receipt.json, terminal-poly-audit.json, endpoint-anf-receipt.json, normalizer-basis-receipt.json and logs. Intermediate HMR-only candidate and prior unsquared-chart negative are preserved for research, not a promoted benchmark.

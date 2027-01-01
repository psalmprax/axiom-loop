# Exact observable-first virtual runtime and hybrid recoder prefix DAG

## Quantum runtime

The runtime computes Hermitian Pauli expectation batches on circuits in the pinned AXIOM-GTC Clifford+T gate set starting at |0...0>. It does not replace full-state, amplitude, sampling, mid-circuit measurement, QEC recovery, or physical quantum hardware execution.

For an observable P, its Heisenberg expectation is <0|U†PU|0>. Every term has an exact coefficient in the eighth-root-of-unity cyclotomic ring. A Clifford gate maps one Pauli to one Pauli; a diagonal CCZ with Boolean phase f(b)=b0b1b2 obeys
U† X^x Z^z U = X^x Z^z diag((-1)^[f(b) xor f(b+x)]).
If x vanishes on the three gate wires, the derivative is zero and the gate is omitted from this observable. Otherwise the derivative's 8-point Walsh expansion has exactly four nonzero coefficients; the resulting signed Pauli terms are represented exactly and combined. CCX uses H on its target, CCZ, H. T/TDG use exact two-point Fourier expansion of ω^(±(2b−1)), or commute when the local X mask vanishes. At the final computational input, retain only Pauli terms whose X mask is zero. No approximation or global-phase inference is used.

A conservative structural batch preflight propagates exact Clifford masks and tests commutation until branching is needed, then overapproximates each support and term count by at most ×2 (T) or ×4 (CCZ/CCX). A query batch chooses the reverse route only if this upper bound on **aggregate Pauli nonlinear expansions** is smaller than the number of nonlinear updates in ONE complete forward simulation. Otherwise it keeps the existing exact factored forward engine. Coefficient/term budgets are enforced without truncation. If reverse execution exceeds budget, it falls back atomically, recording its discarded work conservatively. This is a conservative structural routing criterion, not a proof of optimal execution time or global universal superiority. The two nonlinear units have different costs: one forward operation applies to a whole factored state, one reverse operation expands a single Pauli. Therefore the report also measures comparable underlying exact cyclotomic coefficient helper calls in separate instrumented replays (same `_mul,_add,_scale,_neg,_iphase` functions on both paths), and uninstrumented paired timings. Bit manipulation, Python object overhead, and coefficient normalization are not included in the helper counter.

The frozen panel is derived from the actual pinned GTC random-12 circuit generator and documented GHZ/product families, plus disjoint seeded structured heldouts. It includes local and broad queries. All 40 batches/370 observables matched actual FactoredFrameSimulator exactly; 12Q rows also matched ExactFrameSimulator. Independent direct small dense statevectors verified 864 random Pauli expectations, max numerical residual below 10^-12. Eleven batches chose reverse, 29 chose full forward; five required no nonlinear expansions. Forward updates vs charged reverse/fallback units 788→469. Actual exact coefficient multiply calls 50,628→45,368, additions37,311→32,863; total 104,285→93,758 helper calls, with more scaling operations. This is work reduction under these structured query workloads, not a comparison of protected decoder cost or physical resources.

## Hybrid model

The archived model has six learned stochastic primitive tensors on the modulo-eight word domain. The existing `compile_mul` builds four stochastic multiplication recoders (legacy, short, signed, binary). Its ordered matrix-vector contraction sequence is not algebraically deterministic: alternative addition paths can give different probability distributions. We share only IDENTICAL prefixes of these action sequences:
    (initial basis word, ordered sequence of exact learned add/double/neg actions).
Each prefix has the same numerical execution order and exact array layout as the original. Every intermediate is read-only and the cache is local to one compile call/weight identity; no posterior memo, no cross-model reuse, no symbolic answer injection and no altered stochastic semantics. For one model, 540 original 8×8 probability contractions become 86 exact contractions (84.07% setup work reduction), 94 prefix states and 6,016 bytes of numerical prefix payload. Inference workload and trained weights unchanged; this is not physical CCX savings or a general language-model result.

The prior R6 panel is retained unchanged. A new 24-task panel is frozen before evaluation, excludes every earlier task signature and uses exact full-grid certificates. All actual 22 frozen arm records (20 unique weights) are restored by the pinned loader, which verifies actual source and weight bytes. Both old and DAG compilers use the same R6 runtime, same selectors, same policy, and same cold execution budget. The report includes exact posterior/route/gate/prediction checks, setup and complete measured times. No model promotion is implied by work-count reduction alone.

## Resource interface

`resource_interface.Runtime` admits only CPU exact arithmetic for this observable ABI. Immutable request descriptors commit the backend, wire/gate/query shape and requested term, term-visit, and forward support budgets. The local resource pool reserves before execution and releases on all exit paths, including failure. Aggregate requested work is bounded; exact forward budgets are separate. Device presence is probed separately and does not authorize an unverified GPU kernel. GPU is explicitly unadmitted, no certified exact GPU implementation. These are logical software capacity reservations, not OS process scheduling, hardware attestation, physical RAM, GPU kernel execution, or an OS security boundary.

## Reproduction

Pinned GTC checkout `eed94a2069f0011530ac3030bf68c30ec777ab29`; LOOP checkout `c39b7778dde2bc190a149956b1f4aef4af0ea6d2`.

```sh
PYTHONPATH="$PWD/gtc/src:$PWD" python -m unittest -v
OPENBLAS_NUM_THREADS=1 python virtual_study.py --gtc gtc --out results
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python model_study.py --loop loop --gtc gtc --out results
```

The two frozen panels and hashes in results must be preserved. The optional --freeze-only command reconstructs them; it is not part of evaluation. Model archives restored under model-pinned-inputs and git clones are not delivery artifacts. Result JSON and code are small reproducible assets.

## Final measured disposition

All model records passed and 15,840 held-out predictions across prior and fresh panels are unchanged (7,782/10,560 prior; 3,534/5,280 fresh). Across 22 models, 11,880→1,892 probability contractions; paired setup times (10 repetitions per arm) 360.8→232.9 ms, but full prior inference 26.697→26.707 s and fresh14.568→14.649 s. The recoder DAG is retained as a correct setup/work-count candidate, not an end-to-end speed default. The virtual final paired wall time was 310.6→381.8 ms (earlier instrumentation-free run 282→229 ms); unstable speed is a negative result, not a promotion. Both work metrics remain reproducible. Runtime GPU capability remains unadmitted; device presence unknown in the inspected environment.

# Independent structural-splice peer review

## Actual replay

Four archived 8-qubit sparse causal model checkpoints (seeds 261226/261227, hybrid and matched classical) were loaded from the authorized frozen archive with each NPZ and corpus SHA256 checked against the archive receipt. Fresh held-out original inputs, not root's splice RNG, were used. Independent oracle applies literal Python-list splices in reverse index order to each batch row, thereby avoiding the implementation's sorted segment-concatenation logic.

**288 batch transactions, 672 sequences, 243,216 complete logit entries** tested, including chained truncation using returned cache binding. All greedy predictions and all complete fresh logits agreed; maximum logits deviation 3.553e-15, maximum difference of all cached layer arrays 7.106e-15. All 16 edit categories reached in all four checkpoints: prepend, append, pure truncation, delete first, insertion across anchor boundary, deletion across anchor boundary, unsorted two-edits, preserved replacement with append, later actual edit following unchanged replacement, repeated-token insertion, keep-last/keep-first, total replacement, adjacent delete/append, last-token substitution, and unordered two splices. Earliest common prefix independently computed across all rows; cached prefix preserved, expected number of recomputed quantum anchors matched. Returned bindings checked, old cache remained unchanged. 30 adverse controls stale expected hash, mutated tokens/logits/KV/quantum anchors, overlap, capacity overflow and no-op rejected.

## Correctness scope and proof

Identical token prefix at identical positions implies identical embedding and causal outputs by block induction; the model's second-block sparse anchor is floor(position/4)*4 and always causal. Keeping ceil(f/4) anchors before first disagreement f preserves all needed previous-anchor values; suffix recomputes anchors from f onward at original absolute phase. Suffix attention uses full old-prefix plus freshly computed suffix keys/values with the causal offset; residual/MLP computations are token-local except the same causal anchor. A truncation that preserves the entire shorter prefix requires no new inference. All conclusions apply to this architecture, frozen weights, and causal sequence maximum 24. Baseline full forward is prior independently recreated NumPy implementation, not a second model architecture; independent splice oracle and complete fresh logits test the reuse path.

The reported reduction in attention dot products counts rectangular dense query-key entries (including entries later masked), not physical gate count, wall time or hardware speed. Quantum anchor reduction counts evaluations not quantum speedup. No new training or next-token accuracy improvement, no result on newer R40/R46 weights.

## Three implementation gaps

1. `splice_tokens` sorts unvalidated edit records using r['start']; a malformed record [{}] fails with KeyError, not documented/consistent ValueError. Still fails to produce a candidate, but callers that handle ValueError only are not robust. Validate each schema before sorting.
2. A valid-integer insertion array of dtype uint64 with int64 old tokens passes range and integer checks, but concatenation silently promotes to float64, then weights indexing raises IndexError. This is a genuine valid-input rejection. Validate range first then cast insertions to old signed integer dtype (or canonical int64). Reject noninteger old state before inference as appropriate.
3. Inherited `cache_hash` binds weight bytes and cached arrays but does not bind mutable model.mode; switching hybrid/classical leaves existing cache digest unchanged (observed all four arms). Freeze the execution mode and include it, architecture/version, weight names/shapes/dtypes and domain delimiters in the trusted binding. This is a version/authentication-contract deficiency, not an actual wrong accepted hash on the frozen modes tested. The expected hash is a trusted caller token; digest alone cannot authenticate against an attacker able to replace that expected token as well.

Recommendation: bounded structural splice semantics passed; production-safe input validation, full execution context binding, and wider supported architectures remain open. No source modifications made by independent reviewer.

Artifacts: peer_model.py, PEER_MODEL.json, peer-model.log. Run via OPENBLAS_NUM_THREADS=1 python peer_model.py in this directory with restored archive and previous integration source.

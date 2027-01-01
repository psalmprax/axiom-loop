# R3: coordinate-covariant field completion

R2 compared cyclic and commutativity completion of partially observed finite-field
bilinear tensors using fixed seed arms. R3 transports the cyclic candidate to the
transpose chart and then swaps the two input basis maps back, leaving the output
map unchanged. For field multiplication (F(a,b)=O(L(a)R(b))),
(F^T(a,b)=O(R(a)L(b))). This allows cyclic search when the original matrix has
many fully observed columns but few fully observed rows. Every candidate passes
the **original-axis** APEDP independent exact verifier; the transpose is never
used to excuse a violated observation.

The policy study uses a fresh deterministic 96-case development panel and
112-case structural holdout (mixed GF(4096)/GF(16777216)), with fixture hashes
fixed in code. The R2 baseline is reconstructed from its original development
receipts; the R3 logistic model is fitted only on its development panel and the
cost penalty is selected only on that panel. Plans are written and hashed before
all holdout route labels are computed. An orientation-aware structural heuristic,
single learned route, and learned portfolio share the at-most-eight-anchor and
at-most-two-call envelope. The finite oracle is ex-post and cannot be deployed.
Each route is checked by exact truth tensor and eight independent field operand
pairs. No fallback is triggered by hidden truth; it stops on verifier acceptance.

A first control audit found 6 double-transpose candidates accepted, all exact
symmetric tensors. That initial false classification was retained in the
experimental receipt. Tests now distinguish genuinely asymmetric original
observations (incorrect swap must be refused) from a symmetric tensor (both
orientations must reconstruct identical truth even when gauge-dependent input
maps differ). No fixture, model, route selection or evaluation criterion changed
during that correction.

R3's selected structural early-exit policy is **not** a learned-model
superiority result. Structural candidate-count rules can exploit the new chart;
the trained router remains experimental unless it beats the fixed and
structural policies in quality and cost. Route counts are exact workload counts,
not CPU time/speed claims and not quantum LLM training.

The distinct 48-case exploratory challenge with sparse dense-cross observations
is locked after primary study design, to probe the cases for which transpose
chart admissibility is mathematically decisive. It freezes its checkpoint
without retraining and does not replace the primary holdout.

# Additional exact integrations and their limits

## Rectangular recovery uncertainty

For fixed stochastic report policy x_{yc}>=0 with sum_c x_{yc}=1, data-error pattern e, report flip z, and recovery omission probability r, exact modeled restoration and majority-decode logical failure are

R(P,x) = Σ_{e,z,c} P(e,z) x_{s(e) xor z,c} [(1-r) 1_{e xor c=0} + r 1_{e=0}],

L(P,x) = Σ_{e,z,c} P(e,z) x_{s(e) xor z,c} [(1-r) 1_{wt(e xor c)>=2} + r 1_{wt(e)>=2}].

The four commands are identity and three single-bit X corrections. This is a restricted synthetic code, not a physical quantum recovery circuit. Treat complete law on (e,z,omission) as uncertainty variable. Independent convex mixtures of the three data laws, three readout laws and recovery endpoints are within convex hull of all product vertices (product weights). Both metrics are linear in the complete law for fixed policy, so no-regression inequalities at every vertex imply them throughout that hull. They do not extend to an arbitrary law with only marginal restrictions, latent-dependent recovery not in the hull, or circuit faults such as hooks/phase/leakage.

For each family evaluate all 256 deterministic maps and maximize minimum vertex R with every-vertex R>=baseline and L<=baseline. Randomized policies use 16 nonnegative action probabilities and worst-case variable t, optimize max t with the same constraints plus t<=R_v. Numerical LP merely proposes a vertex/support. Ratios reconstructed over exact rationals are checked against every primal inequality. Exact dual multipliers satisfy sign and column conditions, and matching dual objective certifies global optimum in this restricted randomized policy class. Certificates for the 15 strict randomized winners attain zero duality gap. Other families use safe deterministic fallback; no unverified optimality claim. Literal independent latent-event summation matches all vertex metrics. The prior diagonal-hull policy regresses at 33 product vertices; the new policies have none. Thirty-two families, 855 product vertices, 96 additional independent mixtures, all exact.

## Atomic semiring editing

Each edit references the same verified old cache and distinct factor. Parse all replacement tables, then compute transitive closure of changed leaves in the verified fixed dependency DAG. By induction on topological order every unaffected node has identical input tables, operation and receipt. Each affected node is rebuilt only once. The result is a pure new candidate, no mutation or commit before verification. Independent full local certificate verification checks the final graph, and both content and canonical JSON type-sensitive digests bind receipts and dependency accounting. This does not claim atomic database transactions or adversarial concurrent mutations; callers must preserve immutability of cache inputs.

Normalized probabilities may have zero partition after one edit even if the combined edit is valid. Two factors (1,0) on same binary variable give valid point mass at0. Individually replacing either by (0,1) gives product zero and is refused. Replacing both atomically gives point mass at1. This is constructive atomic-only scope beyond sequential admission. Reverse edit order changes the request digest but not the final graph/certificate. Exact full fresh verification still incurs cost, so local arithmetic reduction is not end-to-end speed.

## Causal model suffix reuse

For an autoregressive decoder with causal attention and positionwise FFN, altering tokens at indices i,j cannot affect hidden states, keys, values or logits at positions <min(i,j), by induction on layers. The sparse quantum anchor residual uses only the latest anchor index <= each token. Rebuild anchors at or after the earliest edit; reuse earlier anchor features. Concatenate cached prefix keys/values with recomputed suffix keys/values and evaluate suffix queries with absolute causal mask. Both blocks follow the dependency rule. Fresh full evaluation independently checks every logit after two-token edits, including the unchanged prefix. Trusted-cache content hashes reject stale/accidental corruption and malformed/duplicate edit positions; hashes are not authentication against an attacker able to replace both cache and trusted digest. No new training, exact integer arithmetic, hardware quantum advantage, or latest model proof is claimed.

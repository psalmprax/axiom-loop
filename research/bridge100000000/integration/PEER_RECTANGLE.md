# Independent peer review: rectangular QEC uncertainty and randomized policy LP

**Pass within stated synthetic assumptions.** The exact receipt is reproduced by peer_rectangle.py, which does not import the source rectangular optimizer, preceding QEC model or preceding peer oracle. No source/repository edits, additional counted case IDs, hardware run or general QEC improvement claimed.

## 1. Independent finite replay

- 32 original synthetic X-only three-bit families; 855 actual product vertices (three data laws × three report laws × two/three distinct omission-rate vertices).
- All 2,565 baseline/deterministic/randomized vertex metric pairs exactly matched stored rationals by independently enumerating latent data pattern, report-flip pattern, and actual omitted/applied recovery.
- All 8,192 deterministic policies (256 per family) exhaustively checked with exact tie-break and both baseline protections; selected deterministic optimum matched every family.
- All prior joint-hull policy rates on enlarged rectangle recomputed: **33 protected-metric regressions at product vertices**, distributed across five families 11,16,20,21,24 with 6,6,6,6,9 respectively. These do not invalidate the earlier narrower hull result.
- New deterministic and randomized policy: zero declared vertex regressions. Independently checked 96 new mixtures of each data/readout/recovery factor, direct latent enumeration exactly equals multilinear weighted vertex expansion.
- Mean worst restoration (equal family weighting): 52.02935% baseline → 52.12351% deterministic → 54.32843% randomized. One strict deterministic-family gain, 15 strict randomized-family gains; randomized beat deterministic in those 15. This is modeled full residual-mask restoration, not a physical logical error rate or fault-tolerant threshold.

## 2. Scope of the uncertainty theorem

Let data error law e∈conv{e_0,e_1,e_2}, report noise law f∈conv{f_0,f_1,f_2}, recovery omission r∈[r_lo,r_hi] (with original interior r present as an extra vertex). Per vertex, these three uncertainty components are combined as product laws. A fixed randomized recovery policy p(c|reported syndrome) chooses a recovery command independently of the unobserved data/noise profile except through the reported syndrome. Command omission has probability r; omission is identity, not arbitrary faulty-gate behavior. The modeled metrics are sums of exact latent probabilities times restoration/logical-failure indicators and policy probabilities.

For each fixed policy, any independent mixture e=Σ α e_j, f=Σ β f_k, r=Σ γ r_h yields each modeled metric as the corresponding product-mixture-weight average of vertex metrics (α_j β_k γ_h). Thus multilinearity ensures restoration nonregression and modeled logical-error nonincrease throughout the stated independent rectangular family if all product vertices satisfy these inequalities. In fact both metrics also remain protected over the convex hull of these complete **product joint laws**, since expected indicators are linear in the complete latent joint law; this permits correlation induced by mixing full vertex laws. It does not imply robustness to arbitrary dependence outside this hull, state/command-dependent omission, unseen error patterns, arbitrary coherent noise, adaptive adversary observing policy random draws, or uncertainty bounds not represented by these vertices.

The rectangle enlarges the prior matched joint-profile hull precisely by allowing independent choices of its data and readout marginals and bounded omission-rate choices; the earlier cross-marginal negative controls justified this improvement. No claim is made for all possible couplings of allowed marginals. The underlying code is still synthetic X-only with classical report flips and ideal final majority decode, four allowed commands and no repeated syndrome extraction or full circuit fault propagation.

## 3. Randomized-policy primal/dual validity

The primal variables are 16 conditional command probabilities (four report labels × four allowed commands) and worst-restoration variable t≥0. Per report label Σ_c p(c|y)=1, all p≥0. Each vertex with restoration linear form a and logical-failure form b imposes a·p≥baseline_restoration, b·p≤baseline_logical_failure and t≤a·p. Maximize t; source converts to minimization of −t.

The peer checker reconstructs each exact coefficient from its direct latent enumeration. It verifies all 32 rounded/reconstructed randomized policies and exact primal worst values: t equals the independently recomputed minimum restoration among all vertices. For each of the 15 provided feasible duals, it verifies the complete rational inequality system. For min c·x with A x≤B, E x=h, x≥0, dual y≤0 and unrestricted z satisfying A^T y+E^T z≤c gives lower bound B·y+h·z≤c·x. All 15 satisfy exact equality, hence prove global optimality over the stated randomized policy polytope. The other 17 have feasible exact primal policies but no exact dual optimality proof; they must not be called globally optimal randomized solutions. A numerical optimizer proposal is not used as mathematical certification.

## Evidence

peer_rectangle.py, peer-rectangle.json and peer-rectangle.log. Exact input/target receipts are SHA-bound in peer result. No overlap with 100M-case branch IDs. The model remains a finite synthetic recovery decision problem, not a new QEC code, hardware threshold, or proof of general quantum advantage.

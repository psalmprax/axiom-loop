# Exact cross-STEM safety/control certificates — 100M-case campaign slice

## Scope and reproducibility

Exclusive IDs 82,000,000–99,999,999. Six analytical families of 3,000,000 cases each. Actual native C++ execution: **18,000,000 exact inputs**, 9,000,000 admitted checks, 6,000,000 explicit counterexamples, 3,000,000 refused malformed/underdefined inputs, zero failures. Every input runs a direct oracle contrasting an analytic criterion with an independently constructed finite event, coordinate, corner, arithmetic or modal-state check. No count is extrapolated from a subset. Domain status is pass=0, counterexample=1, refused=2; a failure aborts and cannot inflate completed counts.

Input injectivity is mathematical, not an identifier nonce. In each typed family, j=0,…,2,999,999 is reconstructed from an actual observable or model quantity: data flip lower endpoint p0=j+101; temporal joint atom/marginal or malformed probability with variant-specific domain; localization coordinate x=j+10 recovered from the squared range difference; uncertainty radius R=j+2; physically observed total histogram count N=j+100; positive physical cell measure M=j+2. The six types are semantically distinct. Different status variants of the temporal probability model have disjoint schemas/validity conditions and injective actual values. No universal superiority claim follows.

The executable streams exactly 1,800 contiguous blocks of 10,000 cases. Per block input SHA256 starts with family index encoded as signed-two's-complement little-endian 64-bit word, then each canonical input length and input values, each similarly encoded. Certificate SHA256 starts with family index, then each status, certificate length and values. The native source defines each array below. No giant raw data dump is retained: ledger.jsonl stores ranges, actual counts, both digests. witnesses.jsonl retains 36 deterministic examples at the first/last case of every status interval in all six families. stem.cpp reconstructs any aligned range; run ./stem START_OFFSET END_OFFSET in a fresh directory, offsets relative to 82,000,000 (exclusive end). Compiled with g++ -O3 -std=c++17 and linked -lcrypto. The separate verify_ledger.cpp imports no generator source and independently reconstructs input and certificate mathematical values, compares every block's actual commitments byte-for-byte, and records verified counts. This second implementation uses alternate analytic condition, expanded coefficient or modal computations; it does not merely rehash the ledger. Runtime receipts distinguish primary and verification execution.

## 1. Restricted QEC: joint uncertainty versus independent rectangular uncertainty

IDs82,000,000–84,999,999. Synthetic X-only three-bit repetition-code subset: data error either mask0 or mask1, one syndrome bit changes, other report bit fixed0. Baseline commands mask1 when reported syndrome1; candidate never commands. Nonzero commanded correction is independently omitted at probability r. Data bit flip p and classical report flip q are independent inside a profile. No multi-bit faults, quantum phases, coherent gate faults, repeated measurement rounds or new QEC codes are represented.

The exact restoration gain is (1−r)[(1−p)q−p(1−q)]=(1−r)(q−p). Logical-majority errors are zero for this restricted error/correction support. For fixed r, metric gains linear in joint law guarantee nonnegative gain over a convex hull of admitted joint-law vertices. For a rectangle permitting independent choices of p∈[p0,p1], q∈[q0,q1], the minimum is (1−r)(q0−p1). Thus the rectangle guarantee is stronger; checking only matching diagonal profiles p0,q0 and p1,q1 cannot establish it.

Valid cases satisfy q0≥p1, counterexamples have q_i≥p_i for both matching profiles but q0<p1, so a valid claimed joint mixture fails on the independently chosen cross corner. Malformed probability intervals are refused. The oracle directly enumerates the actual latent data mask, syndrome report flip and recovery omission for each of four corners, compares exact restoration gain to the candidate formula, checks both logical counts and a rational positive joint-law mixture. Independent replay uses explicitly weighed restoration events. This is a new scalable parametric verification of the **restricted rectangle guard**, not a performance result for general QEC.

Input [D,RD,p0,p1,q0,q1,r], with probability denominators D and RD. Valid/counterexample certificate [gain00,gain01,gain10,gain11,mixture_weight0,mixture_weight1,weighted_joint_gain,min_gain], gains over common D² RD scale; mixture weights not normalized inside the stored numerator. Refused cert exceeds denominator by positive amount.

## 2. Temporal Pauli channel composition with correlated events

IDs85,000,000–87,999,999. Two ordered Z-Pauli noise events on one qubit, joint probability table p_{ab}, a,b∈{0,1}. Actual channel is Σ p_ab Z^(a XOR b) ρ Z^(a XOR b). Its effective dephasing probability is p01+p10; diagonal matrix units remain unchanged, coherence matrix units are multiplied by 1−2(p01+p10). The distribution of odd parity must come from the declared joint temporal law. Complete positivity and trace preservation follow directly from the actual nonnegative normalized stochastic Pauli Kraus mixture, not from finite-sample positivity.

Valid cases contain a genuine correlated joint table. Counterexamples use same time marginal p at both stages, but either share one noise bit (joint support00/11) or use independent noise bits. Shared noise cancels exactly, giving identity; independent noise has nonzero odd parity probability2p(1−p), with different future |+> measurement probability. Both marginal channels are CPTP; equality of marginal channels alone is insufficient to identify their composed process. Negative joint probabilities are refused. Direct oracle applies the two ordered Z events to all diagonal/coherence matrix units with exact signed weights. This extends earlier record-conditioned instrument tests to temporal noise-correlation semantics, not an arbitrary non-Markovian quantum process theorem.

Valid input [D,P00,P01,P10,P11], denominator D, cert [odd,even,coherence_numerator]; counterexample input [D²,shared00,shared01,shared10,shared11,ind00,ind01,ind10,ind11], cert [shared_coherence,ind_coherence,shared_plus_numerator,ind_plus_numerator,common_plus_denominator]. Refusal identifies negative index/value. All weights exact integers.

## 3. Squared-range observations with unknown common additive sensor bias

IDs88,000,000–90,999,999. Measurements at known planar beacons a_i=(a_ix,a_iy): r_i=||x−a_i||²+β, one common unknown bias β. Differencing with beacon at origin cancels ||x||²+β. For beacons (0,0),(A,0),(0,B), A,B≠0, recover x=(r0-r1+A²)/(2A), y=(r0-r2+B²)/(2B), β=r0−x²−y². Additional beacon (A,B) must obey r3=r1+r2−r0. More generally, affine spanning of beacon differences is essential. For collinear beacon differences, unobserved orthogonal coordinate and shared bias may compensate; exact matching readings do not identify position or bias separately.

Valid cases reconstruct large actual integer points plus bias, then independently recompute all four squared ranges. Counterexamples use four collinear beacons, distinct orthogonal coordinate y→y+1 and adjusted nonnegative bias β' = β+y²−(y+1)²; all readings exactly equal. Refusals perturb fourth measurement by1 despite first three determining a unique candidate. Independent replay constructs ranges from expanded affine differences and checks the rectangle relation. This is a mathematical observation-identifiability criterion for a stated squared-range-plus-offset model, not an applied sensing accuracy, triangulation hardware or physical localization claim.

Input four consecutive triples [a_ix,a_iy,r_i]. Valid/refusal cert [x,y,bias,number_of_matching_readings,fourth_prediction_minus_reading]. Counterexample cert [x,y,β,x,y',β'].

## 4. Robust affine temporal reachability under shared vs independently varying disturbance

IDs91,000,000–93,999,999. Four-step scalar system x_{t+1}=a_t x_t+b_t θ_t. Initial interval [l,h], disturbances in [-R,R]. Expanded final state is A x0+Σ_i w_i θ_i, A=∏ a_i and w_i=b_i∏_{k>i}a_k. If one shared nuisance θ is reused at every step, exact reachable interval is [min(A l,A h)−|Σ w_i|R, max(A l,A h)+|Σ w_i|R]. If each θ_i can vary independently, exact interval radius is RΣ|w_i|. Both follow from affine support optimization on a box, respecting actual dependence.

Valid cases independently execute the four-step state recurrence at every shared nuisance corner and every independent corner, and compare both exact closed-form ranges. Counterexamples choose signed coefficients so Σ w_i=0 but Σ|w_i|>0: assuming shared cancellation for independently varying disturbance yields a false robust bound, with explicit escaping initial state and corner mask. Refusals invert disturbance interval endpoints. Independent replay expands influence coefficients directly and selects maximal witness analytically rather than dynamic recurrence. This safeguards bounded scalar affine control/model checking, not arbitrary nonlinear dynamics, time-varying physical systems or engineering designs.

Input [l,h,disturbance_lo,disturbance_hi,a0,b0,...,a3,b3]. Valid/counterexample cert [A,Σw,shared_lo,shared_hi,ind_lo,ind_hi,max_witness_x0,max_corner_mask]; mask bit i=1 chooses upper disturbance at step i. Refusal cert reversed interval width.

## 5. Bounded nonnegative integer histogram moment inversion

IDs94,000,000–96,999,999. Let nonnegative integer counts n0,n1,n2 have total N, exact first moment m=n1+2n2 and second moment interval l≤n1+4n2≤h. Set k=n2. Then n1=m−2k, n0=N−m+k. Feasible integer k interval is

max(0,m−N,ceil((l−m)/2)) ≤ k ≤ min(floor(m/2),floor((h−m)/2)).

This bound is necessary and sufficient by direct reconstruction, not just interval overlap. Cardinality max(0,upper−lower+1); each admissible k gives one histogram. Real or rational relaxation can be feasible while the integer interval contains no point, notably when an exact second moment has wrong parity relative to m. Counterexamples exhibit doubled nonnegative half-integer real counts satisfying all moment equations, yet no integer histogram; no generic lattice theorem is claimed.

Positive inputs contain a narrow actual interval around a feasible moment with cardinality verified by independently enumerating each observed second-moment integer and reconstructing n1=2m−s, n2=(s−m)/2,n0=N−n1−n2, rejecting bad parity and negativity. Counterexamples impose a one-unit shifted second moment, certificate records doubled relaxed count witness. Refusal l>h. Independent replay uses allowed parity in the real second-moment interval. This is a concrete exact count constraint guard for histogram/resource and discrete-law inference.

Input [N,m,l,h]. Valid cert [lower_k,upper_k,count]. Counterexample prefixes doubled counts [2n2,2n1,2n0], then bounds and zero count. Refusal cert reversed interval width.

## 6. Composed explicit finite-volume diffusion: terminal versus per-step energy guarantees

IDs97,000,000–99,999,999. Two volumes with masses m1=M and m2=kM, positive conductance κ=1, cell values u,v. Explicit finite-volume diffusion step

u' = u − dt(u−v)/m1,
v' = v + dt(u−v)/m2.

Conserved mass M(u+k v). Difference δ'= (1−h)δ with h=dt(1/m1+1/m2). Weighted energy E=M(u²+k v²)/2 decomposes into constant conserved-mean term plus positive multiple of δ². Consequently every input state has energy nonincrease in that step iff h∈[0,2]. For a sequence of steps, terminal modal factor is Π(1−h_i). Terminal contraction does not certify every intermediate step: an amplifying step (e.g. h=3, factor−2) can be hidden by later contraction.

Positive cases use four exact rational timesteps with 0<h_i≤2, verify actual scaled integer cell updates, mass conservation, exact modal factor, and weighted energy comparison in signed 128-bit arithmetic at every step. Counterexamples have h=(3,3/4,1/2,3/2): first step increases energy while final energy decreases. Negative timestep is refused. Independent replay derives every intermediate physical cell value from conserved mass and modal difference, not from the generator's cell-update recurrence. No claim for general multidimensional diffusion, irregular geometry, arbitrary nonlinear PDE, physical force or new energy source.

Input [M,k,u0,v0,n0,n1,n2,n3], h_i=n_i/4 and actual dt_i=n_i kM/(4(k+1)); certificate final [U,V,D,P,4^4,number_of_growing_steps] where u_final=U/D, v_final=V/D, P=∏(4−n_i). Refusal stores negative step numerator.

## Cross-project use

- GTC: safe uncertain tensor/kernel transformations and exact interval/domain guards; no acceleration or rank claims.
- LOOP: probabilistic learned model transfer must preserve declared temporal noise/dependence and observations, not just one-step marginals; no model training/accuracy claim.
- SCIENTIA-X: exact algebraic equivalence, integer/parity guards and structural identifiability witness admission.
- APEDP: coordinate and partial-observation consistency, uncertainty-aware equation discovery and explicit timestep stability guards.
- MAG-GRAV: generic conservation and metrology/identifiability diagnostics only; no propulsion, levitation or gravity control claims.

These are six scoped and familiar mathematical mechanisms implemented as exact falsification/admission gates, not a foundational universality claim. A finite count, even every one of these 18 million cases, does not remove applicability assumptions.

# Compositional and uncertainty-aware STEM semantic guards

## Scope and reproducibility

Cases 82000–99999: 18,000 distinct actual mathematical inputs, six families of 3,000 each. Per family 1,500 valid exact certificates, 1,000 explicit counterexamples to a stronger claim, 500 refused malformed or underdefined transfer claims. Total 9,000 valid, 6,000 counterexamples, 3,000 refusals, zero failures. Rational parameters vary actual chart coefficients, nuisance sensitivity, channel strength, moving-boundary coefficients, generator transition rates, interpolation nodes and cell storage, not merely a nonce. All calculations use arbitrary-precision Fraction, exact bivariate polynomial coefficients or Gaussian rational matrices.

Run generate.py to reproduce the compact case array and summary, then check.py for receipt-only replay. Independent checker uses exact.py solely as arithmetic substrate and does not import generate.py. Alternate direct oracles include physical density rather than pure-state branch vectors, primitive mixed derivatives rather than flux product expansions, column-generator jets rather than row-generator jets, Newton divided differences rather than Lagrange weights, forward feasible-interval recursion rather than shifted global interval intersection. Six deliberate certificate corruptions (one per family) are rejected. The result tests six scoped semantic admission predicates; it is not a universal proof or an assertion of physical breakthrough.

## 1. Shared-nuisance affine observation (82000–84999)

Consider measured u=x+a e, v=y+b e with a,b>0 and bounded real latent values e∈E, x∈X, y∈Y. Condition on exact readings u,v. The complete feasible set, not just independently projected marginals, is the line

  (x,y,e)=(u−a e,v−b e,e)
  e∈E∩[(u−X_hi)/a,(u−X_lo)/a]∩[(v−Y_hi)/b,(v−Y_lo)/b].

Because the domain is a closed interval and the map is affine, this feasible interval is exact; its endpoints witness sharp coordinate bounds. In particular b x−a y=b u−a v is identified even when x or y separately remains uncertain. This is a joint shared-nuisance certificate rather than independent marginal interval propagation.

Valid cases independently reconstruct both endpoint states, exact readings, bounds and cancelled observable. Counterexamples produce two distinct feasible hidden states with identical readings but different x, and an independently chosen x-low/y-high pair whose inferred nuisance values differ. That pair incorrectly violates the exactly identified invariant if marginals are treated as independent. Refusals give individually compatible reading-conditioned nuisance intervals with disjoint common intersection. No confidence probabilities are inferred from deterministic bounds.

This gives an implementable sufficiency check for correlated calibration errors, uncertainty-aware exact representations and partial observations. General affine/interval feasibility would require its own exact LP or constraint certificate; the present closed-form theorem is for the declared single shared nuisance family.

## 2. Composed noisy quantum instruments and actual retained outcomes (85000–87999)

Fix physical Kraus noise operators P_k with Σ P_k†P_k=I, measurement instrument E_o with Σ E_o†E_o=I, and outcome-dependent unitary correction U_o. The conditioned (unnormalized) state is

  ρ_o = Σ_k U_o E_o P_k ρ P_k† E_o† U_o†.

The joint physical process is CP by explicit Kraus form; summing outcome branches is TP, since U_o†U_o=I and the two completeness identities hold. The branch probability is p_o=trρ_o and normalization ρ_o/p_o is admissible only when p_o>0. Losing the classical outcome changes which correction is determined by the actual realized event.

For nonorthogonal charts C_in and C_mid with G_in=C_in†C_in, G_mid=C_mid†C_mid, an inter-chart channel operator A_k=C_mid^(-1)P_k C_in obeys Σ A_k†G_mid A_k=G_in. The measurement and correction maps transform with matching source/target charts. Multiplying the complete ordered coordinate Kraus maps telescopes adjacent C C^(-1) pairs:

  K_{o,k}=C_in^(-1)U_o E_o P_k C_in.

Our exact noise is an amplitude-damping channel with rational Pythagorean a,b, measurement computational basis, correction X on measured outcome1, identity on outcome0. Recorded feedback resets the measured bit to ground: excited population zero. Forgetting the record and independently sampling the correction from the same marginal outcome distribution yields excited probability 2 p0 p1>0 for both probabilities nonzero. This is a concrete compositional semantic failure; correct marginal probabilities alone do not preserve correlations in instruments. Refusals use a ground input with exactly zero excited postselection probability. Independent checker reconstructs physical density and conditional maps and verifies all transformed channel operators and weighted completeness.

No hardware error rates, physical fault tolerance, QEC threshold or decoder speed claim follows. Explicit channels and rational simulated states only.

## 3. Composed moving-grid transport and boundary conservation (88000–90999)

For moving 1D chart X(u,t) with regular orientation-preserving J=∂_u X>0, physical conservation ∂_tρ+∂_x f=0 transforms via

  ρhat=J ρ(X,t),  fhat=f(X,t)−ρ(X,t) ∂_t X.

Then ∂_tρhat+∂_u fhat=J(∂_tρ+∂_x f)(X,t). The geometric-density derivative and mesh-velocity derivative cancel. For nested moving charts x=T(S(u,t),t), X_t=T_z S_t+T_t. Applying each stage's relative flux and transformed density in order exactly gives the direct composite formula. Omitting either chart velocity can break conservation even if each Jacobian itself is regular.

Our maps are two time-dependent affine-in-space charts with positive rational polynomial scales. Choose polynomial potential φ(x,t) and ρ=∂_xφ, f=−∂_tφ to ensure exact conservation. The independent primitive oracle verifies ρhat=∂_uφ(X,t) and fhat=−∂_tφ(X,t) by commuting mixed derivatives. The moving physical mass is M(t)=φ(X(1,t),t)−φ(X(0,t),t); exact integration of boundary relative flux satisfies M(1)−M(0)+∫[fhat(1,t)−fhat(0,t)]dt=0. Positive cases compare staged and direct complete polynomials and actual integrated boundary balance. Counterexamples omit inner mesh motion and exhibit nonzero exact continuity residual at a rational witness. Refusals give inner scale c(t)=t−p, zero Jacobian inside the declared time interval. No extrapolation to singular/multivalued paths, discontinuous fluxes, arbitrary moving meshes or approximate numerical quadrature is made.

This strengthens conservation under chart **composition**, not just a single static coordinate transformation.

## 4. Continuous-time Markov reward closure (91000–93999)

For finite row-generator Q (nonnegative off-diagonal entries, zero row sums) and observation partition indicator H, exact Markov aggregate dynamics for every hidden initial distribution exist iff QH=H Qbar. Necessity follows by comparing hidden point masses within each observation class; sufficiency follows from p'=pQ and pH. For expected accumulated reward z'=p r to also close with the same aggregate state, require r=H rbar. Then z'= (pH) rbar and the augmented differential dynamics preserve the declared observable. Conversely, if reward values differ for two hidden states in one class, equal observed initial states immediately yield different z'(0) even if aggregate Markov dynamics are exactly lumpable. A dynamics-only certificate is insufficient for a reward/observable transfer.

The generator builds valid lumpable rate matrices with independent within-class and across-destination rates, and class-constant rewards for the accepted cases. Five exact initial derivative orders are checked through the quotient, including accumulated reward derivatives. Independent checker propagates column indicator/reward observables by Q, rather than generator's repeated row-state propagation. Explicit counterexamples keep Q lumpable but make hidden rewards vary within a class; malformed negative off-diagonal generators refused. The finite derivative checks supplement the exact matrix identities; they do not prove global closure merely from matching a finite Taylor sample.

This criterion benefits model-based stochastic planning, policy transfer and simulation with declared observables. It does not assert arbitrary hidden dynamics are Markov or that a reward can be recovered solely from unlabeled trajectories.

## 5. Interval interpolation and derivative identification (94000–96999)

Given distinct nodes t0,t1,t2 and independent deterministic measurement intervals y_i∈[c_i−r_i,c_i+r_i], within the explicitly declared polynomial degree≤2 family the exact interpolant is p(t)=Σ L_i(t)y_i. At query q, independent affine forms for value and derivative have coefficient vectors w_i=L_i(q), d_i=L'_i(q). Each scalar sharp interval is Σ w_i c_i ± Σ|w_i|r_i and Σ d_i c_i ± Σ|d_i|r_i respectively. These scalar extrema are witnessed at box vertices. They do not assert that every pair in the product of those two intervals can occur simultaneously; both depend on the same measurement vector.

Positive cases compute exact scalar intervals at an extrapolation target and independently verify all eight measurement corners using Newton divided differences, not the Lagrange implementation. Counterexamples to unrestricted-law identification add a nonzero cubic multiple of ∏(t−t_i), preserving every measured sample exactly yet changing extrapolated value and derivative. Refusals repeat a node with disjoint measurement intervals, so no single-valued function satisfies the data. Exact domain/rank/degree assumptions are essential, and interval width is not probabilistic uncertainty.

This guards scientific equation discovery, finite-data extrapolation, uncertain derivative estimates and symbolic planner claims. It does not discover arbitrary true laws from finite data.

## 6. Conservative shared-interface feasibility under interval bounds (97000–99999)

On an oriented chain of n compartments, storage deltas d_i are known, interface flux impulses f_i bounded by closed intervals [L_i,U_i], and conservation requires f_i−f_{i+1}=d_i. Each shared interface is one variable, not separate independent values for two neighboring cells. Define cumulative D_i=Σ_{k<i}d_k, D_0=0. Then f_i=f_0−D_i, so full feasible set is exactly

  f_0 ∈ ⋂_i [L_i+D_i, U_i+D_i].

The intersection is necessary and sufficient, constructive endpoint witnesses give sharp bounds, and global telescoping gives f_0−f_n=Σ d_i. Independent checker executes forward feasible-current-edge interval recursion e_{i+1}=([e_i^lo−d_i,e_i^hi−d_i]∩[L_{i+1},U_{i+1}]) rather than recomputing global shifts only.

Counterexamples give translated interval chain each adjacent pair intersects, but total intersection empty. Each local cell can appear individually consistent while the global shared-flux ledger is impossible. Refusals identify an immediately incompatible local pair. This is exact feasibility for the declared chain model and exact storage deltas; general network cycles, uncertain deltas and nonlinear constitutive laws need their own joint feasibility certificate, not naive interval cancellation.

## Project transfer and caution

- AXIOM-GTC: uncertainty-aware tensor contraction constraints, metric-aware composition, exact aggregate/observable compression and moving-grid numerical kernels. No generic speedup, rank reduction or hardware advantage asserted.
- AXIOM-LOOP/hybrid model: retain outcome/dependency records, require declared-observable closure, and validate extrapolation guards. No new model training/inference/accuracy claim.
- SCIENTIA-X: exact interval-conditioned rewrite admissibility, typed domain constraints, observable/semantic composition and counterexample rejection.
- APEDP: conservative moving-boundary equation and boundary flux validation, uncertain derivative and PDE/measurement-identifiability guards.
- MAG-GRAV: generic joint conservation/uncertainty ledgers and coordinate-safe metrology only. No physical levitation, gravity control, thrust or propulsion evidence or design.

All claims concern scoped mathematics and verified representation constraints. Correcting a mathematical chart cannot create energy, physical quantum speedup, new physics, or valid extrapolation from insufficient data by itself.

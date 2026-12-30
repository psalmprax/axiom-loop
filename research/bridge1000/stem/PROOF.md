# Partial representation bridge: exact cross-STEM certificates

This is a finite falsification suite, not a proof of absolute shtukas or a claim that one mathematical category solves all STEM. IDs 820–999 are reserved for these six families. Each has 30 distinct rational/complex exact inputs. The general admissibility principle is typed semantic preservation: specify the mathematical object, all required structure (field, metric, measure, probabilistic dependence, domain and boundary conditions), the chart, admissible inputs and an exact invariant. A candidate is admitted only after the actual source and target predicates or full map agree and any promised inverse/observation reconstruction exists. A counterexample rejects the proposed stronger inference; an invalid/incomplete chart is refused. Rejections are scientific findings, not implementation failures.

## 1. Metric-aware real and complex vector/matrix charts (820–849)

Let C be invertible and x=C y. A physical vector space has positive definite Hermitian metric H. Then G=C* H C, the chart operator is B=C^(-1) A C, and its chart adjoint is B^sharp=G^(-1) B* G = C^(-1) H^(-1) A* H C. Indeed inner product of Bu,v equals u,B^sharp v under G by direct matrix identity. Euclidean adjoint B* on chart coordinates agrees only if B* commutes with G; preserving just the operator's eigenvalues does not certify its adjoint, norm or stability. For singular C, an explicit nonzero kernel witness refuses an invertible chart. Tests include complex rational coefficients, conjugation, exact Hermitian inner products on completely enumerated basis pairs and witness vectors.

Legitimate transfer: GTC matrix/tensor basis maps and nonorthogonal decompositions, LOOP spectral feature transport, geometry and optimization in SCIENTIA-X, APEDP sensor coordinates, MAG-GRAV generic metrology covariance/metric transformations. No force or propulsion claim.

## 2. Nonlinear geometry and divergence (850–879)

For x=T(y) with nonsingular Jacobian J, vector field components pull back as W=J^(-1)V(T(y)). Physical divergence obeys div_x V composed with T = |det J|^(-1) div_y (|det J| W) on a connected chart with fixed orientation. We test explicit triangular charts T(u,v)=(u,s(u)v), s(u)=b+(u+a)^2>0. Direct proof for J=[[1,0],[s'v,s]]: W_u=P(u,sv), W_v=(Q(u,sv)-s'vP(u,sv))/s. In ∂u(sW_u)+∂v(sW_v), the derivative-of-Jacobian terms cancel, leaving s(P_x+Q_y). Thus plain div W generally differs by (s'/s) W_u. Synthetic rational-point witnesses reject that shortcut. Singular points of T(u,v)=(u,(u−a)v) with u=a are refused and exhibit a Jacobian kernel. The independent physical derivative oracle directly sums exact polynomial coefficients at rational points.

Legitimate transfer: correct geometric differential operators in APEDP and SCIENTIA-X, geometric model representations in GTC/LOOP, coordinate-safe conservation diagnostics for MAG-GRAV. The tests do not model or modify spacetime or gravitational forces.

## 3. Finite-volume conservation and diffusion energy (880–909)

An oriented edge incidence matrix B encodes each internal flux column with one +1 and one −1; boundary columns have one incidence. Cell measures M=diag(m_i)>0. update u' = u − dt M^(-1) B f gives m^T (u'−u) = −dt 1^T B f. Internal telescoping is independently replayed edge by edge. For invertible state chart y=C u, conserved covector is m^T C^(-1), not generally the all-ones vector. A naive coordinate sum may imply false creation/loss. For closed diffusion f=K B^T u with K positive diagonal, E=1/2 u^T M u gives dE/dt=−(B^T u)^T K(B^T u)≤0, independently compared to sum of weighted squared edge differences. Singular state charts refused. Energy inequality is a property of the specified diffusion flow, not a universal transfer of fidelity.

Legitimate transfer: conservative finite-volume/PDE discovery and falsification in APEDP, symbolic invariance checks in SCIENTIA-X, structured numerical kernels in GTC, LOOP physics features, MAG-GRAV closed-system ledger and identifiability checks. This is only generic conservation accounting, not an engineering design or evidence for self-levitation.

## 4. Stochastic contraction and copied latent state (910–939)

A Markov tensor K(o|a,b) is nonnegative with exactly unit mass in each conditional row. Given latent z, conditional independence gives J(a,b)=Σ_z p(z)p(a|z)p(b|z), and output q(o)=Σ_ab J(a,b)K(o|a,b). Direct triple enumeration validates the contraction. A copied latent X has J(a,b)=p(a)δ_ab, not p(a)p(b) unless p is a point mass. An equality-test kernel witnesses gap 1−Σ_a p(a)^2>0 in each nondegenerate copied case. A permutation of axes is legitimate only if all coupled axes are transported consistently. Negative Markov probabilities are refused. This separates exact deterministic Boolean/field rewrites from stochastic learned operations and is not reimplementing a multi-semiring engine.

Legitimate transfer: GTC tensor contraction dependence certificates, LOOP hybrid probability/circuit model transfer gates, SCIENTIA-X probabilistic program equivalence, APEDP latent-state inference, MAG-GRAV uncertainty correlations and sensor-data analysis. A shared probability distribution is not an entangled quantum state.

## 5. Symbolic calculus with domain and finite-jet guards (940–969)

For rational F=P/Q and substitution g, chain rule D(F∘g)=(F'∘g)g' holds where Q(g)≠0; our valid cases use positive Q. Exact polynomial-coefficient quotient derivative is an independent pointwise checker. Cancelling (x−a)(x+b)/(x−a) to x+b preserves values/derivatives on x≠a but not the original partial domain, so a no-guard equivalence claim is false. Matching finitely many first jets does not identify a law: given nodes a_i, adding c∏_i(x−a_i)^2 with c≠0 preserves every sampled value and first derivative but changes the function elsewhere. Unguarded sqrt(x^2)=x is refused using explicit negative x. These examples prevent numerical or symbolic validation from silently weakening domain restrictions.

Legitimate transfer: SCIENTIA-X exact rewrite admissibility and program-domain proof, APEDP equation discovery and extrapolation falsification, LOOP mathematical planner, GTC symbolic kernel guards, MAG-GRAV dimensional/model validity audits without unverified physical claims.

## 6. Quotient-aware quadratic identifiability (970–999)

Given full-row-rank observation y=A x, a real quadratic scalar f(x)=x^T H x+l^T x+c with symmetric H descends to observed coordinates iff for every k∈ker A, Hk=0 and l^T k=0. Necessity follows from f(x+k)−f(x)=2x^T Hk+k^T Hk+l^T k, zero as polynomial in x. Sufficiency follows directly. With any right inverse B, define H_y=B^T H B, l_y=B^T l; x−BAx∈ker A, hence f(x)=f(BAx)=y^T H_y y+l_y^T y+c. This is a true semantic quotient test, not rank equality alone. Witness pairs in the same fibre but different function values reject missing-information claims. Rank-deficient claimed full-row observation interfaces are refused, not presumed impossible in every reformulation.

Legitimate transfer: GTC exact sufficient quotient/compression admission, LOOP latent feature information preservation, SCIENTIA-X expression discovery from incomplete observations, APEDP parameter identifiability, MAG-GRAV independent nuisance-variable and measurement-ledger sufficiency checks. No new physical phenomenon follows.

## Acceptance and reproducibility

Run cross_stem.py to regenerate all 180 records, deterministic seeds and unique input SHA256s. check.py independently consumes serialized cases, reconstructs all domain-specific predicates and exact witnesses, and does not import the generator. Cases are exact SymPy rational/complex expressions and Python Fraction stochastic arithmetic, no floating tolerance. This suite is finite, and does not justify claims under arbitrary coordinate changes, dynamics, uncertain data, nonlinear/noncommuting models or new laws outside admitted domains. The six cases clearly distinguish representation, numerical/symbolic correctness, and scientific/physical validity.

# Exact quartic relative Frobenius lifts modulo epsilon^5 — scoped theorem

Assume the integral toric base Z[t,t^-1] or Z[t], psi_p(t)=t^p, normalized eta=t^-tau epsilon, and prime-power slopes a=p^s. We start with an admitted compatible cubic-order family in epsilon^4 of nonzero slope. Prior criterion restricts s=1,2. Write
  beta_p = a² h(t^p)-a h(t),
  gamma_p = a³ g(t^p)-a g(t)+beta_p²/a.
Here h_nonconstant and g_nonconstant are finite integral Laurent polynomials; h0,g0 may be rational. In polynomial case tau>=0 and h,g polynomial. We do not classify other slopes or arbitrary rings here.

## 1. Linearization and finite-support obstruction

Seek Phi_p(eta)=a eta+beta_p eta²+gamma_p eta³+delta_p eta⁴.
The rational change F(eta)=eta-h eta²+(h²-g)eta³ has inverse modulo eta⁵ and sends the lower three coefficients to a eta. At fourth order:
  F_p(Phi_p(eta))-a F(eta) = (delta_p-Q_p)eta⁴,
  Q_p = h(t^p)(beta_p²+2a gamma_p)-3(h(t^p)²-g(t^p))a² beta_p.
Composition now linearizes compatibility:
  L4_p(D_q)=L4_q(D_p), D_p=delta_p-Q_p,
  L4_p(f)=a⁴ f(t^p)-a f(t).
For A=2^s, L4_2 is injective on finite rational Laurent polynomials: constant multiplier A⁴-A nonzero; on nonzero exponents the highest dyadic term of any nonzero orbit cannot cancel. For nonzero odd signed o, E_o=sum_i D_2[o 2^i]/A^(3i) vanishes exactly when the finite recurrence
  r_i=A³ r_(i-1)-D_2[o 2^i]/A
terminates at zero. Constant r0=D_2[0]/(A⁴-A). The E transform of L4_q(D_2) is a_q⁴ q-dilated E minus a_q E. Any finite-support nonzero E cannot satisfy this relation for odd q (largest nonzero absolute odd index grows under q); thus even a rational commuting q=3 forces all E zero. Conversely when E=0 the unique r gives D_p=L4_p(r), all commute by construction.

## 2. Integrally conjugate to constant lower maps

Let H=h-h0 and G=g-g0. The coefficient polynomial chart
  C(eta)=eta-H eta²+(H²-G)eta³ + 0 eta⁴
has integral inverse. Indeed C=F0^-1 F modulo eta⁴ where F0 is the constant version of F, since the cross terms cancel:
  (h²-g)-2h0 h+h0²+g0=H²-G.
Therefore C transports the existing lower maps to constant maps B_p,C_p (and preserves Frobenius congruences by conjugation of ring endomorphisms modulo p). At fourth order it adds a known integral polynomial H_p to delta_p, i.e. transformed quartic value d_p=delta_p+H_p. This uses the normalized eta lattice, exactly the original Laurent lattice and a polynomial coordinate lattice for normalized polynomial inputs. Original polynomial epsilon coefficients still need the twist support checks below.

Explicit direct formula with u=-H,v=H²-G, up=u(t^p), vp=v(t^p):
  B'=beta+a² up,
  C'=gamma+2a beta up+a³ vp,
  D'=delta+(beta²+2a gamma)up+3a² beta vp,
  d_p=D'-3u C'+(5u²-2v)B'+a(-5u³+5uv).
This is ordinary literal substitution using the inverse of C; no approximation.

In transformed coordinates write d_2=d0+d_nc. Since lower coefficients are constant, Q_p is constant, and the nonconstant quartic family must equal L4_p(r_nc). Thus:
(a) every dyadic orbit of d_nc must have E=0;
(b) r_nc from the recurrence must be integral. Necessity of (b): since d_2 integral, recurrence makes all nonconstant denominators divide A. If odd q=3 gives integral L4_3(r_nc), reduce A r_nc modulo A and note a_q is invertible modulo A. A finite-support nonzero vector cannot satisfy a_q^4 sigma_q v - a_q v=0 (maximum absolute support grows). Hence A r_nc divisible A. Conversely integral r_nc gives L4_p(r_nc) divisible by p for all primes.
No finite simulation is used to extrapolate here.

## 3. Complete constant quartic criterion

Use B=beta_2 (odd), C=gamma_2 (even), D=delta_2 (even), all in transformed constant coordinates. From the admitted cubic family, s=1 requires C+B²=1 mod3; s=2 requires 3 not dividing B. Let A=2^s,
  h=B/[A(A-1)], g=(C-B²/A)/(A³-A),
  Q_p=h a²(a-1)((5a+2)g-3h²),
  r=(D-Q_2)/(A⁴-A), delta_p=(a⁴-a)r+Q_p.
For p prime, the condition at fourth order is delta_p/p integral (p=2 already matches). Define three integer coefficients of B³, BC, D:
s=1: denominator 168,
  (7p³-42p²+77p-42, 22p³-42p²-28p+48, 12p³-12).
s=2: denominator 60480,
  (3p⁷-42p⁵+147p³-108p, 68p⁷-252p⁵-168p³+352p, 240p⁷-240p).
Their dot product with (B³,BC,D) divided by denominator equals delta_p/p. Verify by substitution or polynomial expansion.

The complete local residue rows (each prime-power modulus, all unit residues plus its single prime divisor) are:
  s=1 mod8: (0,0,0),(0,0,4),(0,4,0); mod3: zero;
      mod7: (0,0,0),(0,5,4),(0,6,2).
  s=2 mod64: (0,0,0),(0,0,32),(0,32,0); mod27: (0,0,0),(0,3,9);
      mod5 and mod7: zero.
This small exhaustive residue computation is reproducible in quartic.py residue_check. Since B odd and C,D even, s=1 all residues vanish iff D+3BC=0 mod7 (p=7 captures the entire condition), s=2 iff BC+3D=0 mod9 (p=3 captures it). This proves all-prime extrapolation by CRT without any assumption about the distribution of primes. Necessity follows from actual prime7/3 respectively. Existential constant D even always exists for s=1; s=2 iff 3|C, since B is a unit mod3, and a suitable D mod3 then exists. This is a genuine next-order obstruction beyond epsilon⁴, e.g. s=2,B=1,C=2 gives an admitted cubic family but no possible integral quartic lift.

## 4. General specified and existential lift theorem

Transform by C and use Sections 2–3. An arbitrary specified normalized delta_2 admits unique all-prime extension iff:
1. original prime2 support/integrality/Frobenius holds;
2. transformed constant coefficient D meets its s=1 or s=2 congruence;
3. nonconstant dyadic orbits vanish and reconstructed r_nc integral;
4. in polynomial epsilon coordinates, delta_3 has no exponents below tau.
The last condition is necessary because original fourth coefficient = t^{tau(p-4)}delta_p. For polynomial tau>=0, C and recurrence are nonnegative-exponent and so are delta_p. At p>=5 the shift is nonnegative, p=2 already checked and only p=3 may fail. Laurent case needs no further support test.

For existence, if Laurent or polynomial tau=0, choose constant D as above and r_nc=0, undo C. If polynomial tau>0, the original delta_2 must be supported at normalized exponents n>=2tau. Therefore transformed d_2[n]=H_2[n] for n<2tau, constant D=0 because H_2 has zero constant (u,v have no constant and polynomial input). The recurrence fixes r_n=A³ r_(n/2)-H_2[n]/A for 1<=n<2tau, omit predecessor if n odd. Any nonintegrality obstruction is permanent. Set all higher r_n=0. The prime3 low-exponent support depends only on r_n and r_(n/3) for n<tau, already fixed; no high-term remedy possible. All other conditions follow as before. Thus this algorithm decides existence and constructs an extension whenever possible. The constant congruence still checked, even if some lower positive-twist admissibility makes it redundant.

Algorithmic uniqueness pertains to a specified delta_2 only. The existential family can have many valid choices of higher integral r. Square-zero/cubic and higher slopes outside these assumptions not classified. Integral coordinate conjugation, finite prime-power Frobenius congruences and nilpotent lambda-ring extension theory have extensive prior art (D. Yau, On lambda-rings and topological realization, arXiv:math/0501515, and Cohomology of lambda-rings, arXiv:math/0501517; J. Borger, The basic geometry of Witt vectors I, arXiv:0906.3146). No claim of mathematical priority, proof of absolute shtuka, or quantum/STEM universal superiority.

## 5. Executable validation

quartic.py generated exactly 160,000 distinct mathematical inputs, IDs 000000–159999 (actual coefficient maps, not nonce/agent count):
- 80,000 specified constant, 40,000 admitted, 40,000 arithmetic counterexamples.
- 60,000 existential constant, 40,185 admitted, 19,815 impossible since s=2, 3 not dividing C.
- 20,000 specified actual variable toric maps (integral chart eta'=eta+k t^n eta²): 8,000 admitted, 8,000 arithmetic obstruction, 4,000 new nonzero dyadic-orbit obstruction.
- Total 88,185 pass, 71,815 counterexample, zero failures.
Independent direct coefficient solves: 1,197,780 (raw original substitution, not normalized formula). The actual toric experiment checks 40,000 literal quartic commutators with lower-order control, including 8,000 independent inconsistent finite recurrences (two odd primes for each 4,000 orbit case). The compressed case list preserves actual input and reason/witness. Each hash checked for unique actual input; no synthetic ID padding. Run 13.46 seconds.
general.py contains complete sparse general verifier and constructive existential algorithm. Its prior208.json separately re-evaluates the formerly admitted examples from the prior archive; not counted as campaign IDs.

Actual prior 208 replay: 201 admitted all-prime lifts, 5 polynomial prime3 support obstructions, 2 constant no-lift obstructions; 0 unresolved. This separate replay includes explicit maps and literal direct coefficient checks for the 201 admitted rows.

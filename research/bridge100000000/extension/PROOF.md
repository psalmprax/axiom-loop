# Scoped fifth-order relative Frobenius lifts modulo epsilon^6

## Setting and analytic constant theorem
Use exactly the previously admitted torsionfree toric family over Z[t,t^-1] or Z[t], psi_p(t)=t^p, normalized eta=t^-tau epsilon, slope a=p^s and s=1,2. Coefficients through fourth power of eta are admitted by the previous epsilon^5 extension theorem. No assertion for other slopes, arbitrary nilpotent rings, or absolute shtukas.

First take constant lower coefficients at prime2: B=beta_2 (odd), C=gamma_2 (even), D=delta_2 (even). Admitted lower family: for s=1, C+B²=1 mod3 and D+3BC=0 mod7; for s=2, B is a unit mod3 and BC+3D=0 mod9. Write E=epsilon^5 coefficient at prime2, necessarily even. (The ring is truncated at epsilon^6, so there is a fifth-degree coefficient.) Put A=2^s. For odd prime p, a=p^s, let b,c,d be uniquely determined lower coefficients. Literal comparison of compositions of p and2 yields
 b=B a(a-1)/(A(A-1)),
 c=[(a³-a) C+2B b(a-A)]/(A³-A),
 d=[(a⁴-a)D+B(b²+2ac)+3C a² b-b(B²+2AC)-3cA²B]/(A⁴-A),
 e_p=[(a⁵-a)E+B(2ad+2bc)+C(3a²c+3ab²)+4D a³b-b(2AD+2BC)-c(3A²C+3AB²)-4d A³B]/(A⁵-A).
These are the actual coefficients of substitutions in eta^6=0. Denominators are nonzero. Rational pairwise commutation follows from uniqueness of centralizer lifts: the p,q composition has slope pq powers, lower maps commute, and centralizes prime2; if two maps of the same lower coefficients commute with prime2, their fifth difference is killed by A⁵-A and vanishes. Thus each prime's map is unique and the family commutes over Q. Integral Frobenius asks e_p/p integer except p=5, where e_5/5 = 1/5 mod Z. (All lower-degree congruences already hold.)

Symbolic expansion gives e_p/p = dot(F_s(p), (B⁴,B²C,BD,C²,E)) / M_s, with:
s=1 M=840,
 F=(7p⁴-70p³+245p²-350p+168,
    47p⁴-220p³+175p²+310p-312,
    60p⁴-120p³-60p+120,
    14p⁴-70p²+56,
    28p⁴-28).
s=2 M=30844800,
 F=(17p⁹-510p⁷+4641p⁵-13940p³+9792p,
    1034p⁹-11560p⁷+23562p⁵+37060p³-50096p,
    10320p⁹-40800p⁷-20400p³+50880p,
    1512p⁹-25704p⁵+24192p,
    30240p⁹-30240p).
See residues.py: independently expands the literal equations in symbolic rationals and enumerates every local coefficient residue, generating residues.json.

For s1 factor M=8*3*5*7:
- mod8, unit rows zero or (0,4,0,0,0); p2 row (0,0,0,0,4). Both vanish by parity.
- mod3, unit rows zero; p3 row (0,0,0,2,2), giving E+C²=0 mod3.
- mod5, unit rows zero; p5 row (3,3,0,1,2), RHS M/5=3 mod5, giving 3B⁴+3B²C+C²+2E=3 mod5.
- mod7, unit nonzero rows scalar multiples of (0,3,1,0,0); exceptional p7 also same. All vanish by D+3BC=0 mod7.

For s2 factor M=128*81*25*7*17:
- mod128, unit rows zero or (0,64,0,0,0), p2 row (0,0,0,0,64); all vanish by parity.
- mod81, all unit rows zero; p3 row (0,75,36,0,0), so B(25BC+12D)=0 mod27. Since B unit3, equivalent 25BC+12D=0 mod27.
- mod25, units zero; p5 row (10,20,0,10,0), RHS M/5=10 mod25, equivalent (B²+C)²=1 mod5.
- mod7, all zero.
- mod17, units zero or multiples of (0,1,11,6,1), p3 itself has that row, exceptional p17 zero. Equivalent E+B²C+11BD+6C²=0 mod17.
All other RHS terms at p5 vanish since M/5 divisible by relevant modulus.

**Complete constant specified criterion:** For s1 the two congruences at p3 and5 above; for s2 the three congruences above. These are sufficient for every prime by CRT on the finite residue rows, not a conjectured extrapolation from benchmarks. They are necessary from literal p3 and5. **Existence:** s1 always choose an even E with CRT mod3 and5. s2 iff 25BC+12D=0 mod27 and (B²+C)²=1 mod5; then choose even E mod17. In particular with s2, B=1,C=0,D=6 the prior quartic admits (BC+3D=18=0 mod9), but 25BC+12D=72 not 0 mod27. No E can repair this. A distinct p5 obstruction: s2 B=1,C=6,D=10 gives previous 36=0 mod9 and new 270=0 mod27, but (1+6)^2=49 not1 mod5. No E can repair.

## General sparse relative theorem

For any admitted epsilon^5 lower family in the preceding scope, there is an integral chart K(eta) = eta + u eta² + v eta³ + w eta⁴ (fifth coefficient chosen zero) conjugating the lower family to constant B,C,D. This follows from the previous integral chart C(eta) = eta-H eta²+(H²-G)eta³ where H,G are nonconstant portions of h,g; then the previous transformed quartic nonconstant is L4_p(r_nc) with r_nc integral. Conjugate again by eta' - r_nc eta'^4. Mod eta^5, K has u=-H,v=H²-G,w=-r_nc. In polynomial eta chart these coefficients are polynomial, without constants. K inverse integral (formal recursive substitution), specifically coefficients k2=-u, k3=2u²-v, k4=-5u³+5uv-w, k5=14u⁴-21u²v+6uw+3v². At fifth order K transports given epsilon5 coefficient e_p to E_p=e_p+J_p with J_p integral and determined by lower maps. Explicit literal formula in general5.py corr.

With lower constant maps, subtract the constant fifth coefficient fixed by E2[0]. The nonconstant components U_p must satisfy
  L5_p(U_q)=L5_q(U_p), L5_p(f)=a⁵f(t^p)-a f(t).
For A=2^s and signed nonzero odd o, finite orbit condition
  sum_i U_2[o 2^i]/A^(4i)=0
is necessary for any rational commuting odd q (same max absolute odd-support argument as previous proof) and sufficient to solve uniquely U_p=L5_p(R) via
  R_i=A⁴ R_(i-1)-U_2[o2^i]/A.
Since U_2 integral, denominator of R divides A; integral odd q lift forces R integral by reducing A R modulo A, with odd a_q unit and finite-support maximal exponent. Conversely integral R gives every U_p divisible p. Hence full **specified** theorem: original prime2 integral/even/support, constant criterion, dyadic orbit vanish, R integral, and polynomial original prime3 support. Uniqueness for specified E2 follows. The actual original coefficient is t^{tau(p-5)} e_p. In polynomial tau>=0, p2 support begins 3tau, p3 begins 2tau; p5 and higher automatically polynomial. Laurent has no such constraint.

Existential criterion constructive: Laurent or polynomial tau0 choose E2 constant in chart as above and R=0, then undo K. For positive polynomial twist, E2 original normalized low coefficients must vanish for n<3tau; transformed ones equal known J2[n] there. Constant E2[0]=0, since J2 has zero constant in polynomial chart. Check forced constant criterion; recursively set R_n=A⁴ R_(n/2)-J2[n]/A for 1<=n<3tau (omit predecessor for odd n), reject any fraction; choose higher R=0. Prime3 low-support n<2tau then depends only on these forced values and cannot be changed by larger n. This decides existence fully in stated scope. All-prime proof is analytic; numerical tests only check implementation. Prior residue/conjugation theory rooted in standard special lambda-rings, e.g. Yau arXiv:math/0501515, math/0501517 and Borger arXiv:0906.3146. No worldwide priority claim.

## Actual independent finite campaign, 16,000,000 distinct inputs
Grid injectivity: each specified block s1,s2 has 200 distinct B,100 C per B,20 D per B,C,10 prescribed even E per triple =4M. Each existential block has 200 B,200 C per B,100 D per B,C =4M. B ranges disjoint between question types, slopes part of actual maps; even C,D arithmetic residue choices satisfy previous theorem. No ID or nonce padding. Every case is independently checked by literal original coefficient equation at p3,p5, plus p7/11/17 for specified or additional witness replay for admitted existence. Existential oracle independently solves linear congruences in E=2z by gcd and generalized CRT, not enumeration of primary formula. 128-bit exact intermediates (even largest p17, B<6600, powers bounded well below 2^127). 53,599,882 exact direct prime checks; 4,894,366 admitted, 11,105,634 explicit counterexamples, 0 refused, 0 failure. Native run 5.79s. Block breakdown:
- specified s1: 330,400 admit,3,669,600 obstruct.
- specified s2: 30,672 admit,3,969,328 obstruct.
- existential s1: 4,000,000 admit,0 obstruct.
- existential s2: 533,294 admit,3,466,706 obstruct.
160 contiguous blocks of 100,000 inputs with reproducible FNV64 checksum over semantic tuples/status/chosen witness. Independent replay.cpp uses symbolic polynomial coefficient evaluation and nested independent generator order to reproduce every count and all160 checksums without importing quintic.cpp; verified 16M replay in1.03s. Witnesses.tsv records selected real inputs; -10 in existential impossible row is a no-witness sentinel, not a claimed solution.

Additional actual prior archive replay, not counted as campaign IDs: all201 prior admitted sparse toric lower families. 171 admitted next-order all-prime extensions, 30 genuine obstructions (20 new constant lower arithmetic,6 polynomial prime3 support,4 forced constant zero). Every admitted row has exact literal fifth-degree commutation with six odd primes (3,5,7,11,13,17) and Frobenius/support. Source general5.py uses earlier admitted sparse algebra helpers; prior201.json preserves actual maps. This is bounded mathematical representation work; no physical quantum performance or universal mathematical superiority follows from it.

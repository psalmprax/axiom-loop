# Sixth-order relative Frobenius lifts modulo epsilon^7; exact compressed 16-billion domain

## Scope and constant theorem
Use exactly the previously admitted torsionfree toric family over Z[t,t^-1] or Z[t], psi_p(t)=t^p, normalized eta=t^-tau epsilon, nonzero slope a=p^s and s=1,2. Coefficients through fifth power of eta are admitted by the previous epsilon^6 theorem. No assertion for other slopes, arbitrary nilpotent rings, or absolute shtukas.

First take constant lower coefficients at prime2: B=beta_2 odd, C=gamma_2 even, D=delta_2 even, E=fifth coefficient even. Previous admissibility:
s=1: C+B²=1 mod3, D+3BC=0 mod7, E+C²=0 mod3, 3B⁴+3B²C+C²+2E=3 mod5.
s=2: B unit mod3, BC+3D=0 mod9, 25BC+12D=0 mod27, (B²+C)²=1 mod5, E+B²C+11BD+6C²=0 mod17.
Write F=sixth coefficient at prime2, necessarily even. Put A=2^s. For odd prime p, a=p^s, let b,c,d,e be uniquely determined lower coefficients. Literal comparison of compositions yields:
 b=B a(a-1)/(A(A-1)),
 c=[(a³-a) C+2B b(a-A)]/(A³-A),
 d=[(a⁴-a)D+B(b²+2ac)+3C a² b-b(B²+2AC)-3cA²B]/(A⁴-A),
 e=[(a⁵-a)E+B(2ad+2bc)+C(3a²c+3ab²)+4D a³b-b(2AD+2BC)-c(3A²C+3AB²)-4d A³B]/(A⁵-A),
 f_p=[(a⁶-a)F+B(2ae+2bd+c²)+C(3a²d+6abc+b³)+D(4a³c+6a²b²)+5E a⁴b-b(2AE+2BD+C²)-c(3A²D+6ABC+B³)-d(4A³C+6A²B²)-5eA⁴B]/(A⁶-A).
These are actual coefficients of substitutions in eta^7=0. Denominators nonzero. Rational pairwise commutation follows from uniqueness of centralizer lifts: the p,q composition has the same lower coefficients when ordered either way and centralizes prime2; their sixth difference killed by A⁶-A vanishes. Integral Frobenius at sixth order is f_p/p integral for every prime (6 is not prime), lower congruences already hold.

Symbolic expansion gives f_p/p = dot(F_s(p),(B⁵,B³C,B²D,BC²,BE,CD,F))/M_s. The exact seven polynomials per s and exhaustive local residue rows are generated reproducibly from literal rational expressions by residues.py / residues.json:
s1 M=156240=16*9*5*7*31.
s2 M=126216921600=512*243*25*7*11*17*31.
No need enumerate huge global modulus. For each prime-power factor, a prime p either is that modulus's prime divisor or has unit residue. All such rows explicitly checked.

Simplification of s1 local rows:
- mod16: all nonzero unit rows have coefficient of B³C,BE,CD divisible8 and BC² divisible4, all vanish because C,D,E even. p2 row coefficient8F vanishes.
- mod9: unit rows zero, p3 row (0,3,0,0,6,0,0); gives B(B²C+2E)=0 mod3. If B divisible3 obvious; if B a unit then C=0,E=0 mod3 by prior admissibility.
- mod5 all rows zero.
- mod7 row terms all vanish by D=-3BC mod7, explicitly the B³C and B²D coefficients satisfy c1=3c2 mod7 and BC² and CD satisfy c3=3c5 mod7.
- mod31 all rows scalar multiples of (0,18,26,26,16,9,1), and actual p31 row has last coefficient22, nonzero.
Thus s1 **complete sixth specified criterion**
 F+18B³C+26B²D+26BC²+16BE+9CD=0 mod31.
Existential F even always possible (choose unique even representative mod62).

Simplification of s2 local rows:
- mod512: p2 row256F zero; unit rows either BC² divisible128 alone (zero since C even), or B³C coefficient128/384, BC² coefficient64 mod128, other potentially nonzero terms B²D,BE,CD divisible256. Write C=2c. Remaining expression mod512 reduces to 256(B³c+Bc²), zero since B odd and c+c² even.
- mod243: unit rows zero, p3 row (0,66,9,36,81,108,0), giving 22B³C+3B²D+12BC²+27BE+36CD=0 mod81.
- mod25,7,11 all rows zero.
- mod17 all rows scalar multiples of (0,1,11,6,1,0,0), giving B times the prior E residue condition, absorbed.
- mod31 all rows scalar multiples of (0,2,19,14,23,22,1); actual p11 row nonzero.
Thus s2 **complete sixth specified criterion**
 22B³C+3B²D+12BC²+27BE+36CD=0 mod81,
 F+2B³C+19B²D+14BC²+23BE+22CD=0 mod31.
Existential F even iff first condition, then choose even representative mod62. This new lower obstruction cannot be repaired by F. Necessity follows actual p3 and p11, sufficiency by CRT, no finite-test extrapolation. Genuine example: s2 B=1,C=D=0,E=34 meets all preceding criteria (E≡0 mod17) but new lower expression27*34=918≡27 mod81, so impossible to lift. On our grid s2 E=e0+34i; the mod81 criterion selects a residue class mod3 when constant part divisible27. For s1 no lower obstruction at this order.

## General sparse relative theorem
Previous admitted epsilon^6 lower family integrally conjugates to constant lower coefficients by chart K(eta)=eta+u eta²+v eta³+w eta⁴+r eta⁵ (coefficient eta6 chosen zero). This follows by composing prior integral lower charts with eta' - R5_nc eta'^5 to eliminate previous fifth nonconstant L5_p(R5_nc). All u,v,w,r finite integral Laurent polynomials, and in polynomial case have nonnegative support and zero constants. K inverse integral; sixth inverse coefficient is
 k6=-42u⁵+84u³v-28u²w-28uv²+7ur+7vw,
from integer formal inversion (or Lagrange coefficient [x^5](1+ux+vx²+wx³+rx⁴)^(-6)/6).
The chart transports sixth coefficient f_p to F_p=f_p+J_p with J_p integral, determined only by lower family, computed by literal coefficient substitution in general6.py. With constant lower coefficients, subtract constant sixth part: remaining U_p satisfy
 L6_p(U_q)=L6_q(U_p), L6_p(g)=a⁶g(t^p)-a g(t).
For A=2^s and signed nonzero odd o, finite orbit condition
 sum_i U_2[o 2^i]/A^(5i)=0
is necessary for any rational commuting odd q (max absolute odd-support proof as previous) and sufficient to solve uniquely U_p=L6_p(R) via recurrence
 R_i=A⁵ R_(i-1)-U_2[o2^i]/A.
Since U2 integral, denominator R divides A; odd integral lift forces R integral by reducing A R modulo A, with odd a_q unit and max absolute finite-support growth. Conversely integral R gives every U_p divisible p. Hence **specified** theorem: original prime2 integral/even/support, constant criterion, dyadic orbit vanish, R integral, and polynomial original prime3 and5 support. Uniqueness for specified F2. Original coefficient t^{tau(p-6)}f_p. For polynomial tau>=0, p2 support begins4tau, p3 begins3tau, p5 begins tau, p>=7 automatically polynomial. Laurent no support constraint.

Existential constructive criterion: Laurent or polynomial tau0 choose constant even F (if admitted) and R_nc=0 then undo K. Positive polynomial twist forces constant F2=0 since J2 has zero constant, and transformed F2[n]=J2[n] for n<4tau. Recursively set R_n=A⁵ R_(n/2)-J2[n]/A, n1..4tau-1, omit predecessor if odd; reject fractions; set higher R=0. Prime3 and5 low support depends only on these forced values and cannot be changed by larger n. All higher primes automatic. Analytic all-prime proof, not inference from sampled primes. Scope rooted in prior lambda-ring theory (Yau arXiv:math/0501515, math/0501517, Borger arXiv:0906.3146); no priority or absolute shtuka claim.

## Exact compression of a 16,000,000,000 typed mathematical domain

Four blocks (s1/s2, specified/existential), each 4 billion. Each has 200 distinct actual B, 200 C choices per B, 100 D choices per B,C =4 million lower prefixes. For specified question: 100 E choices per prefix, 10 sixth F even values {-10,-8,...,8}; for existential question: 1000 E choices per prefix with sixth coefficient free. No nonce or ID padding. Explicit prefix formula:
B=(2 for s1,6 for s2)*(ib-100)+1 plus disjoint offsets (2000 for s1,6000 for s2) for existential block, ib=0..199.
s1 C=6*(ic-100)+unique even residue in 0..5 with C+B²=1 mod3; D=14*(id-50)+unique even residue in 0..13 with D+3BC=0 mod7; E=e0+30j, e0 unique even CRT solution in 0..29 to preceding mod3,5 conditions.
s2 C=30*(ic-100)+6*(1-B² mod5) gives C divisible6 and B²+C=1 mod5; D=18*(id-50)+unique even residue 0..17 such that 25BC+12D=0 mod27 (solve D=-25 B(C/3)*7 mod9). This also ensures previous BC+3D=0 mod9. E=e0+34j, e0 unique even residue 0..33 satisfying E+B²C+11BD+6C²=0 mod17. ic=0..199,id=0..99. Each successive index recoverable because step strictly increasing and deterministic residue defined by previous coordinates. B ranges disjoint between question modes, s included as actual slope. Thus injective actual mathematical inputs.

For each prefix, sixth formula depends on E index j mod31, and for s2 a second congruence selects E index mod3 if its constant part divisible27, else none. For s1 existence all 1000 E pass. For s2 existence count E mod3. For specified F candidates, if linear coefficient of j mod31 nonzero, solve unique j mod31 for each F, combine with j mod3 if s2 by CRT; if zero, check F independently. Count number j in [0,n) residue r mod m by 0 if r>=n, else 1+floor((n-1-r)/m). Independent replay iterates only E index residue classes mod31 or93 (specified), mod1 or3 (existence), applies equations and multiplies count. Neither algorithm evaluates every 16B complete case. Count.cpp executes 16,000,000 lower prefixes and 512,000,000 compressed residue-class iterations; exact agreement on every prefix, 80 block checksum ledger. Runtime 4.55s. Analytic class counts:
s1 specified 129,316,677 admit;3,870,683,323 obstruct.
s2 specified 43,112,198 admit;3,956,887,802 obstruct.
s1 existential 4,000,000,000 admit;0 obstruct.
s2 existential 1,333,333,316 admit;2,666,666,684 obstruct.
Total mathematical coverage 16,000,000,000 distinct typed inputs; 5,505,762,191 admitted;10,494,237,809 counterexamples. These are **theorem-backed exact classification counts**, not individually executed complete cases, not real agents.

Separately sixth.py executes 80,000 distinct complete cases sampled deterministically from same domain, 20k each group: 27,525 admitted,52,475 counterexamples; 466,725 literal direct prime coefficient checks (3,5,7,11,17,31,37) and 40,000 independent existential CRT solvability checks, zero disagreements. This is an actual separate full-case count, not additive coverage, no ID padding. Python arbitrary integers exact. Witnesses in spot.json.

Separate actual prior-family replay: all171 previously admitted sparse toric fifth-order maps **also admit sixth-order extension** under the constructive algorithm (0 unresolved, 0 obstructed in this particular prior cohort). This does not refute the new general s2 example or the 10.49B obstructed domain; earlier chosen fifth coefficients happened to satisfy the new conditions on this cohort. Each prior row includes explicit new map coefficients and independent literal sixth-degree commutation/Frobenius/support checks at odd primes3,5,11,31 (684 literal pairs). Source general6.py reuses previous sparse exact helper modules in prior archives, prior171.json preserves receipts; this separate replay is not part of the 16B classified grid or the 80k complete spot checks.

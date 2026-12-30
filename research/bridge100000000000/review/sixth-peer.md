# Independent ε⁷ sixth-degree toric theorem and analytical-domain referee

Separate peer review; no additional counted domain IDs. Reviewed extension/PROOF.md, count.cpp, residues.py, general6.py and the prior171 actual map receipts. **No correction required within the theorem's stated positive p^s slope family with admitted lower maps.**

## Independent rational residue/correspondence check

Used generic truncated one-variable polynomial multiplication and literal composition over Python Fraction. At k=2…6 solve coefficient n_k of candidate odd map from its commutator with supplied prime2 map, using factor A^k−A. This reproduces the sixth-degree constant equation without importing the extension formulas. Each coefficient of degree k is polynomial in odd slope a of degree at most k by induction (composition coefficient terms preserve weighted degree), and has zero constant in a. Hence f_p/p degree at most 6s−1. By weighted homogeneity in B,C,D,E,F, the only possible monomials are B⁵,B³C,B²D,BC²,BE,CD,F. For each s, independently evaluated rational composition on seven suitable coefficient basis points at p=1…6s, interpolated these seven p-polynomials, and matched every symbolic coefficient polynomial in residues.json exactly.

Then independently enumerated all unit residues plus their exceptional prime divisor at every local prime-power modulus. All rows match. Key simplifications:
- s1 mod9 p3 row (0,3,0,0,6,0,0) vanishes by prior C,E congruences (if B unit3, C=E=0 mod3; otherwise B divisible3). mod16 rows vanish by parity; mod7 rows proportional to previous D+3BC condition; mod5 zero.
- s1 mod31 all rows proportional to (0,18,26,26,16,9,1), and the actual p31 row (0,24,14,14,11,12,22) has nonzero last entry. Thus exact iff the stated linear F residue mod31 vanishes, and even F always exists.
- s2 mod512 nonzero mixed rows have B³C coefficient128/384, BC² coefficient64 modulo128, and B²D,BE,CD coefficients divisible256. With C=2c and B odd the first pair sums to 256(B³c+Bc²)=0 mod512; others vanish by parity. Pure BC² and p2 rows also vanish.
- s2 mod243 p3 row (0,66,9,36,81,108,0), giving 22B³C+3B²D+12BC²+27BE+36CD=0 mod81. mod17 vanishes by previous lower E residue times B. mod25,7,11 all zero.
- s2 mod31 all rows proportional to (0,2,19,14,23,22,1), actual p11 row has nonzero proportionality; p31 exceptional row zero. Thus both stated congruences necessary and sufficient.
No prime-distribution assumption: every prime is a unit or the single exceptional prime for each local factor. CRT gives all-prime sufficiency. Independently verified s2 lower-obstruction B=1,C=D=0,E=34 via literal composition for every even F in 0…60; at F=0 gives f3/3=31871/93. Mod81 expression independent of F proves no larger F repairs it. Sixth coefficient has congruence zero modulo every prime (6 not prime). No error.

## General toric criterion

Integrally conjugate previously admitted fifth-order maps by composing the earlier chart with η'−R5_nc η'^5 (choose sixth-degree chart coefficient zero), preserving actual lower maps as constants. The claimed inverse coefficient k6 equals [x^5](1+ux+vx²+wx³+rx⁴)^−6/6 by Lagrange inversion: −42u⁵+84u³v−28u²w−28uv²+7ur+7vw. Correct. Chart action C_p∘Ψ_p∘C^−1 respects semilinear base action; integer chart yields integral additive sixth-degree shift and preserves normalized Frobenius congruence. Once lower maps constant, nonconstant sixth coefficients satisfy K_pU_q=K_qU_p, K_p=a⁶S_p−a, and finite dyadic image recurrence R_i=A⁵R_(i−1)−U2_i/A; exact terminal-zero condition is weighted orbit sum with A^(−5i). Odd q preserves dyadic index, dilates odd labels, so nonzero finite defect cannot satisfy induced relation. Reconstructed denominators divide A; odd integral map forces integrality by reducing AR modulo A, with finite maximal support contradiction. No finite-prime extrapolation.

Original coefficient shift t^{τ(p−6)} requires polynomial support ≥4τ at p2, ≥3τ at p3, ≥τ at p5; higher primes automatic. Positive twist fixes lower R coordinates and constant F0=0, so no high-coordinate remedy of p3/p5 support. Laurent/τ0 existential algorithm with R_nc=0 is valid. Scope excludes all-zero/mixed slopes and non-split, torsion, arbitrary nonreduced structures.

## Analytical 16B domain injective classification and independent counting

Each of four actual mathematical input blocks has 200 B choices ×200 C choices×100 D choices=4 million lower prefixes, times (100 distinct E ×10 distinct F) for specified or (1000 E × one existential question) =4 billion. C,D progressions have strictly increasing indices and unique residues determined by previous coordinates; B ranges for specified/existential disjoint and slopes part of input, so parameter tuple recoverable and no nonce. Checked lower admissibility: s2 C multiple6 and B²+C=1 mod5; D solving 25BC+12D≡0 mod27 also gives prior BC+3D≡0 mod9 because C multiple3. E even CRT residues unique.

Independent NumPy count implementation: for each K,C0 mod31 precompute a table enumerating all 100 j values directly and bucket counts by j mod3 if the required residue of F lies in the actual ten-element allowed set. For each B value reconstruct all 200×100 C,D prefixes, determine E0 independently (s1 by scanning all 15 even values, s2 direct residue), apply direct lower mod81 test at j=0,1,2 rather than inversion/CRT formula. Count matching entries by lookup. This is separate from count.cpp's inverse-CRT formula and residue loop. Executed all 16M prefixes in vectorized compressed arithmetic; independently matched all class counts:
- s1 specified 129,316,677 admitted;
- s2 specified 43,112,198 admitted;
- s1 existential 4,000,000,000 admitted;
- s2 existential 1,333,333,316 admitted.
Total 5,505,762,191 admitted;10,494,237,809 counterexamples. Correct 16,000,000,000 analytically classified, not 16B separately run. Source's 512M compressed residue-class iteration count follows 4M×(31+93+1+3). The separate 80k individual spot evidence is not additive coverage.

## Prior171 independent literal tests

Used existing archived prior208/209/201 actual map coefficients, recovering h independently from recorded β2 by exact dyadic recurrence and archived g. Reconstructed actual β_p,γ_p for each prior case and compared the full sixth-degree coefficient of normalized toric compositions via generic truncated sparse Laurent polynomial multiplication. Checked primes 3,5,11 (the two polynomial support primes and s2 mod31 prime) on **all171 previous admitted families**, i.e. 513 full literal commutators, zero discrepancies. Verified all171 prime2 sixth coefficient integral/even/support, and all 513 odd sixth coefficients integral/modp/polynomial support. New archive's additional p31 map checks were not independently rerun here; p31 constant congruence was independently verified above. No prior-obstruction claim is required because all171 satisfy this scoped next-order family. This does not imply general lift existence; the explicit constant mod81 counterexample remains valid.

No worldwide priority, arbitrary λ-rings, full absolute shtukas or physical/quantum performance claim. The analytic domain, compressed prefix iteration, finite complete-case spot checks and prior-family replay are distinct forms of evidence.

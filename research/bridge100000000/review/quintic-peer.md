# Independent fifth-degree (ε⁶) toric theorem review

Separate peer review, **not counted among 100-million campaign IDs**. Reviewed extension/PROOF.md, quintic.cpp, residues.py, and general5.py. Verdict: specified and existential criteria sound in the stated split toric, positive p^s slope family with previously admitted lower coefficients. No mathematical correction required.

## Literal constant coefficient / residue check

For maps m=Ψ₂=(A,B,C,D,E) and n=Ψ_p=(a,b,c,d,e) (coefficients of η¹,…,η⁵), independently implemented generic truncated polynomial series multiplication and composition over Python Fraction. Set each next unknown coefficient of n to zero, compute commutator coefficient, and solve its linear equation via nonzero factor A^k−A. This reproduces the literal fifth-degree equation in the proof without importing the extension formulas. Pairwise rational commutation follows by centralizer uniqueness: compositions both commute with prime2 and agree in slope and previous coefficients, so their fifth-degree difference is killed by A⁵−A.

For M1=840,M2=30844800 independently reconstructed coefficient vector of (B⁴,B²C,BD,C²,E) by five basis evaluations of the rational fifth coefficient divided by p. Enumerated all unit residues plus their exceptional prime divisor for each prime-power modulus, using generic composition:
- s1 mod8: units (0,0,0,0,0),(0,4,0,0,0); p2 (0,0,0,0,4).
- mod3: units zero; p3 (0,0,0,2,2).
- mod5: units zero; p5 (3,3,0,1,2).
- mod7: units zero and (0,2,3,0,0),(0,4,6,0,0),(0,5,4,0,0); p7 (0,3,1,0,0).
- s2 mod128: units zero or (0,64,0,0,0); p2 (0,0,0,0,64).
- mod81: units zero; p3 (0,75,36,0,0).
- mod25: units zero; p5 (10,20,0,10,0).
- mod7: all zero.
- mod17: units zero or scalar multiples of (0,1,11,6,1), and p17 zero.

All agree with the source proof. Parity and previous quartic conditions remove the redundant rows. At p5, RHS of numerator congruence is M/5 (not zero), correctly handled. Consequently s1 iff E+C²≡0 mod3 and 3B⁴+3B²C+C²+2E≡3 mod5. s2 iff 25BC+12D≡0 mod27, (B²+C)²≡1 mod5, E+B²C+11BD+6C²≡0 mod17. The last condition is enforced by actual p3 row (in addition to mod81). These restrictions imply every prime's congruence by CRT, not finite numerical prime extrapolation. For existential s1, even E always solvable; s2 iff first two restrictions (then even E solvable mod17).

Independently checked cited obstruction examples s2 (B,C,D)=(1,0,6) and (1,6,10), every even E in 0…508, via direct literal composition solve. First fails p3 (E=0 gives e₃/3=1126/51); second fails p5 (E=0 gives e₅/5=772328/85). The algebraic restrictions prove no arbitrary E can repair either.

## General toric chart / finite support

Prior admitted fourth-degree variable lower coefficients are transformed integrally to constants by C=η+uη²+vη³ then η'−r_nc η'^4. Their composition has quartic coefficient w=−r_nc; choosing fifth coefficient zero is valid and does not affect lower coefficients. Integral inverse coefficients −u,2u²−v,−5u³+5uv−w,14u⁴−21u²v+6uw+3v² agree with literal substitution. The chart transports fifth-degree coefficient e_p to E_p=e_p+J_p with J_p integral, preserves correct normalized Frobenius congruence (base substitution respected), and in polynomial setting J_p has no constant. The remaining nonconstant fifth coefficient U_p obeys K_p U_q=K_q U_p, K_p=a⁵S_p−a, because all lower coefficients are constant. The exact dyadic image condition uses weights A^(−4i); recurrence R_i=A⁴R_(i−1)−U₂,i/A terminates exactly when the weighted orbit sum vanishes. Odd q preserves dyadic index, shifts odd labels by q, hence forces any finite nonzero orbit obstruction to survive by extreme absolute label. Denominator of reconstructed R divides A; odd prime integrality forces R integral modulo A by same finite support argument. This is a genuine all-prime/lattice criterion, not numerical inference.

Original ε-coordinate fifth coefficient is t^{τ(p−5)}e_p; positive polynomial twist requires normalized supports at ≥3τ for p2 and ≥2τ for p3, with p≥5 automatic. Forced low R entries from p2 equality determine all lower p3 support contributions (larger R index cannot influence smaller index under positive dilations), so existential algorithm complete. For Laurent or τ=0 setting choose valid constant E and R=0 then undo chart. For positive polynomial τ, E0 must be zero; low recurrence checks and p3 support are necessary/sufficient. No arbitrary nonreduced or zero-slope claim follows (a=0 would invalidate the division and centralizer arguments).

## Independent prior201 replay

Using prior archived h,g and actual quartic maps, reconstructed normalized lower maps from Laurent arithmetic and independently implemented generic *six-term* sparse polynomial compositions. Without importing extension5 code, verified one actual prime3 full fifth-degree commutator and all prime3 fifth support/integrality for each of the 171 admitted prior cases. All pass.

Independently verified every one of the 30 prior obstructions:
- 20 rejected constant lower arithmetic: reconstruct integral C and its inverse by recursive literal substitution, solve sparse dyadic r and then K; transformed B,C,D agree exactly with receipts and fail s2 new constant restriction.
- four positive-twist forced E0=0: same literal chart confirms constants and the relevant constant congruence fails at zero. Prior IDs183,234,246,306.
- six polynomial low-support obstructions verified directly in original normalized η, without chart formulas: set fifth coefficients zero, compare full literal p2,p3 commutator. For exponent n<2τ, K₂e₃ and K₃e₂ are necessarily zero due to required supports ≥2τ and ≥3τ. The following nonzero forbidden-position residuals prove no high-coefficient remedy:
  * ID18, τ4, exponent4: 1213456374.
  * ID210, τ3, exponent4: −268334559108.
  * ID231, τ5, exponent8: 392518350.
  * ID252, τ6, exponent6: −56984575068.
  * ID288, τ5, exponent6: 561642611880.
  * ID294, τ6, exponent8: −109740180060.

All prior171/201 conclusions confirmed. Scope remains split toric nonzero prime-power slopes with admitted previous family, and all-prime proof rests on exact residue enumeration plus finite-support algebra. No claim is made for all-zero/mixed slopes, arbitrary higher nilpotent rings, worldwide priority or full absolute shtukas.

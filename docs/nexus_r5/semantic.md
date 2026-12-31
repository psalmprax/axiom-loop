# R5: exact rational-domain proofs and constructive off-grid witnesses

R4's guarded partial rational normal form uses the reduced fraction N/D and
squarefree nonzero guard G. R5 preserves its complete certificate and only
removes additional guard factors when one of three independent proofs passes.

1. **Sturm certificate.** For a squarefree univariate factor f, produce exact
   rational sequence f,f',-rem(f,f'),... ending in a nonzero constant. The
   implementation uses Fraction long division; an independent SymPy replay
   checks every recurrence, degree decrease and signs at ±infinity. Equal sign
   variation counts certify no real roots, so in particular no rational roots.
   This extends R4's bounded rational-root enumeration without assuming numerical
   positivity.
2. **Modular rational-root obstruction.** Primitive integer coefficients and
   a prime p not dividing the leading coefficient certify nonvanishing if all
   p residue evaluations are nonzero. A reduced rational root a/b with
   b≡0 mod p would make the leading coefficient vanish modulo p, impossible;
   otherwise a/b maps to a forbidden root mod p. Producer uses modular Horner;
   verifier reconstructs primitive coefficients and checks residues separately.
3. **Monomial-square positivity.** A positive diagonal even-monomial remainder
   and weighted squares (m_a±m_b)^2 form an exact sum-of-squares certificate.
   Positive weights and a strictly positive constant suffice. The generator
   allocates cross coefficients using existing diagonal capacity; verifier
   expands every square and checks exact polynomial equality.

R5 also proves *differences* when R4's finite sample missed an exact rational
counterexample. For unequal rational values, it builds the product of both
nonzero guards and the numerator cross-difference. A nonzero polynomial has a
nonzero specialization at one of d+1 integer points per variable (degree d);
constructive sequential specialization finds an explicit witness without
exhaustively searching the Cartesian grid. For unequal domains it solves
bounded rational fibers of unmatched guard factors, including affine poles
outside R4's sample grid. Both mechanisms must finish with original literal
AST evaluation showing unequal value or definedness. They are not inference
from numerical samples.

No additional guard pruning or off-grid reasoning is used for symbolic domains
or opaque textual assumptions. A proof failure is unresolved; no claim of
decision procedure for all rational-point domains or multivariate nonnegativity.
Resource limits: existing R4 polynomial and AST guard bounds, Sturm rational
coefficient budget 8192 bits, primes ≤97, bounded witness polynomial degree
≤96 and 4096 terms, ≤256 exact rational fiber probes. Monomial-square search
is a sufficient condition and incomplete.

Positive R5 comparison independently replays the entire R4 certificate and
every newly proposed nonvanishing proof. The locked structural holdout also
uses actual pinned SCIENTIA-X polynomial cross-multiplication verifier. The
fixture is intentionally targeted at R4 refusals, not an unbiased global
accuracy estimate. Original R4 fixture refusals are separately replayed.

Locked fresh fixture: raw SHA256
`fa019e282c2ded70af2959aa2a040d8bf0dd5eb92c60e15e1f5de10e6b12bff6`
(158 cases). No optimization or implementation-dependent result used to
generate fixture expected verdicts.

Entry points:
- `semantic_r5.compare(left,right)`
- `semantic_r5.certify(problem)` and `verify_certificate(problem,cert)`
- `semantic_r5.run_study(repos)`, with pinned companion paths and
  `study_output` directory for individual canonical evidence files.

## Measured results

| Locked fresh panel | R4 | R5 |
|---|---:|---:|
| Exact equivalent | 1 | 73 |
| Exact witnessed difference | 12 | 60 |
| Unresolved/refused | 145 | 25 |

All 158 expected verdicts matched. 120 R4 refusals resolved. 314 independently
replayed primary certificates; 13,044 exact literal checks; 246 tamper
rejections. New nonvanishing certificates: 18 Sturm, 36 modular, 18
monomial-square. New witnesses: 30 exact rational fiber roots, 18 constructive
nonzero polynomial specializations.

All 40 original R4 unresolved fixtures were separately replayed: 12 off-grid
poles newly proved distinct using exact rational witnesses; 28 still safely
refused (symbolic domain, opaque assumptions, invalid predicates). All 8 R5,
9 R4 and 8 R3 semantic unittest tests passed.

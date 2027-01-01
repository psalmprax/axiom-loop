# R4 rational-domain entailment and exact nonvanishing

R3 retained all possible denominator singularities and correctly declined to
assume that a nonconstant denominator is nonzero. R4 resolves a subset with
explicit proof certificates, without treating numerical samples as proofs.

For a rational expression, the guarded normal form is the reduced quotient
(N/D) and squarefree monic polynomial (G); the partial function is defined
exactly on rational points where (G\ne0). R4 factors (G) over Q and discards a
factor only when one of the following independent certificates verifies:

* **Positive even monomials:** a strictly positive constant and positive
  coefficients on monomials whose exponents are all even.
* **Positive quadratic:** exact identity
  (f = c + \sum_i w_i(\ell_i(x)+a_i)^2), with (c>0, w_i>0). The producer uses
  exact Schur/complete-square elimination. The verifier expands the claimed
  identities separately and checks the signs.
* **Rational-root theorem:** for a univariate primitive integer polynomial
  whose leading and constant coefficients are nonzero, every rational root
  (a/b) in lowest terms has (a\mid c_0) and (b\mid c_n). The bounded proof
  enumerates all signed divisor pairs, then checks each exactly. The verifier
  independently rebuilds primitive coefficients and evaluates the homogeneous
  integer polynomial, rather than trusting the generator's Fraction/Horner
  test.

Thus ((x^2-2)/(x^2-2)=1) on Q, but not on an unrestricted symbolic/complex
domain. R4 **never prunes nonconstant guards on symbolic inputs**. A polynomial
with a rational root remains a guard, even when cancellation makes the quotient
constant. A new optional `inputs.nonzero_domain` list (up to 8 supported
polynomial ASTs) has explicit conjunction semantics; it is combined with
denominator guards. For example, `x/x` and 1 with domain predicate (x^2\ne0)
denote the same partial function. Opaque R1 constraint text is not interpreted.

Positive R4 comparisons replay the certificate independently before admitting
equivalence: R3 replays raw AST quotient/guard; explicit predicates replay as
exact polynomial forms; guard union is reconstructed independently using
multivariate derivatives and GCD, and every dropped factor's nonvanishing proof
is verified. The disclosed study additionally executes the pinned SCIENTIA-X
cross-multiplication verifier; independent certificate replay does not rely on
the canonicalizer's status. Distinct forms without a witnessed exact difference
remain unresolved, even if an off-grid pole is suspected. Invalid or zero domain
predicates refuse rather than claim equivalence on an empty set.

## Frozen structural holdout
Commitment to uncompressed 220-case fixture:
`2db40ca45866def3ca92ecdeacc667666ae3509f013129f854c101ace3c29483`.
Fixture generation depends only on frozen seed and mathematical constructions,
not on R3 or R4 outcomes.

| Metric | R3 | R4 |
|---|---:|---:|
| Exact equivalent | 0 | 120 |
| Exact witnessed difference | 36 | 60 |
| Unresolved/refused | 184 | 40 |

All 220 expected verdicts matched. 144 R3 refusals now resolved: 120 exact
equivalences and 24 exact differences. This panel deliberately targets R3's
known domain limitation; it is not an unbiased measure of overall semantic
matcher accuracy. 432 independently replayed primary certificates; 5,472
literal evaluations; 384 tampered certificates rejected. Nonvanishing
certificates: 25 positive-even, 28 positive-quadratic, 72 rational-root theorem.
9 new and 8 predecessor unit tests passed.

Bounds: prior R3 polynomial/AST budgets, at most eight explicit predicates,
rational-root primitive coefficient magnitude at most 2^20, no more than 4096
signed divisor pairs. General multivariate rational-point domain equality,
arbitrary inequalities, transcendental functions and opaque textual assumptions
remain unresolved. Synthetic APEDP/SCIENTIA source envelopes label fixtures;
SCIENTIA is actually executed, APEDP is not a rational-domain verifier here.

Entry points:
- `axiom_loop.nexus.semantic_r4.compare(left,right)`
- `certify(problem)` and `verify_certificate(problem,cert)`
- `run_study(repos)` with locked companion paths and `study_output` directory.

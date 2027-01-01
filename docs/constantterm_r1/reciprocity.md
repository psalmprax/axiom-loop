# Constantterm-gln: bounded two-way reciprocity and finite image

Challenge: supplied `Challenge.lean`, commit prefix `2e2c0bfdd88e`, exact SHA256
`7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d`.

This increment does **not** solve any of the five unrestricted `Results.*`
conjunctions. The challenge declarations end in `sorry`. The precise source
line ranges and statement hashes are in the receipt. The source was inspected,
not executed or submitted to Lean.

## Mathematical construction

For a fixed cyclotomic field over Q of conductor dividing m, identify its
explicit finite quotient with the unit group U=(Z/mZ)^×. Enumerate CRT cyclic
coordinates for prime powers, verifying bijection and the actual residue
multiplication table. Characters take values in the exact integral ring
Z[ζ_M], where M is the lcm of cyclic generator orders; cyclotomic integer
coefficients are reduced by monic polynomial division, not approximated.

**Arithmetic normalization:** at p∤m use arithmetic Frobenius p acting on
cyclotomic roots; geometric Frobenius is its inverse. At p|m restrict to the
inertia-fixed subspace, where inertia is the kernel of reduction modulo the
prime-to-p part of m. All eligible Frobenius lifts are evaluated. A character
summand with nontrivial inertia contributes Euler factor 1; each invariant
character contributes 1−χ(Frob_p)T.

The independent local Hecke expression at a place p is the product of the
other CRT components applied to p^valuation, and at p|m the inverse of the
p-primary component applied to the p-adic unit part. Infinity supplies the
sign character. For a principal rational x=s∏ p^n_p, its p-primary unit
part is s∏_{q≠p}q^n_q; the off-diagonal valuation products cancel these inverse
unit terms exactly, leaving the inverse sign character canceled at infinity.
This gives a direct algebraic principal-idele identity for these finite
characters; finite tests verify the implementation. It does not construct
arbitrary local/global Langlands data or epsilon factors.

For an isobaric finite direct sum of these rank-one characters, the Euler
factor is the product of local factors. The inverse task receives the modulus,
rank and local observations at actual prime representatives of **every** unit
residue. The first coefficient gives the character trace. Orthogonality yields
multiplicity of χ as the exact sum of trace(g)·conjugate(χ(g))/|U| over U.
Nonnegative integer multiplicities, correct rank, every higher Euler
coefficient and any supplied ramified factor are checked. Missing residue
coverage refuses rather than asserts unique recovery: any two characters
coincide at a prime ≡1 mod m. The 110 cases are generated finite models with
held-out actual prime places, not external unknown automorphic forms.

Ramified tensor control: a ramified character and its dual individually have
Euler factor 1, but their tensor is trivial with factor 1−T. Thus local Euler
polynomials alone cannot justify ramified tensor transfer. The whole inertia
parameter is necessary. Duality and integral norm-power local twists are
tested, without inferring geometric Tate subquotient theorems.

## New degree-eight D4 local example

The polynomial X^4−2 is Eisenstein at 2; its real-root field has degree4 and
adjoining i doubles the degree. Its splitting field has explicit D4 root
action. Verify matrix and permutation composition for all 64 pairs and
irreducibility of the standard complex character by character norm 1.
Independently compute finite-prime quartic factor degrees by polynomial
Frobenius/GCD and factorization; use p mod4 to constrain the quadratic
subfield Q(i) Frobenius. The same quartic cycle pattern (2,2) can represent
rotation by π or an edge reflection, with different standard Euler factors.
Retain all compatible Frobenius elements; the standard Euler factor is
unique on that set. Compare the standard matrix determinant polynomial
against the two-coset induced character of C4 with rotation ↦ i. This
constructs an exact bounded unramified **local induction model**, not an
independent proof of global cuspidal automorphy. Prime 2 is excluded pending
ramified D4 inertia analysis.

A finite representation's image order and kernel are verified by explicit
finite enumeration. An abstract local Weil/Z rational rotation with trace
6/5 has unit-modulus eigenvalues and trivial inertia but cannot have finite
order, since a rational finite-order matrix has integral trace. This is not
a global Fontaine–Mazur counterexample. An independent monodromy example
shows identical Frobenius matrices but different Euler factors on ker N.

## Measured result

| Actual validation | Count |
|---|---:|
| Composite moduli / characters | 22 / 398 |
| Exact residue homomorphism / orthogonality checks | 306,440 / 9,940 |
| Arithmetic–Hecke local factors (modulus-prime subset) | 9,950 (878) |
| Principal idele checks | 2,786 |
| Exact inverse rank-1/2/3/5/8 recoveries | 110 |
| Held-out local factor / dual checks | 4,000 / 4,000 |
| Local norm-power twist checks | 8,000 |
| Finite image group-law checks | 49,700 |
| Ramified tensor information-loss controls | 626 |
| Mutated or incomplete inverse observations refused | 352 |
| D4 matrix action checks / unramified prime places | 64 / 53 |
| D4 places ambiguous from quartic cycle alone | 21 |
| Monodromy discrimination controls | 8 |
| Independent prior-stage quadratic compatibility checks | 120 |

Current stage `91fe28bb09c20a22acb2413d4f656a30fd34bdf4` already contains odd
prime quadratic GL1 models, eight known class-number-three S3 theta examples,
and rational local Weil–Deligne transfer. The new implementation adds
general explicit composite-modulus characters, full-residue inverse
multiplicity reconstruction, imprimitive ramification handling and a new D4
local data ambiguity check; it does not claim replacement of those existing
global theta examples. Six public tests passed.

## Challenge coverage, without promoting partial proofs

| Exact theorem | Bounded contribution | Still unresolved in full theorem |
|---|---|---|
| Results.words | finite Artin–Hecke local factors, principal idele identity, character multiplicity | universal LLC and data existence, completed L and eps factors, Flath, period rings and Hodge/de Rham dictionary |
| Results.cusp_forms_equiv_irreducible_representations | finite abelian irreducible constituents; exact D4 standard irreducibility and local induction | arbitrary Langlands models, global cuspidal correspondence, Borel/Jacquet, all-number-field lifts/uniqueness |
| Results.galois_to_automorphic | explicit finite cyclotomic quotient → rank-one Hecke local factors; isobaric direct sums; D4 local induction | automorphy of arbitrary geometric ell-adic representations, global local–global compatibility, purity/cohomological Tate twists |
| Results.automorphic_to_galois | exact complete-residue inverse finite character multiplicity recovery; missing/false factors refused | general automorphic-to-ell-adic attachment, independence of ell, crystalline/semistable properties, rationality and global models |
| Results.artin_type_implies_artin | explicit finite images; root-of-unity factor data; monodromy and infinite-image negative controls | Artin correspondence in general, Artin holomorphy/GRH, complex/ell-adic comparison, Sen criteria and Fontaine–Mazur finite-image implication |

The `Results.words` conjunct LLC asserts existence of local data, so other
conditionals on such data cannot simply be dismissed as vacuous when that
conjunct is assumed. The literal `WeightZeroImpliesFiniteImage` statement
(line 6536) is a global continuous ell-adic representation implication with
finite ramification and finite inertia above ell; finite examples verify the
conclusion by construction, not the general implication.

Reproduce from repository root with:

    python research/constantterm_bridge/reciprocity.py CHALLENGE_PATH LOOP_ROOT OUTPUT_DIR
    python -m unittest discover -s tests -p test_constantterm_reciprocity.py

The compact receipt and full bounded evidence JSON remain separate.

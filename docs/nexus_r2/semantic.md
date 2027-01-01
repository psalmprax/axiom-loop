# AXIOM-NEXUS R2: exact bounded semantic deduplication
This independent module extends the actual R1 JSON contract without changing source
provenance or linked receipts. The syntactic ID remains R1 SHA-256 of every byte
of canonical JSON. A separate semantic ID hashes a normalized mathematical
representation and exact scope. The comparison uses full semantic forms, not
just hash equality. Source provenance is excluded from the semantic key, but
is never discarded from the original R1 envelopes or treated as verification.

## Admitted representations and proofs
**Rational polynomial:** R1 problem `domain=rational|symbolic`, inputs with
`representation:rational_polynomial`, `variables:[{name,role},...]` (explicit
bijection), `expression`, `output_unit:[7 SI exponents]`. AST nodes:
- `{op:const,value:{type:rational,numerator,denominator},unit:[...]}`
- `{op:var,name}`, `{op:neg,arg}`, `{op:pow,base,exponent}`
- `{op:add|sub|mul|div,left,right}`

Expand into monomials over ordered stable semantic roles with exact reduced
rational coefficients; addition requires equal units, multiplication adds
unit exponents and division subtracts them. The canonical polynomial is unique
over ℚ (formal polynomial identity), independent of AST syntax. No symbolic
denominator, unknown operation, ambiguous role, unsupported power, or
intermediate arithmetic/degree/term/resource excess admitted. In particular
`x/x` is refused even when the problem mentions nonzero constraints, since
this module does not interpret such constraints to remove poles.

**Finite linear map:** R1 problem `domain=finite_field`. Inputs:
`representation:finite_linear_map`, explicit `field:{prime,modulus}`,
unique `input_roles`, `output_roles`, `input_chart`, `output_chart`,
and `matrix` of tagged canonical finite-field residues. The chart matrices
map local coordinates to explicitly ordered semantic roles; invertible input
and output maps are required. The canonical map is
**B_out · A · B_in⁻¹**, with canonical row/column order determined by sorting
the *given semantic role identifiers*. No inferred alignments, singular
charts, dimensionful coordinate mixing, or cross-field isomorphisms are
accepted. Different moduli are distinct in this contract. Scope is bounded
finite linear maps, not general quantum/physical equivalence.

The semantic context includes exact objective text, assumptions, constraints,
role-aligned SI dimensions, output dimension and domain. Text clauses remain
unchanged and ordered; no inference of equivalence or weakening. Different
contexts receive distinct keys even if the pure mathematical expressions
coincide. `NOT_EQUIVALENT_IN_CONTRACT` is a scoped distinctness verdict, not a
claim that no theorem could connect two differently constrained problems.
Unsupported cases return `UNRESOLVED` without semantic IDs.

## Study and independent verification
`run_study(repos)` invokes actual pinned SCIENTIA-X
`src/scientia_x/verification.py::verify_polynomial_equivalence` on converted
**original expression ASTs**, not our output coefficients. The exact role
map is explicitly supplied; rational constants are represented as integer
division in the source verifier's existing grammar. Units/context are checked
by this contract, not claimed by SCIENTIA's arithmetic checker.

Actual APEDP `apedp_dyn/omega_field_isotopy_certificate.py::product/apply/rank`
independently tests binary expansions of both charts, validates their ranks
and checks B_out·A = canonical·B_in on every binary basis vector. Small
input spaces are also directly exhausted; analytical whole-domain coverage
from basis equality is not counted as actual execution.

Frozen seed, fresh rational factored/expanded patterns, correct and incorrect
explicit role maps, a genuinely permutation-invariant polynomial, grid alias
negative controls where all five training values are identical but a heldout
point differs, context differences, refusal cases, and finite chart/wrong-role
pairs. The report includes actual source revision/digests, syntactic and
semantic IDs, independent checker outcomes and actual action/check counts. No
label or heldout result participates in the canonicalizer.

## Reproduction
From this directory with central clones in ../repositories and actual R1
integration checkout ../integration:
```
PYTHONPATH=../integration:. python3 -m unittest discover -s tests -v
PYTHONPATH=../integration:. python3 - <<'PY'
from semantic import run_study
from axiom_loop.nexus.contract import canonical_bytes
from pathlib import Path
repos = {r:Path('../repositories')/r for r in ['science','non-neural-program-search']}
result = run_study(repos)
assert result['passed'], result
Path('study-receipt.json').write_bytes(canonical_bytes(result))
print(result['summary'])
PY
```
No GitHub writes and no native decoder, whole-STEM theorem or physical
discovery claim follows. Dedup counts describe only the supported test panel.

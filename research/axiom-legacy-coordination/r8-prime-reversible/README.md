# R8 prime-derived reversible coordinates: bounded matched experiment

**Conclusion:** primes provide a valid optional deterministic coordinate-proposal family, but these tests do not establish superiority over ordinary binary coordinate search, a special advantage of prime numbers, or any result about the Riemann hypothesis. All arithmetic costs below are logical circuit proxies, not hardware timings or quantum advantage.

## Experiment A: actual symbolic compiler truth maps

Frozen R6/R6.1 actual quadratic Boolean maps from the prior compiler's structured and independent hidden receipts, 16–128 wires. The compiler extracts exact square-free vector-valued ANF and its common polarization kernel K over GF(2). A coordinate basis either starts from the archived informed witness or canonical RREF complement/kernel basis (when the old candidate was rejected). All basis proposals preserve the control complement and radical target subspace using invertible elementary XOR column shears. **Prime residues merely choose the shear indices**; computation remains GF(2), not a newly invented prime field. A sequence of prime integers is reduced modulo the current subspace dimension to select distinct source/target columns. Compare same base and equal budgets:

- identity (one distinct neutral baseline);
- ascending prime-residue stream;
- reflected Gray-code integer stream;
- same prime values shuffled (marginal-matched order control);
- random sparse GL transvection walk (not uniform over the entire GL group).

Every nonidentity policy receives the same four-proposal budget: shared unperturbed base and three perturbed proposals with identical 4/6/8 shear counts. Use the same exact R6 affine synthesis and R6.1 vector fanout admission; every CNOT/SWAP/CCX in coordinate transforms is counted. Proposer verifies all candidates against the entire symbolic ANF, and APEDP independently verifies each selected policy winner with named-variable exact Boolean ANF. A costly canonical RREF fallback on hidden cases is **not** counted as a replacement; the strongest archived circuit is retained whenever better. Score = weighted logical proxy `7*CCX + 3*SWAP + CX + X`, same frozen engineering policy as R6/R6.1; tie-breaking also records CCX count/gates/depth, not physical hardware costs. This is a bounded local coordinate neighborhood experiment, not exhaustive GL search.

### Results

Two separate actual 8-map panels, same budget and algorithm, seeds 80183973 and 80184031. 272 recorded exact proposal attempts (including the shared neutral base repeated across five policy ledgers; not 272 unique circuits), 80 independent policy-winner equivalence certificates. Source maps, exact selected gates, affine cost breakdown, shear proposals, attempt labels and original receipt SHA retained in JSON.

| Retain best against archived incumbent | Panel 1 | Panel 2 | Combined |
|---|---:|---:|---:|
| Strongest archived baseline | 3509 | 3281 | 6790 |
| Identity | 3509 | 3281 | 6790 |
| Prime-derived | 3500 | 3269 | **6769** |
| Gray | 3491 | 3276 | **6767** |
| Shuffled primes | 3508 | 3281 | 6789 |
| Random GL walk | 3482 | 3281 | **6763** |

Prime improves three of 16 maps (0.309% aggregate weighted gain), Gray improves two (0.339%), random GL improves two (0.398%), shuffled primes one (0.015%). Prime's 32-wire vector case is 528→519, yet Gray reaches 510 there; its 16-wire replication vector case 496→487 is a legitimate independent prime-sequence win. Random GL improves the 128-wire first-panel vector case 720→706. On the four large hidden 32/128-wire maps, no policy beats the old strongest local circuit, despite all candidate equivalence checks passing. Keeping the original is correct. Prime gives modest case-specific proposals, no stable aggregate advantage. A search portfolio could retain useful candidates after independent cost certification rather than assume primes are a preferred coordinate system.

Unperturbed aggregate costs (including expensive canonical hidden bases) are 4205 and 4063; these are **not** the archived control. Prime proposal minima 4196 and 4051; Gray 4187 and 4039; random 4178 and 4062. Note that matching counts and costs prevents a free coordinate relabeling advantage.

## Experiment B: exact three-wire nonlinear prime-residue permutations

For dimension 8, pick a prime modulus q>8 and prime multiplier p<q. Define a finite bijection by rank-ordering the distinct residues `p*x mod q`, x=0..7. It may be nonlinear over GF(2), and cannot be treated as a free linear coordinate. Compare four such rank permutations against four Gray-code variants and four shuffled permutations. Cost both coordinate transforms physically. Complete Dijkstra traversal of the weighted X/CX/CCX/SWAP gate graph visits **40,320** distinct three-wire permutations, yielding exact minimal weighted costs under that gate alphabet. For 12 maps (three near-optimal single gates and nine fresh composed maps) each conjugated interior and both coordinate transforms is synthesized by the complete shortest-path oracle, then full permutation equality independently verified by APEDP for 144 concrete transformed circuits.

| Method | Sum of best exact cost for 12 maps |
|---|---:|
| Unconstrained original shortest circuits | **139** |
| Prime-residue conjugation incl both transforms | 362 |
| Gray conjugation incl both transforms | 200 |
| Shuffled permutation conjugation incl both transforms | 492 |

All 12 prime transformed routes lose against the original exact optimum (also all 12 Gray/shuffled transformed routes). By triangle inequality no paid conjugation can beat a complete shortest-path optimum. Omitting both prime transforms would misleadingly report inner-only best cost124, below original139; that comparison is invalid. This small complete negative control is not a claim that arbitrary high-width permutations have been synthesized. In larger maps where search is incomplete, a structured coordinate change can still discover a cheaper implementation, as experiment A illustrates.

## Run

With matching prior LOOP R7 checkout (containing R6/R6.1 sources and evidence) and APEDP checkout:

```sh
export PYTHONPATH=../axiom-loop-r7:../apedp-r7
python prime_coordinates.py ../axiom-loop-r7 /tmp/prime-linear.json --budget 4
python replicate.py ../axiom-loop-r7 /tmp/prime-replication.json
python prime_coordinates.py ../axiom-loop-r7 /tmp/prime-nonlinear.json --nonlinear
python -m unittest -v
```

Two focused tests pass: elementary coordinate invertibility and matched shear counts for each policy, exact cost-bearing synthesis and independent symbolic equivalence. Numeric result files are frozen; rerun timing fields vary. No new paper, external data or remote write used. No repository integration or patent/novelty claim; standalone research only.

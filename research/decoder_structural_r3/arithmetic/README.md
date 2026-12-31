# R3 finite-field controlled-beta transport — exact native shared reconstruction

This increment is independently useful alongside the separate pivot workstream. It improves the **R1 shared 32-head reconstruction**, not the complete submitted 889Q decoder. No new complete official score, amplitude recovery, full decoder width, or mathematical Langlands theorem is asserted.

## Exact new mechanism

R1 computes each contracted scalar inverse-norm β separately into one borrowed dirty parity bit; for two target halves the dirty-control sandwich is repeated. First scalar Gray optimization reuses the four corners of two dirty values. For selector `s`, source forms `a1,a2`, dirty bits `r,h`, and β independent of the dirty bits, observe the product `r*h` in the two rows `r0,r0+β` and three columns `h0,h0+s*a1,h0+s*a2`. The shared column contributes to both target vectors by one dual fanout CCX; traversing the rows in opposite order returns every dirty bit. It replaces 16 per-term control/root CCX with 10 in the two-distinct-variable case (not counting identical β updates). Exhaustive 2,048-lane microkernel, 20→14 including two β-product terms, passes exact dirty output and phase.

The stronger whole-word mechanism first lifts the two scalar contracted products into GF(64) field multiplication. In the 887Q bank the existing `n[0]` 12-bit word is arbitrary dirty and disjoint from the quadratic update operands. The temporary changes restore all of it; no added physical qubits. First word Gray uses two 6-bit dirty field words R,H; word readout replaces the 15 per-term root pairs by rank-15 GF64 multiplication with dual fanout. The final controlled-beta form only needs R6 plus H3 (all borrowed), and shifts selector control to the three-bit inverse-norm factor v:

- `B(H)` toggles R by the two GF8 products composing the GF64 inverse-norm word (12 CCX); H and the norm coordinates u are preserved.
- `M(R)` toggles both 6-bit target halves by their appropriate GF64 products (30 CCX); R and the source are preserved.
- For arbitrary dirty `R0,H0` and `α=s*v`, the sequence `M; B(H); H⊕=α; B(H); M; B(H); H⊕=α; B(H)` restores H and R exactly and toggles the targets by `M(B(α))`. This follows directly by bilinearity in H and linearity in R, over characteristic two. Cost 4×12 + 2×3 + 2×30 = 114T. No HMR or relative phases in this core.
- With a genuinely clean extra bit E, compute each `s*v_j` into E, do the six rank-one field actions on R (6T), and measure-reset E with conditional CZ repayment. This realizes selected β in 3×(1+6)=21T; two such toggles and two readouts produce 102T. Explicit exact phase repayment for each independent HMR outcome.
- If caller truly needs **unconditional** inverse-XOR (ctrl=None), eliminate H/control entirely: `B(v); M; B(v); M`, 84T accumulation plus the unchanged norm construction/cleanup. Needs only six borrowed dirty bits. Alternatively with one clean E, materialize each projected β parity (rank3), use across both target halves, then HMR/CZ; 75T accumulation with no borrowed dirt. `ctrl=None` is not a guard or a license to drop a necessary selector.

The native GF64 field multiplication tensor is the previously validated rank15 Frobenius interpolation; the parent norm and GF8 inverse construction remain exactly those of R1. This increment is bilinear sharing and dirty-coordinate transport, not a lower GF4096 multiplication rank discovery.

## Strongest measured R1 incremental outputs

| Width | R1 32-head roundtrip static T | Revised 32-head roundtrip static T | Reduction | Including unchanged retirement setup (R1→candidate) |
|---|---:|---:|---:|---:|
| 887 | 2,313,184 | 1,541,088 | 772,096 (33.38%) | 2,340,924→1,568,828 |
| 889 | 657,584 | 601,264 | 56,320 (8.56%) | 683,812→627,492 |

Older local scalar Gray stage saved320,512 T across the 887Q roundtrip and26,624 across889Q. The first six-bit word Gray stage saved685,056 T at887Q; the conditional-beta result above dominates both in static T. 889Q word Gray pilot (372T saved per head) was weaker than scalar Gray (416T); final clean-conditional beta kernel saves880T per head, stronger than either.

Every one of 128 original R1 native physical KMBs was regenerated with literal KMX instruction equality and verified original hash before emitting the candidate. Every new KMB is read back, statically counted and hash-pinned. No source substitution assumed. Whole native chain validation independently computes each head's polynomial recurrence for synthetic arbitrary-dirty bank inputs, checks the entire state after **each** of 32 physical forward heads, checks signed phase and all scratch, and replays all32 inverse heads. Both arms, both widths, two seeds,128 lanes: 1,024 signed chain roundtrip lanes, zero errors. Selector-off, zero-residue refusal and scalar-unit cases included. Separate native head tests 0/15/31: 4,608 matched signed lanes per width (9,216 total), zero value, scratch and phase errors. No hosted competition verification or actual syndrome-prefix initialization claimed in this independent chain panel.

| width | Matched native roundtrip active T on each 128-lane panel (R1→candidate) |
|---|---:|
| 887 | 296,087,552→197,259,264 |
| 889 | 84,170,752→76,961,792 |

Same measured result at both seeds. Ordinary instruction totals rise slightly; single-run wallclock timings are diagnostic only. Local static score improvement is not generalized as complete-decoder superiority.

## Independent exact inverse-XOR validation and pivot integration

The standalone `inverse_core.install(ctx)` API returns original, replacement and stats and replaces `ctx['affine_inverse']`. Nine clean norm helpers required; no aliasing among scalar12/target12/helper/borrow/selector. For ctrl=None pass six arbitrary-dirty borrowed wires or no borrowed wires if genuinely clean E is available. For conditional dirty pass at least nine borrowed wires; for conditional clean E pass six. The source and target can contain arbitrary values, inverse maps zero to zero, selector false identity exactly, helpers and dirty borrowed wires restore.

Native primitive tests: identity and rank-deficient `x²+x+2048` affine scalar charts, all4,096 words, two seeds, four modes. 65,536 signed test lanes, zero phase/value errors, arbitrary target and borrowed dirty state restored. Whole local inverse-XOR T counts (identity / rank-deficient): unconditional dirty 148/144; clean unconditional 139/136; dirty conditional 178/174; clean conditional166/162. The separately developing pivot agent received this exact implementation and evidence; actual integration/benchmark must be measured by that owner. No combined score claimed here.

## Reproduction

`bank_kernel.py` extracts only arithmetic definitions of the pinned prior R1 `bank_r6.py`, verifies original KMX against the R1 manifest when generating. Source `bank_r1.py`, `shear_groups.py`, `frobenius_rank15.py` come from `AXIOM-Langlands-CCX-R1-Validation-20261231.zip`; field42 table comes from `AXIOM-889Q-887Q-Trillion2-Campaign-20261231.zip` embedded `arithmetic.zip` SHA `869207572b3642d1df11ec37077d50a07945224d715c211e7c9a280426b38978`. The existing authorized Kickmix simulator is not included in our archive. Use native module SHA `c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e` and Python3.13.

```
PYTHONPATH=/authorized/kickmix python3.13 bank_kernel.py 887 889
PYTHONPATH=/authorized/kickmix python3.13 test_inverse_core.py
PYTHONPATH=/authorized/kickmix python3.13 core_bank.py 887
PYTHONPATH=/authorized/kickmix python3.13 core_bank.py 889
PYTHONPATH=/authorized/kickmix python3.13 verify_core.py 887 0 15 31
PYTHONPATH=/authorized/kickmix python3.13 verify_core.py 889 0 15 31
PYTHONPATH=/authorized/kickmix python3.13 chain_gray.py 887
PYTHONPATH=/authorized/kickmix python3.13 chain_gray.py 889
```

Dependencies remain the user's pinned prior archive and authorized native simulator; no original donor binary, private competition kit, or remote repo edits performed here.

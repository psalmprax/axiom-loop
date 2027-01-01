# AXIOM-NEXUS R5: 887Q and 889Q physical-amplitude point cell, conditional endpoint retirement

R4 verified root-membership phase only, at 17,033T and 887Q. R5 implements the actual physical-error amplitude phase at each selected public nonzero point. This adds functionality rather than directly comparing gate counts to the R4 root diagnostic. Both widths are tested against the original complete 889Q Cost52 source's exact balanced prefix, with actual and fresh legal input syndromes. The complete decoder donor remains unchanged.

## 1. Conditional endpoint retirement

The R4 infinity endpoint B invariant is D35*nB=1 on selected unit/zero-P32 branches. R5 proves the zero endpoint A transfer directly on its actual binary as well:

    A: (n,d) -> ((d+p_i0*n)/c_i,n)
    B: (n,d) -> (d+p_i1*n,n)

All 64 native blocks recovered and independently verified as arbitrary-dirty Boolean ANF (3,072 output-bit equalities). The R2/R4 normalization contracts were independently re-executed on every scalar ×13 simultaneous numerator basis vectors (53,248 native lanes for both endpoint normalizers). Starting with normalized (1,u0) or (1,v0), each exact inverse transfer yields initial d=1 divided by the original endpoint scale. Thus both endpoint scale words are reconstructible by reciprocal of the reverse endpoint denominator.

At 887 physical wires, calculate this denominator in-place using one clean 12-bit word and the saved endpoint coefficient word. The 9-helper inverse XOR kernel computes its reciprocal conditionally into the stale endpoint scale; on selected lanes it clears the endpoint word to 0, and on unselected dirty lanes it preserves the word. Reversing the endpoint recurrence restores every other bit. Both A and B scale words can be retired simultaneously, exposing 24 conditional clean bits. The roundtrip restores both old scales and the full physical source, on selected and rejected lanes. This is native conditional retirement, not a proof that all later workspace operations can be controlled economically.

## 2. Narrow reciprocal oracle

Use quadratic towers GF(4096)/GF(64)/GF(8). For c=a+bθ with θ²+θ=delta,

    c^-1 = (a+b+bθ) / Norm(c)
    Norm(c) = a²+ab+delta*b².

The 6-bit norm is decomposed again into a 3-bit norm, which is inverted in place by an explicitly synthesized 3-bit permutation (zero maps to zero). The linear form of the inverse norm is a bilinear map of a six-bit norm coordinate and three-bit inverse; column splitting makes at most three rank-one terms. A 21-term symmetric GF64 multiplication tensor and a six-term GF8 tensor are independently checked on their entire bilinear basis. The complete scalar inverse is independently checked for all 4,096 field values against polynomial GF arithmetic.

- 887Q: 9 clean helpers (6+3), two dirty borrowed carry bits for the exact dirty-cancellation sandwich, 664T.
- 889Q: q887/q888 are actually used as two additional *clean* parity/selector helpers. Compute the bilinear and selector flags, use them, then erase both by HMR with exact conditional CZ phase payment. No dirty helpers needed; 286T (56.93% reduction), not padding.
- Both kernels run all 4096 values ×2 selector states ×2 seeds with arbitrary dirty output/background, 16,384 signed native lanes each. At 889Q the omitted-payment negative control must produce phase errors without altering output/background.

## 3. Actual physical amplitude point phase

After retiring nB, reuse the conditional clean word for the derivative numerator. At public x, initialize N=q16(x), N'=1, D=d0+x*d1+x²*d2+x³*d3, D'=d1+x²*d3. These last two live quantities overwrite d0,d1 by invertible linear transforms. The 32 reverse heads in dual numbers update:

    nnew=d, dnew=q*n+P*d
    nnew'=d', dnew'=q*n'+n+P*d'+P1*d

where q'=1, P'=P1. Update the derivative first, then the original pair; every dynamic P(x) frame is restored. On selected squarefree support roots D=0 and D' nonzero, recover the original error amplitude via

    e_original = Frobenius_inverse(N/(x*U(x)*D')).

This is the actual physical error value, not just a locator root marker. The dynamic 12-bit classical mask at the original position j=2^-1 log_alpha(x) is loaded from the actual supplied mask. Bilinear phase contraction includes the inverse Frobenius dual-mask transformation. Compute the inverse derivative into a dirty terminal word by controlled reciprocal XOR, apply the selected-root masked phase on both the original and modified dirty word (their difference cancels the background), then undo the reciprocal, derivative recurrence, nB retirement and selector preparation. No arbitrary support label enters the native selection/phase. Independent support checks compare to actual native prefix words, while the independent scalar recurrence covers dirty lanes.

For each width and the three nonzero public points x=1,4,3238:
- 11,076 signed native lanes, zero observed restoration/ancilla/phase discrepancies;
- 1,824 actual support membership comparisons, 54 independently exact actual physical amplitude checks at positive roots, 42 omitted-amplitude phase detections;
- includes 256 actual legal shift-orbit syndromes from 16 archived source words, disjoint from the archive test syndromes, fresh masks; not a universal fresh-support proof.
- 3,692 additional signed dual-retirement lanes at each width preserve all rejected states and clear both selected scale words then restore.

## 4. Measured resource cost

| scoped native component | 887Q | 889Q |
|---|---:|---:|
| Controlled field inverse XOR | 664T | 286T |
| One endpoint retirement | 3,352T | 2,974T |
| Both endpoint retirements forward | 6,704T | 5,948T |
| Full dual-retirement roundtrip | 27,740T | 26,228T |
| Dual-number point evaluation forward | 4,032T | 4,032T |
| Dynamic amplitude phase probe | 1,672T | 908T |
| Full actual point roundtrip | 30,772T | **29,252T** |

The 889Q helper specialization removes 1,520T (4.94%) from the same-function 887Q per-point component. This is not a full decoder improvement or competition score. The smaller width retains a separate 887Q advantage and no incumbent is replaced.

A naive 4,095-point unrolled phase scan can amortize the 14,332T R4 selector roundtrip and two endpoint-retire operations across all points. The resulting static accounting is 39,889,956T (887), 36,760,620T (889), before old key closing or complete architecture; not competitive. Those are exact repeated-component arithmetic estimates, not actual full binaries or scores.

## 5. Shared polynomial evaluation path

Conditional retirement now makes the bank nominally fit: 71 words for polynomials and unconsumed heads +2 retained carry words=876 bits, plus 2 selector flags=878 bits. This leaves 9 clean helpers at 887 or 11 at 889, provided operations are confined coherently to the selected branch. R3/R4 host head-retirement map Y=q*N+P*D is injective exactly when D mod q≠0, recovering P by its residue and N by monic q division. All 1,536 selected real seam steps satisfy this; 51 explicit singular cases are refused.

An in-place shared algorithm: express D=qQ+r by invertible constant monic division, update N+=P*Q+floor(P*r/q) with dirty-target GF12 kernels, replace P by P*r mod q (requires zero-safe in-place variable quadratic multiplication), then apply constant inverse division to form Y. Keep D unchanged after restoring its temporary division basis. Head pair becomes the two new coefficient words; bank stays constant. The forward quotient part has 1,120 GF12 product calls plus 32 carry products, 48,384T at rank42, before the unpriced variable quadratic map and controls. This is a credible alternative to 36–40M direct scans but not a demonstrated width/cost or full decoded phase. The outstanding barriers are zero-safe quadratic in-place multiplication with 9/11 helpers, selected-only workspace on rejected lanes, final squarefree amplitude/scan and native closing. Do not promote.

## Reproduce

Python 3.13 + NumPy for pinned native simulator and Python 3.12+ adapter.

    python quantum_r5.py /private/assets /path/to/output

The runner verifies all 22 private input hashes before imports; the pinned R2/R3/R4 archives are placed under r2/, r3/, r4/ and the Trillion2 campaign under components/. The original verifier kit is under contest/, frozen narrower archive under narrow/, strict-native-fixture-receipt.json at root, F1+52 889Q gzip decompressed as f1cost52.kmb. All paths and hashes are in r5-quantum-artifact-pins.json. It replays both widths and checks identical signed outcomes. Private generated KMBs are under each width output, and independent ANF, normalization, inverse and dual-retirement receipts are separate JSON. Do not redistribute the protected native kit, original decoder or private input data.

Public algebra/receipt tests can run without private inputs; set NEXUS_R5_QUANTUM_OUTPUT to full adapter output to include receipt+tamper tests.

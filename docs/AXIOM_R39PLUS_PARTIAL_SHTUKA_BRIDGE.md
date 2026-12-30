# Integrated R39+ through the partial absolute-shtuka-inspired bridge

Decision: retain GEO-refed Integrated R39+ as the competitive baseline. The emitted fixed-Frobenius alternate is a verified bounded robustness experiment, not a complete absolute shtuka, new QEC, or universal improvement.

## Actual complete native KMB
| Metric | GEO incumbent | Frobenius bridge (16 CX per word) |
|---|---:|---:|
| Qubits | 900 | 900 |
| CCX + CCZ | 317207 | 317207 |
| Instructions | 161324054 | 161457334 |
| Official-core observed errors | 0/4096 | 0/4096 |
| Official-core score (lower better) | 762519716997.3185 | 762519788417.6936 |
| Frozen stress union, HMR seeds 1/2 | 246/248 of 570 | 222/224 of 570 |
| Independent stress union, HMR seeds 1/2 | 104/109 of 222 | 92/97 of 222 |
| Targeted adverse witness, each seed | 2/72 | 1/72 (new phase failure) |

Raw source SHA256 1f0d4f672f78b054763acd2f974cebe701a58d15186b941cd9482cf68d13d5ca.
Raw candidate SHA256 9c0b2eb6e209946abddfe5462e53f25f17f52355d339be3e98926441b6232a14.
Compressed candidate AXIOM-R39plus-Partial-Bridge-Frob1-900Q.kmb.gz SHA256 59cccbefc7af8b973a42d0ac520b277c6845696d0e9b114a660e2abd2300d92b, 88,583,171 bytes. Raw 962,907,935 bytes.

## Mathematics and evidence
The fixed automorphism F(a)=a² in GF(4096) sends moments through F, root indices j to 2j mod4095, and paired binary masks through F^{-T}; inverse operations restore the original ABI. The exact emitted schedule uses a virtual wire permutation plus 16 CNOTs per field word, selected by a bounded 250,000-trajectory search (not a proof of minimum). Whole-body independent raw operand readback and native signed covariance passed. Overhead shrank from 325710 to 133280 instructions (59.08% reduction). The bridge itself is +133280 instructions, score 0.000009366% worse; a fixed coordinate relabeling preserves the uniform conditional-weight official distribution and does not establish an expected score advantage.

All 12 host Frobenius routes were checked against actual inputs. The frozen and independent matched stress sets recover 24 and 12 previously failing high-weight lanes per seed respectively with no new failures on those two panels, but all 213 and 87 low-weight syndrome failures persist. The separate targeted adverse set fixes old phase failures at indices 36,37 and introduces a new phase failure at 70 (each seed). The k11 orbit control also relocates high-weight failures. Hence no universal dominance. The raw-mask scale audit reconstructed a degree-99 inverse scale; direct U* substitution fails and cannot be admitted without rederivation.

The separately tested hybrid model routing feature (GF8-inspired, not direct GF4096 transfer) improved test 8095→8098 and new blind 1726→1728/2640, but degraded stress 2448→2446. Reject promotion; retain previous R13/R12 optional accuracy portfolio and R9 speed baseline. No model-weight change or speed claim.

Tensor-chart research independently identifies exact local rewriting opportunities; the compact plans are *local ANF certificates only*, not another complete native decoder or verified new score. They must be separately spliced and tested before promotion.

See native/evidence, verification, algebra, mask, llm, tensor, wrapper-opt and normal-basis for receipts and reproducibility scope. No official competition submission or stage benchmark changed.

# R13 lazy projective 885Q reproducibility audit

## Verified conclusion
885Q is an **analytical workspace-envelope target**, not a previously emitted
complete circuit. The exact pinned source does not contain a complete 885Q
native binary or full build entrypoint. This is separate from the complete
889Q R13 arithmetic candidate and the rejected 890Q bounded c70 challenger.

Pinned AXIOM-loop commit 16921ef8143ea06d8eb783815d7bd08ace2931aa:
- docs/AXIOM_GEO_R13_NATIVE_AND_PROJECTIVE_UPDATE.md
- docs/AXIOM_GEO_R13_FINAL_VALIDATION.md
- docs/evidence/axiom-geo-r13-final/geometry-parts.json
- docs/evidence/axiom-geo-r13-final/adversarial-parts.json
- docs/evidence/axiom-geo-r13-causal/causal-parts.json

Recovered and verified archive SHA-256:
- geometry.zip: b9d26643216d89347d3fafbb3acd58d1c75982580455ab9ba09435b9becc11a5
- adversarial.zip: f6ed823789c224d2ae23b0b04459ae4f4ebac44dac060963959a1f23365b46fd
- causal.zip: f01f2af7fb978391767fd6b876d69b62152974bc619ced6489a2cf618a091640

## Architecture manifest
Exact source: geometry2/root/pair_liveness.py and pair-liveness.json.
34 predetermined local slots, 18 sites (q0 and q17 simple; q1..q16
double); 70 F12 words=840 bits, 35 unpacked flag bits, immediate retirement
pair codec yields peak20 active flags, local maximum scratch25 bits.
Total analytical envelope 840+20+25=885.
Original manuscript explicitly excludes coherent target selection,
degree tracking, early stop, dynamic routing, and data normalization/
phase integration. It is not a full native wire-liveness certificate.

Exact source for word-level architecture:
- causal/root/lazy_static.py: homogeneous replay of prior heads only at
  the chosen local site, one infinity recurrence, reverse locator/evaluator.
- causal/adversarial/static_fallback.py: fixed34 record fallback tags,
  deterministic degree-bound replay, early stop padded with zero records.
- adversarial/adversarial/common_chart.py, projective_chart.py,
  normalized_projective.py, multiple_pivots.py, phase_panel.py:
  field arithmetic, exact local polynomial congruences, proper word
  fixtures and independent truth reconstruction.
- geometry2/root/head_group_size_native.py: native reversible group-of-two
  24-bit payload flag codec, no helpers.
- geometry2/phase/native/projective_m1_paired_norm.py,
  projective_dual_paired_norm.py and related components: exact native
  signed local normalized m1/m2 operations, not global decoder.
- causal/phase/native/projective_dual_paired_flag.py: later experimental
  local m2 deferred zero flag component; separate from 885 proof.

## Reproduced actual evidence
Isolated layout repro-885/replay/geo-r13, no shared baseline modification.
Official runtime hashes match pinned archive:
kickmix.so c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e;
verify_submission_dqi.py f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65.

- Exact archived lazy_static.py reproduced all352 words,
  4,896 A and4,896 B reductions,2,992 fallbacks,272 early stops,
  69,088 prior-head replays. Output JSON byte-identical to archived,
  SHA fb989a2acd2953b61ec6d2a791d1981cf55f780c2488ad2bc911b2acba90d49c.
- Nominal pair-liveness JSON byte-identical, SHA
  3117110bae151efefe74bc16bba9905ec1c6bf19dcbf831b55dd978b7770f478.
- Native paired-norm m1/m2 KMB signed independent replay:
  6,144 shots each, zero values/scratch/phase errors, 73Q530T and
  122Q1157T. Exact raw hashes
  04bf0a0ef10dafb7c1d7f49fdc7a32c2d6908c2d50ebf4d16f44882d2c702747,
  484052608e8c30d0ac15dbd50180fd41eab301155ba53fd22f60d6c0d3bda45f.
- Native head pair codec rebuilt byte-identical forward/roundtrip
  KMBs (50Q,0 helpers,26/52T,4,096 signed shots each, zero
  value/phase errors). SHA
  6f9ea6fa64f48ab42e5f65c4d70d777b93911e95bd175ebce1824b70d0f4345b
  and acebb280d232adbca24f99d70c299b65a9d8541f8b06d5be506d5a743ce5187c.
- New real weight29 R13 failing witness (input SHA
  5365e1614e119744d95bfc4283c15e2b31e7d0d9d8f6ea3f487728a6d6a67ca9)
  exactly reproduces original70 syndromes, and both lazy/static
  word models reconstruct exact locator and evaluator. B18,A14,
  fallback3,early_B_zero1; lazy256 prior-head replays. This is a
  host word-model result, not a full coherent correction.

Actual local native replays total20,480 signed component/codec shots.
These are not full decoder shots.

## Missing pieces required for a real 885Q candidate
1. Whole native selected-site lazy/static head extractor with actual
   reversible source/input data layout, conditional target/fallback,
   chart normalization and coherent early-stop behavior.
2. Native degree/gap/active tracking and packed-history decode with
   explicit exact global lifetime ledger, rather than only local codec.
3. Full native infinity terminal reconstruction and inverse recurrence
   producing exact global locator/evaluator, reversible memory/
   phase-debt cleanup and all branch cases.
4. Integration with actual existing decoder scan/gauge/mask interface
   and complete coherent phase/value/scratch restoration.
5. Native assembler output at measured ≤885Q, independently audited
   static/active T-like and complete official matched simulator/stress.
   No such build artifact or entrypoint exists in the recovered archives.

The causal/tower/decoder/code/component.py source is the bounded c70
890Q challenger; its README explicitly rejects promotion and build
requires original pinned source under geo-r13/rebuilt/built/build/src
and official kit. The existing admitted 889Q arithmetic is reproduced
using the R12 source wrapper plus fixed_loader_trial.py,
xform_isotopy_fragment.py, global_hook.py --global-isotopy, not the
885Q lazy architecture. No native 885Q hash, Q/CCX count, official
score or complete correctness claim is justified by these components.

## Replay commands
From isolated repro-885/replay (copied source layout as above):
    export PYTHONPATH="$PWD/geo-r13/adversarial:<replay-root>/contest/kickmix:<replay-root>/contest/verifiers"
    python3.13 geo-r13/root/lazy_static.py
    python3.13 geo-r13/adversarial/component_paired_norm_replay.py
    python3.13 geo-r13/root/head_group_size_native.py --group 2
    python3.13 geo-r13/root/pair_liveness.py

Full native component source synthesis requires additional original
gf24_arithmetic / coherent_border / narrow inverse sources; independent
raw-KMB replay does not. This audit recovered and reran exact original
word-model and local native receipts, no repo modifications.

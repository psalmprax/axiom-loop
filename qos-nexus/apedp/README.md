# APEDP independent exact verifier adapter for NEXUS-QOS

Pinned source: psalmprax/science stage commit
c21bfb37d480104425bac447fd7571a894779f3b. No repo edits, no optimizer imports:
this adapter invokes **apedp_dyn.axiom_ir_certificate.verify_rev** for exact
dirty-input value and global sign, and **apedp_dyn.vqc_exact_oracle.DenseExact**
for an unrelated exact signed four-wire transfer matrix, both existing APEDP
implementations. All source files loaded from the exact checkout are pinned.

## Arithmetic proof

Read actual canonical QOS source and candidate bytes, with separately supplied
expected canonical hashes. Regroup union support of both circuits by an
independent explicit graph/BFS; check all gate indices and physical wire
coverage. Every component is translated to APEDP's reversible-region
certificate, local interface and physical resource counters. Phase and all
output bits are verified for arbitrary input, no clean scratch precondition.
Components above APEDP's 128-wire cap (258 actual primary regions of width129)
are split only on a wire proven to be an unchanged classical control, unused
by phase gates. Two branches 0 and1 are *both* checked by APEDP at width128.
Since the control is untouched, the coherent direct-sum block equivalence
holds on arbitrary superpositions and entanglement. Refuse missing persistent
control, unsupported gates, over-width components, metadata or hash mismatch.

Two original→R4 templates and the two R4→GTC challengers each verified:
primary1171 support regions,1429 actual APEDP calls; heldout1159 regions and1159
calls. Thus four actual template proofs total5,176 APEDP verifier calls.
Primary 412,066→406,269; heldout475,532→469,790 gates, unchanged CCX.
The original frozen 10M layout (100 disjoint offsets) is verified by exact
campaign-bound placement and digest. The new candidate layout covers all
10M physical positions and116,500 composed regions. Original→R4→GTC
semantic equality is transitive, and tensor-product composition preserves
arbitrary entangled inputs across offsets. This is a compositional theorem,
not a new dense 10M simulation, nor universal optimality.

44,379,900→43,802,950 gates (−576,950) and1,146,400 CCX unchanged.
Native offset replay is supplied independently by the native track.

## Phase transfer proof

Read SCIENTIA-X exact recurrence candidate, its parent and campaign pins.
For every one of256 (cubic,x,z) charts, execute APEDP DenseExact on all16
computational basis values under literal signed CZ/CCZ, X mask/unmask and Z
phase operators. Reconstruct the signed transfer matrix exactly, verify
normalization and M²=λM in the integer ring. This is4,096 real APEDP exact
basis executions. Independently derive finite descriptor boundary splits,
coalesce adjacent equal keys, apply exact recurrence and zero-matrix skip.
All nine 10M observable results match original and SCIENTIA coalesced candidate,
all5355 fresh uncompressed small descriptor/query checks agree. Exact candidate
artifact partition keys and boundaries match,16 vector products /24 runs /
8 zero skips (R2 baseline558 products). No physical gate change, universal
speedup or new native sample implied; runtime tradeoffs reported elsewhere.

## Reproduction and trust

Run with the pinned checkout at qos-nexus/repos/science, from the common
source root (Python 3.12). Example:
```
python qos-nexus/apedp/adapter.py --source SOURCE.json.gz --candidate CANDIDATE.json.gz --source-sha EXPECTED_CANONICAL_SHA --candidate-sha EXPECTED_CANONICAL_SHA --out receipt.json
python qos-nexus/apedp/compose.py
python qos-nexus/apedp/compose_upgrade.py --trusted-receipt-id 7c164672c7669f0e52da7c5285d348b516f2a3dd11f33032de2da719900b4e37 --trusted-receipt-id 993de616d5b9ce27fda1e82a536513431872881f37c6af5ae0fb41f92572546a
python qos-nexus/apedp/phase_verify.py
python -m unittest discover -s qos-nexus/apedp -p test_adapter.py -v
```

15 controls pass, including wrong phase, changed control, cross-component
gate, wrong metadata/hash, forged source/candidate/receipt/certificates and
overlapping layout. Compositional proof depends on actual trusted receipts:
externally retained receipt IDs are required rather than trusting a
self-computed digest of hostile data. Newly regenerated receipts may have
different timing bytes, requiring separately trusted new pins.
All four individual proof receipts and their actual candidate/source IDs
are mapped explicitly to the single campaign in campaign-manifest.json.
The module source and raw receipt hashes are also pinned in manifest.json.
No publication or modification of APEDP stage.

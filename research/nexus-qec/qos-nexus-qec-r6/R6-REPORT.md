# AXIOM NEXUS-QOS R6: checkpointed QEC optimizer

**31 December 2026. Scope:** simulated noisy circuit-level fixed-basis memory, Bell preparation, exact bounded posterior calculations, and conditional terminal outer-code composition. R5 remains the immutable reference; R4 remains the ideal endpoint-memory reference. Hardware reliability and arbitrary live quantum computation are not demonstrated.

## 1. Automation actually implemented and executed

The new trusted seven-track optimizer is a single fleet entrypoint (`optimizer/run_all.py`). Candidate generators feed data into scope-specific engines that evaluate and independently verify each candidate, then compare exact rational bounds or matched finite-sample error counts and deterministic resource metrics. Strict componentwise Pareto improvement is required for promotion; genuine accuracy/resource tradeoffs are retained separately. Failed verification rejects a candidate without aborting unrelated alternatives. Candidate source/configuration identities deduplicate work, SQLite transactions and exclusive writer locks fence competing attempts, and artifact hashes bind results. The provisional winner is compared to the original admitted baseline on a separate withheld-until-final seed; any regression rolls back. The pinned campaign closes at its finite search plateau or budget. This is engineered recursive optimization, not an unrestricted self-modifying agent or a proof of global optimum.

The full fleet completed **52 adapter calls (34 empirical runs, 18 deterministic receipt revalidations)**, 21 source-bound IDs, 19 distinct semantic configurations, 46 distinct semantic configuration/seed pairs, and five unique deterministic proof profiles. Same-seed replay and exact-proof revalidation are not additional independent physical observations. A second full invocation using retained checkpoint SHA-256 anchors reproduced all seven checkpoint hashes and issued **zero new completed evaluation calls**. Independent checks of actual geometry checkpoint resumption and synthetic interrupted/malicious/rollback fixtures passed. The source-version pins are deliberate; unreviewed changes cannot bypass them.

| Track | Automatic result |
|---|---|
| QEC geometry | Twisted HNF distance-5 promoted. Fresh final 1,506 → 842 block failures/64k each; 98 → 52 modeled physical slots for two logical lanes. |
| Noise-aware decoder | Fused exact order-3 kernel promoted, posterior mass and prediction hashes unchanged. |
| Syndrome extraction/quantum compiler | Distance-3 Bell extraction incumbent retained: some faster candidates failed strict strata checks. |
| Direct circuit certificate | Distance-41 terminal-focused tail promoted at unchanged physical resources. |
| Direct risk/resource frontier | Distance-51 admitted as a tradeoff, not a strict resource-preserving replacement. |
| Conditional composition | R5 stricter profile retained. Relaxed lower-cost alternative remains a scoped frontier. |
| Joint geometry/native extraction/posterior | Twisted distance-3 correlated decoding promoted, fresh 6,619 → 4,314 block failures/100k; 34 → 20 slots. Exact multi-observable posterior remains a higher-compute challenger. |

## 2. Most significant new exact circuit bound

For independent categorical Pauli faults at probability .001 per physical gate/reset/readout/idle TICK and equally noisy **native RX/MRX** operations, separate destructive X and Z terminal-memory experiments, and the specified projected integer-weight matching decoder:

| Candidate | Upper bound over 10M logical memories, both basis profiles (probability) | Percentage | Modeled physical wires for one basis configuration |
|---|---:|---:|---:|
| R5 d41 | 3.534789766645214e-5 | 0.003534789766645214% | 33.61 billion |
| R6 d41 | 1.2129944627494155e-5 | 0.0012129944627494155% | 33.61 billion |
| R6 d51 | 6.300547854886302e-9 | 0.0000006300547854886302% | 52.01 billion |

R6 d41 improves the mathematical upper bound by **65.6841% on the identical circuit and decoder**, with no added resources. The exact finite path sum is unchanged; the terminal-specific 128-step continuation potential tightens the conservative residual bound. Both axes' terminal continuation vectors and 16-step norm were independently reconstructed using separate GMP code. This is tighter evidence, not a demonstrated change in the actual circuit error probability. D51 regenerates both actual graphs and executes the native proof, approximately 1,925x tighter than R6 d41 at additional width and rounds; it has not received a full independent large finite-transfer rerun. R6 d51 is about 5,610x tighter than R5 d41 and still 6.30e14 times above the requested **1e-23 dimensionless probability (1e-21%)**. No extrapolation to that target. The aggregate bound uses a union over the separate basis profiles; no cross-memory independence assumption is required for that union.

## 3. New geometry, decoder and compiler experiments

Geometry: a tilted periodic CSS checkerboard lattice with basis (d,1),(-1,d) for odd d has determinant d²+1; a nonzero lattice displacement has Euclidean norm sqrt((d²+1)(a²+b²)), and its diagonal-step systole is d. Exact ranks, logical pairing, code distance, and native circuit graphlike distance checked in supported instances. Geometry search screened 1,981 valid designs and rejected 99 invalid. This geometry is an engineering application of tilted toric geometry, not an established worldwide novelty.

Fresh same-distance matched study, 512,000 two-lane block shots, eight rounds, X/Z and p=.001/.005:

| Distance | Planar pair → twisted slots | Block failures (per design, 128k shots) |
|---|---:|---:|
| 5 | 98 → 52 (-46.94%) | 2,923 → 1,692 (-42.11%) |
| 7 | 194 → 100 (-48.45%) | 1,140 → 516 (-54.74%) |

These comparisons assume physically available periodic/twisted connectivity. Independent same-seed replay reproduced outputs and does not increase unique shot counts. D5 automatic fresh panel independently replays 1,506 → 842 failures at 64k per design. No extrapolated error certificate for high-distance tilted circuit.

Decoder: exact sparse coefficient fusion and unordered pair accumulation reduced sparse probes by ~25% and square products by 49.87%. Across 240k matched noisy shots of d5 memory and d3 Bell circuits, posterior mass hashes and all decisions were identical to R5 fast. Inclusive measured runtime 2.26–2.36x faster on the tested machine. This is compute efficiency, not lower logical error by itself.

Extraction: moving disjoint MR/MRX and transversal CNOT into a shared tick reduces d5 Bell schedule 51→50 ticks and idle locations 1,218→1,120; 1,625 CX unchanged. A 500k total held-out modeled panel had pooled errors per 100k baseline47, fused43, early55, late33, both37; per-axis differences prevent an unconditional win. The d3 automatic optimizer retained its incumbent, rather than promote a configuration that regresses in any stratum.

Joint: 400k distinct two-lane block shots at d3, eight rounds, X/Z, p=.001/.005. Same twisted circuits with a four-logical-state joint order-3 decoder gave 7,943/200k vs 8,639/200k for correlated matching, and 12,975/200k for planar correlated baseline. Twisted uses 20 slots vs34. ~12x classical time compared with correlated matching alone; exact posterior has a bounded order-three model and d5 detector count is unsupported. Thus this is a measured frontier, not a universal Pareto improvement. Automatic fresh admission selected twisted correlated (4,314 vs6,619/100k, -34.82%).

Composition: exact all-six-profile restricted packing retained R5 refined conditional inner-slot profile of 3,846,542,264 and upper 3.916620446446571e-24 probability. Lower-cost conditional 3,845,162,586 slots, refined upper 9.445783685099098e-24 (1.55% tighter than previous corresponding relaxed certificate), does not dominate stricter R5. The outer codeword preparation and terminal classical recovery remain ideal/unpriced; neither is full live-state fault tolerance.

## 4. Ten trillion mutually exclusive virtual work partitions

Actual original d31 X fault-location catalogue: 333,218 physical locations, sizes 1/3/15 with counts 62,402/155,496/115,320. Exact distinct unordered fault patterns across two and three **different** physical locations, including categorical alternatives:

- pairs: 2,550,826,553,617
- triples: 1,920,488,173,550,367,328
- combined: 1,920,490,724,376,920,945
- exactly 10,000,000,000,000 disjoint half-open rank intervals, 724,376,920,945 of size192,050 and the remaining9,275,623,079,055 of size192,049.

Rank/unrank and shard owner CLI map intervals to actual physical instruction locations and fault alternatives. 15,038 rank/unrank controls, 5,004 shard boundaries, tiny full 496-pattern exhaustive control; independent power-sum combinatorial arithmetic and boundaries. **12 selected actual two/three-location patterns** across six virtual shards were injected and replayed; 30 component single-fault signatures were also replayed, all full patterns agreed with signature XOR, zero observed logical failures for these 12 controls. This does not claim that every pattern was executed or error-free. Six real research workers and a coordinator executed the actual campaign. Ten trillion is a mathematical partition count, not a count of physical LLM agents, computational executions, or verified full-domain tests.

## 5. Reproduction and immutable evidence

Use the previously supplied R5 restore archive, SHA-256 `df3f44dfb60df2e3295e0cf06010abc3d8599b4cb5e53446bceb7925e9484a11`, restoring its sibling directories and pinned dependencies. R6 is a separate delta bundle. Current checkpoint identities pin absolute source paths; mount/restore original workspace and dependencies for exact resume. From `qos-nexus-qec-r6/optimizer`, run:

```
python run_all.py --anchors fleet-anchors.json --parallel 2
python partition.py
python shards_cli.py --shard 0
python shards_cli.py --replay
python test_engine.py
```

The anchor file must be retained/trusted independently; local database plus local anchor alone is not a defense against coordinated tampering. An unanchored resume independently re-verifies saved evidence before reuse. Code revision requires verified lineage and a fresh evaluation panel, not editing an old identity or reusing its disclosed holdout. See optimizer README and lineage status in the final archive.

Evidence pins:
- R5 certificate summary `9edd34358f0ecccdd8d3a480b631eb0c51456febc26f3e3f1d385e65fe45c349`
- R6 fleet receipt `78b71db0ef4fac06b35203a6fd0aeb8f802ff3ea3c85c5c4a2791a56162d15b7`
- R6 direct certificate summary `c6df820ff360119676e8612cbf26b3039ec538441cb131d14a1d700960ec826b`
- Geometry receipt `5234e137f895a2e489909bbd33cc67ec7d9c19baa22dd3d9c42742bdf2ceaee7`
- Decoder receipt `36aae0a0a9b89a51666c4faa83f3ccbda03fe56cb0a61583d57185da42aef9a2`
- Extraction receipt `19668045ad4134a5675ffd86aff84575ccfd1ddb3b93e4e84ec452610cfa6cc0`
- Composition receipt `a23506611d09c5a0a09b133941de347fb31e83d7764ccdc623e4142892ceff7e`
- Joint receipt `b9417d56784cd72e7554553f101675076967a8fe82ba2e58265778b20ad67073`

## 6. Remaining research limits

The next optimization objective is an independently certifiable circuit model at significantly higher distance or a better geometry-based proof at lower overhead, plus real noisy outer-state preparation, repeated extraction, fault-tolerant logical gates, and explicit leakage/interlocation correlated noise. A hidden detector-silent logical fault gives a nonzero lower bound in an adversarial correlated model; no independent-location certificate establishes immunity to such faults. Physical connectivity, native operation rates, and timing must be measured on a physical device. No global optimum, physical hardware achievement, unrestricted LLM-to-QEC transfer, 64-qubit hybrid LLM improvement or competition-decoder improvement is claimed in this QEC-only increment. No repository push was performed.

## 7. Parent-anchored continuation across a source revision (additional implemented pilot)

The sealed fleet remains unchanged. A separate `lineage/lineage.py` CLI now demonstrates an explicit audited parent-to-child handoff for a trusted compatible adapter revision. It uses the parent checkpoint, receipt, independent verdict and source hashes; refuses changed/overlapping source or incompatible scope/resource contracts, old or derived-reused seeds, and initializes a child checkpoint using the parent's admitted incumbent rather than the original baseline. The new child uses a fresh development/holdout seed policy and reevaluates the inherited winner; no previous candidate jobs are replayed. The actual geometry pilot inherited `(w,h,s)=(26,1,5)`, evaluated its baseline on new seed bases 202701060101 and 202701060211 (861 and 852 failures/64k), stopped at a two-job budget, then resumed the same child checkpoint to evaluate the next alternative. The final child has four completed calls, two candidates, retains the inherited winner after strict comparison, and passes the independent checkpoint verdict. The parent checkpoint hash remained `8ff5daf3ec3bc53aa002abf8949a30d2e121cc7001549815166ffffeb3a230c5`. Repeated development replays are not considered new independent samples. This is a working reviewed handoff for compatible trusted adapters, not permission to migrate arbitrary changed mathematical models or a general source-code optimizer. The seven-track fleet receipt remains its original 52 calls; the four child calls are a separate continuation pilot.

Lineage summary SHA-256 `cdabc3881a61e3e3d95a78e9c112475ff5f03efa01c783ad77569f1a571e1dc6`; resumed alternative failed strict all-strata admission despite lower pooled counts (856 and829/64k), so the prior winner is preserved. Seven negative controls refused. The sealed seven-track independent audit manifest SHA-256 is `233b48d072bc40c82ff1794df1545e259a995ad10b6e279b7a46303675f5a399` (31 files, 16 receipts).

# AXIOM-LOOP R18: independently checked CPU-bounded OOD search experiments
Base local stage: 16427604105e9914e4ddf184c9ebcbb34368efd0; external NNPS interpreter: 128ef705dcb04acdaa6ebc88e61ed1a478aacb33. No remote write. Experimental patch, not promoted.

Actual LOOP C++ bridge, query pool selector, independent NNPS DSL and LOOP verifier were exercised on generated programs, not a language-model benchmark. The tests hide semantically consequential difference and rotate operations from development. Neither held-out truth nor judge labels enter candidate selection; at most two target observations are purchased by each baseline selector. Repair may restart using counterexamples and therefore costs more. Native modes 8/9/10 are experimental; default behavior remains unchanged.

* One-task 60ms deadline: 0/96 baseline vs 5/96 repair, exact paired p=.0625. Mean CPU exceeded cap; reject.
* Independent batch 65ms/task cap: 128 fresh tasks over two seeds. Plain 22, structural diversity 17, exact incumbent 24, geometry 33, random 30, counterexample repair 37. Average total CPU per task in that order 68.594,59.063,36.201,48.646,50.410,76.920 ms. Geometry vs plain gained13/lost2; p=.007385. Plain exceeded frozen cap and geometry had only 3 additional solves over random; no superiority admission. Repair too costly.
* Exact score/sort acceleration mode10: fresh 96 tasks, 3 interleaved repetitions, exact same steps/joins/fits; median aggregate end-to-end CPU speedups 0.848x developmental,0.897x rotate,1.277x difference; no universal speed admission.

No benchmark winner is promoted. Incumbent stage defaults remain authoritative. Hidden-family tests are generated finite list DSL workloads, not independent broad mathematical discovery or recursively improving AI. Deadline measured CPU not wall latency, native cap approximate; startup costs matter. Receipts include preregistration and selection, per task outcomes and counterexamples. All experimental paths must remain opt-in.

Reproduce from repository base with pinned interpreter clone at ../loop-r18-nnps: `PYTHONPATH=.:../loop-r18-nnps/src AXIOM_LOOP_NNPS=../loop-r18-nnps python scripts/bench_r18_batch_ood.py` (timing outcomes machine dependent), similarly bench_r18_cpu_ood.py and bench_r18_exact_rank.py.

The public-safe cross-project evidence registry is included as `AXIOM-R18-public-evidence-registry.zip`; it contains source, 17 tests, an integrity manifest, and an evidence index without private Library IDs.

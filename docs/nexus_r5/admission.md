# R5: transitive custody and independent release admission

An R4 worker verdict is local: `Ledger.accepted(child)` can remain true even when a parent acquires a negative review. R5 evaluates the entire source DAG at a SQLite-consistent read-only snapshot pinned by an external tip. It verifies each evidence identity, rejects missing/duplicate parents and cycles, and propagates adverse or absent approval forward. The original local API is retained for compatibility; R5 admission uses the transitive API instead.

For node v, define A(v) = (a pass exists AND no fail exists) AND the conjunction of A(u) for every direct source u. A topological traversal computes A in O(V+E); by induction over that order, A(v) is equivalent to local approval of every ancestor including v. A finite sample is not the reason for the theorem. A cycle refuses rather than relying on arbitrary traversal order.

A separate run verifier checks externally supplied manifest/report hashes and ledger tip, exact planned study IDs and claims, artifact digests, ancestry and all study rows. This detects changes to the archive and late upstream disagreements, but does not authenticate whoever supplied the trusted anchor or independently prove each scientific claim. No automatic benchmark promotion.

Actual R4 published archive replay: six public studies and one private native study with all 13 bound output files were admitted using report/manifest bytes from the independently fetched exact R4 GitHub commit. The historical model archive was explicitly refused as a **complete artifact closure** because the delivered ZIP deliberately excluded the restored input tree; its ledger graph itself passed. Two controlled late-negative reviews on copies of the real R4 ledger showed local acceptance of downstream units 407 and 408 was misleading, and the R5 transitive gate refused both. Both stale anchors, a modified receipt and a modified artifact were refused. No original archive was altered.

For all 1,024 ordered five-node DAGs and 243 verdict assignments each, the independent bitset fixed-point ancestor oracle agreed with all 248,832 actual transitive verdict vectors. A 4,096-node graph with 32,732 edges required 4,096 node visits (exactly 8,390,656 node visits for independent traversal from each root); this is a graph-operation comparison, not a measured runtime speedup. The graph count is not a number of AI agents.

`python -m axiom_loop.nexus.admission_r5_study <authorized-extracted-R4-bundle> runs/nexus-r4 <output.json>` reproduces the archive and exhaustive checks.

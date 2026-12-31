# AXIOM-QOS R4: incremental proof and externally anchored reopen

Independent additions over frozen R3 (no edits to R3).

## Exact incremental component certificates

For each maximal classical segment between exact unchanged opaque gates,
form the undirected support graph whose edges come from **both source and
candidate** gate supports. Every gate belongs to exactly one connected
component. Components act on disjoint physical wires, hence commute and
their exact basis-permutation equality implies global equality for arbitrary
dirty states and coherent superpositions. A candidate that introduces a
cross-region dependency merges the affected source regions before checking.
The ordered measurement list, physical width and opaque gate sequence are
preserved; opaque gates remain conservative literal barriers.

```python
from incremental_proof import certify, digest
cold = certify(source, candidate)
expected = digest(cold)  # pin externally after independently verified result
warm = certify(source, candidate, prior_certificate=cold,
               trusted_prior_sha256=expected)
```

- A region whose canonical local gate lists are literally equal needs no
  ANF expansion and is represented by its source/candidate content digests.
- Changed regions receive exact local R3 sparse Boolean ANF proofs, not a
  random or probabilistic equivalence check. Sorted physical-wire relabeling
  is a bijection to the local proof domain, so repeated identical local
  computations can reuse a certificate.
- Within one call, independently verified identical local proof IDs can be
  reused immediately. Across calls, reuse is allowed only if the caller
  supplies an externally trusted prior certificate digest. Without it, old
  proof objects are ignored and fresh local proofs are made from actual
  gates. Wrong pinned digest, proof or verifier version is refused.
- The certificate records actual region ownership, all gate counts, opaque
  barriers, local source/candidate hashes, proof IDs, fresh/trusted/same-run
  reuse counts, literal identities, and fresh vs logical ANF work.
- The verifier uses the frozen R3 proof bounds plus cumulative fresh ANF
  work and component count cap. Component count overflow can use full exact
  R3 proof as an explicit fallback (with partial wasted work counted);
  semantic mismatch or other proof budget refusal cannot become success.
- The circuit input cap remains 3 million gates. Ten-million physical-wire
  arithmetic programs are still composed from exact disjoint verified
  templates by the parent, not expanded into this input cap.

## External trusted anchor

```python
from checkpoint_reopen import issue_anchor, reopen
issued = issue_anchor(source, candidate, r3_receipt, sealed_sqlite_path)
# Store issued["anchor_sha256"] in a separate trusted channel/store.
# Later, load anchor JSON and expected SHA from that trusted store:
warm = reopen(source, candidate, r3_receipt, sealed_sqlite_path,
              anchor=issued["anchor"],
              trusted_anchor_sha256=externally_pinned_sha)
```

Anchor issuance fully replays R3 independent original-to-selected and
accepted journal proofs, then binds a fresh exact component certificate
(or a separately externally pinned valid one). It binds source/candidate
canonical hashes, ordered measurements, width, metrics, entire receipt SHA,
journal chain head, cursor, lineage, state, sealed database byte SHA and
size, R3 semantic and engine code identity, R4 proof and reopen identity.
The database must be a closed/sealed SQLite snapshot; a nonempty WAL is
refused. File stat and WAL checks bracket byte hashing. Caller should
enforce immutable sealed storage; file-stat checks are not protection
against a malicious concurrent filesystem owner.

A warm reopen compares the **externally pinned** anchor digest and every
bound field including exact sealed DB bytes. This is a byte-integrity and
identity operation, not a newly executed proof; it reports
`anf_recomputed=False, new_anf_work=0`. It does not execute any optimizer
pass. Missing trusted digest uses full R3 proof regardless of a supplied
anchor. Mismatch refuses; it cannot silently declare trusted warm reuse.

Neither a self-calculated digest from the same untrusted object nor an
unanchored cache establishes provenance. The trusted external pin must be
from a previous independently verified issuance, stored outside the
untrusted checkpoint/anchor. No signature, notarization, hardware
attestation, or malicious host compromise protection is claimed.

## Reproduction

```sh
qos100k/venv/bin/python -m pytest -q qos-r4/proof/test_incremental.py
python qos-r4/proof/benchmark_proof.py primary
python qos-r4/proof/benchmark_proof.py heldout
```

The benchmark copies the frozen R3 journals into its own work directory
before any R3 verification call and checks copied sealed database SHA
against the original. It compares full R3 run(max_new_passes=0) against
R4 externally anchored reopen on the same in-memory source/candidate,
alternating order. Cold anchor issue is timed separately. Cold and trusted
warm component certificates use the same actual 100K circuit pairs.
No new optimizer transformations or gate reductions are claimed by this
proof track.

Five regression groups cover partial changed-region reuse, union ownership
with newly introduced candidate links, opaque/measure/width/phase
alterations, same-run relabel reuse, full fallback and resource refusal,
120 random six-wire circuits with all 64 arbitrary dirty assignments,
tampered prior/receipt/token/checkpoint/WAL, and unanchored full proof.

## Actual original-source checkpoint results

| Frozen 100K journal | Fresh exact regions | Prior trusted regions reused | Cold ANF work | Warm fresh ANF work | R3 full reopen median | R4 trusted warm median | Reopen ratio |
|---|---:|---:|---:|---:|---:|---:|---:|
| Primary | 1,171 | 1,171 | 31,125,610 | 0 | 19.129 s | 2.559 s | 7.475× |
| Heldout | 1,159 | 1,159 | 28,999,716 | 0 | 18.998 s | 2.284 s | 8.317× |

Two matched alternating full/warm observations per workload, in concurrent
host benchmark processes. Raw timings in benchmark JSON. The separate
component-level cold/warm runs took 16.700/9.580 s (primary) and
16.190/9.532 s (heldout); warm partitions still read and hash all gates.
Cold issuance (full independent R3 proof, already computed local certificate)
took 38.147 and 37.481 s respectively. No new optimizer attempts and no
change to selected circuit/gate counts. The reported speed is checkpoint
verification wall time with previous trust, not a quantum runtime speedup.

Expected external pins from this independently verified issuance:
- Primary: bc806a21390c6c84cd93e8509c4460325993b53b16d20adcae2e1bb10c5c3651
- Heldout: cb3c7311d095e91e2a2858124e19181ae0c1be169d79de0036e5d80ea25d1d69

These pins are shown here for reproducible evidence; a deployed trust
store must itself be independently controlled, not reside inside the
untrusted checkpoint. The output anchor JSON does not grant itself trust.

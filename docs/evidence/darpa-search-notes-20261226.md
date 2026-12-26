# DARPA patent search for the AXIOM research portfolio
**Search date:** 2026-12-26 (Europe/Berlin)

## Scope and evidence

This is a first funding-verified research catalog for civilian STEM and the five repositories: AXIOM-LOOP, APEDP (science), SCIENTIA-X (non-neural-program-search), AXIOM-GTC, and MAG-GRAV, along with AXIOM-Q. It is not a complete census of DARPA-supported patent families.

The accompanying CSV contains 79 distinct publication identifiers: 44 US grants, 31 US published applications, and four international published documents (including one corrected publication). Seventy-five documents explicitly acknowledge DARPA support in the text, and four contain a recorded DARPA confirmatory license. A license should not be equated to ownership. The original source documents are linked per row. Award identifiers are transcribed as displayed or marked as not captured. An award's actual funding history and current legal status were not independently checked. Related grants, applications and continuations may belong to the same patent family.

Each record has an editorial repository mapping and suggested research use. P0 (31) identifies the closest matches to existing mathematical discovery, scheduling, compilation and verification workstreams. P1 (30) identifies useful supporting methods. P2 (18) identifies longer-horizon or broader STEM comparisons. These rankings represent research judgment rather than patent validity or performance findings.

## Live Google Patents discovery queries

The result counts below were observed in the public search interface with country US and deduplication by family selected. Counts are approximate and the search index can return background references and false positives.

| Search | Approximate displayed matches |
|---|---:|
| Exact agency name | 10,401 |
| Scientific discovery and formal reasoning | 80 |
| Quantum and reversible computing | 108 |
| Tensor, sparse arithmetic and acceleration | 649 |
| Material physics and precision measurement | 334 |
| Sum of four topical queries (overlapping, not unique) | 1,171 |

Exact search strings:

```text
"Defense Advanced Research Projects Agency" country:US

("Defense Advanced Research Projects Agency" OR DARPA OR "Advanced Research Projects Agency") ("scientific discovery" OR "symbolic regression" OR "program synthesis" OR "formal verification" OR "theorem proving" OR "hypothesis generation" OR "automated reasoning") country:US

("Defense Advanced Research Projects Agency" OR DARPA OR "Advanced Research Projects Agency") ("quantum computing" OR "quantum compiler" OR "reversible circuit" OR "quantum error correction" OR "quantum circuit") country:US

("Defense Advanced Research Projects Agency" OR DARPA OR "Advanced Research Projects Agency") ("tensor" OR "matrix multiplication" OR "sparse matrix" OR "arithmetic optimization" OR "polyhedral compilation" OR "computing accelerator" OR "processing in memory") country:US

("Defense Advanced Research Projects Agency" OR DARPA OR "Advanced Research Projects Agency") ("gravimeter" OR "magnetometer" OR "superconducting magnetic bearing" OR "metamaterial" OR "magnetization dynamics" OR "energy harvesting" OR "optomechanics") country:US
```

[Google Patents](https://patents.google.com/)

The discovery-search CSV export timed out. The accompanying catalog was assembled from individual document search results and funding statements, not from a complete result export. It also includes some international documents found in individual patent searches. No classified or unpublished records were retrieved. No GitHub repositories were modified.

## Public patent corpus and remaining work

- [USPTO PatentsView data](https://www.uspto.gov/ip-policy/economic-research/patentsview/data): US grants since 1976 and published applications since 2001. The official data portal indicates a MyUSPTO login is needed.
- [USPTO methodology](https://www.uspto.gov/ip-policy/economic-research/patentsview-methodology): information on identifying government interests and contracts.
- [PatentsView snapshot documentation](https://github.com/filipinascimento/PatentsView_Snapshots): explains grant and pre-grant raw government-interest, parsed government organization, and contract reference tables. The dataset itself was not downloaded.
- [FedInvent DARPA analysis](https://fedinvent.substack.com/p/the-enigmatic-state-of-darpa-ip): reports 4,637 grant/contract references and 1,516 distinct identifiers in its 2016–2025 analysis, including unresolved identifiers. Those numbers count funding references, not unique patents.
- [Espacenet](https://worldwide.espacenet.com/) and [PATENTSCOPE](https://patentscope.wipo.int/): international family discovery.

A corpus-level follow-up would join historical and current agency names with contract award and government-interest data, resolve indirect funding, group patent families, filter civilian STEM relevance, verify record provenance, and expand historical and international coverage. Program and family links should be checked independently. The 79 records are a starting point for that process.

## Research acceptance approach

For all repositories, study published ideas and establish original implementations and independent evidence. Review legal status, claims, jurisdiction and licensing before implementing or commercializing a patented method. A published patent does not establish correctness or validate a reported performance gain.

For AXIOM-Q R6, retain the full decoder workspace, total gate cost, mathematical equivalence and benchmark score as separate acceptance measures. Fault-tolerant logical-to-physical overhead is a separate research metric. For MAG-GRAV, prioritize conventional laboratory metrology, energy and momentum balance, and uncertainty estimates. Gravity measurement and magnetic bearing technologies do not establish self-contained levitation or gravitational modification.

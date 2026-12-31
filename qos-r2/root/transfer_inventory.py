"""Historical documentation inventory and explicit transfer admission ledger.
This screens named revision documents and binds the actual evidence used.
It does not equate document presence with exhaustive application of every historical patch."""
from pathlib import Path
import json,re,hashlib,sys
def sha(f):
 with open(f,'rb')as a:return hashlib.file_digest(a,'sha256').hexdigest()
repo=Path(sys.argv[1])if len(sys.argv)>1 else Path('qos-repo')
root=Path(__file__).parent.parent
F=[
('linear-rank','Shared control rank, transvections, parity-frame basis changes','applied','compiler/output/primary-v3-receipt.json','compiler/output/heldout-v3-receipt.json','Exact fixed reversible maps, minimum nonlinear count retained; no arbitrary quantum lower bound.',['AXIOM_GEO_R2.md','AXIOM_R39_WIRE_FRAME.md','nexus_r6/geometry.md']),
('phase-chart','Phase polynomials, dual chart and affine transport','applied','phase/100k-chart.json','phase/10m-chart.json','All-H state preparation only; full dirty-input unitary is NOT equivalent to shortened state-specific chart.',['AXIOM_R46_CROSS_REPOSITORY_DECISION.md','AXIOM_R39PLUS_PARTIAL_SHTUKA_BRIDGE.md','AXIOM_GEO_R11_CONTEXTUAL_SYNTHESIS.md']),
('graph-schedule','Parallel scheduling, commuting gate order and reaction depth','applied','stabilizer/balanced100k-z.json','stabilizer/balanced10m-z.json','All-to-all logical depth; no hardware routing guarantee.',['AXIOM_IR_R4_REACTION_DEPTH.md','AXIOM_R39PLUS_LINEAR.md']),
('field-rank','Finite-field tensor rank42 and reversible parity-walk fusion','applied-new-kernel','root/field100k.json','root/field10m.json','Separate full-width GF4096 multiplication workload transfers literal archived R13 kernel; no rank42 global lower bound.',['AXIOM_R51_ARITHMETIC_FRONTIER.md','AXIOM_R52_BLOCK_AND_ORBIT_FRONTIER.md','AXIOM_GEO_R2.md']),
('field-inversion','Tower norm, reciprocal/Frobenius, projective scalar and dirty inverse-XOR','not-directly-applicable',None,None,'Current released QOS workloads have no GF4096 inverse or DQI rational decoder; no gate savings imported. GF4096 multiplication is tested separately.',['AXIOM_GEO_R10_CONSUMING_INVERSE.md','AXIOM_R41_RECIPROCAL_RETIREMENT.md','nexus_r6/quantum.md','langlands_ccx/README.md']),
('polynomial-toom','Toom evaluation/interpolation, structured Sylvester and quotient heads','not-directly-applicable',None,None,'Current graph, Clifford, shared-control and fixed phase workloads contain no polynomial quotient or decoder preweight step. Exact previous results remain pinned.',['AXIOM_GEO_R9_DYNAMIC_QUOTIENT.md','AXIOM_GEO_R13_RESIDUAL_CHART.md','decoder_structural_r3/README.md']),
('measurement-uncompute','HMR, clean-lifetime retirement, exact phase debt','applied-new-kernel','root/hmr100k.json','root/hmr10m.json','Optional clean AND ancilla cubic compute-use-uncompute, exact Kraus proof. Not inserted into R1 primary circuits or generic mid-circuit backend.',['AXIOM_IR_R4_MEASUREMENT.md','AXIOM_R38_LIFETIME.md','langlands_ccx/README.md']),
('pivot-liveness','Scratch rematerialization/dirty carry, in-place geometry','partial','tensor/receipt-rank2.json','tensor/receipt-rank2.json','Tensor representation bond/array storage reduced; actual hardware scratch qubits and old decoder width unaffected.',['AXIOM_R40_REMATERIALIZATION.md','AXIOM_GEO_R8_NONLINEAR_CHARTS.md','AXIOM_IR_R3.md']),
('gauge-quotient','Classical gauge/mask symmetry, contextual zero/refusal','applied-analogue','root/gauge100k-full-cubic-chain-control.json','root/gauge10m.json','Different exact Pauli phase gauge (not literal DQI mask interpolation); tail quotient only where no cubic support, pure 100K has no such tail.',['decoder_gauge_r2/README.md','AXIOM_R39PLUS_CLASSICAL_CLEANUP.md','AXIOM_STEM_REPRESENTATION_R10.md']),
('tensor-compression','Exact tensor geometry, low-rank contraction, finite template memo','applied','tensor/receipt-rank2.json','tensor/receipt-rank2.json','Same state and transcript, max bond4→2; logical storage not process RSS.',['AXIOM_GEO_R1.md','AXIOM_ABSOLUTE_GEOMETRY_R1.md','AXIOM_ABSOLUTE_GEOMETRY_R2.md','AXIOM_PARTIAL_BRIDGE_SWARM100000000000.md']),
('observable','Heisenberg backward observable, selective representation','applied','root/gauge10m.json','oslayer/results/compact-r2-study.json','Exact specified Pauli expectations, compressed matrix transfer; not generic sampling.',['decoder_structural_r3/README.md','AXIOM_Q_R27_MEASURED_TERMINAL_PROJECTION.md']),
('classical-dce','Classical DCE, provenance, resource caching','applied-analogue','oslayer/results/runtime-r2-study.json','oslayer/results/compact-r2-study.json','Immutable circuit blobs and replay-safe cache; payload/verification scope distinct from deleting quantum gates.',['AXIOM_R39PLUS_CLASSICAL_CLEANUP.md','decoder_gauge_r2/low-memory.md','decoder_structural_r3/README.md']),
('qec','Decoder geometry, exact error bound, tie resolution','applied','qec/tiebound_receipt.json','qec/tiebound_receipt.json','Same phenomenological data/readout memory model; new randomized secondary matching, bound averages over it.',['AXIOM_QDC_R1.md','AXIOM_QDC_R4.md','AXIOM_VIRTUAL_PORTFOLIO_R4.md']),
('recursive','Recursive refeed, fail-closed admitted candidates','applied','compiler/refeed.log','compiler/output/mixed-10m-native.json','No strict improvement on admitted repeating compiler refeed, bounded plateau not unrestricted optimality.',['AXIOM_GEO_R6_CONVERGENCE_LOOP.md','AXIOM_FLEET_CONVERGENCE_R7.md','nexus_r6/admission.md']),
('symmetry','Orbit/cache equivalence and exact bitplane reuse','applied','stabilizer/ablation-new-z.json','oslayer/results/compact-r2-study.json','Actual complete outputs sampled for explicit runs; proof cache reuse never called a fresh native run.',['AXIOM_R52_BLOCK_AND_ORBIT_FRONTIER.md','nexus_r6/partition.md']),
('semilinear','Frobenius/absolute-shtuka-inspired coordinate certificate','partial',None,None,'Coordinate transport, tensor ring and exact invariants reused. No direct absolute shtuka theorem or universal Langlands proof needed or claimed; GF(2) Frobenius identity yields no direct nonlinear gain.',['AXIOM_LANGLANDS.md','AXIOM_STEM_ABSOLUTE_GEOMETRY_R7.md','AXIOM_R39PLUS_PARTIAL_SHTUKA_BRIDGE.md']),
('qubit-count','Width lower bounds, narrower physical layouts','not-directly-applicable',None,None,'The declared used 100K/10M wire width is preserved rather than dropping wire labels. Bounded representations reduce storage/depth, not quantum wire count.',['AXIOM_IR_R4_INTEGRATED.md','AXIOM_R38_LIFETIME.md']),
('model','Hybrid LLM training/ranking, stochastic recoder','out-of-scope',None,None,'Not a quantum-circuit reduction for these fixed QOS machine state workloads. Preserve independent model baseline.',['nexus_r6/learning.md','decoder_structural_r3/README.md']),
]
# Exact pin of reviewed named historical docs. Additional document discovery
# provides an inventory only, not a claim that every implementation was executed.
rows=[]
for name,title,status,a,b,note,files in F:
 pins=[]
 for p in files:
  f=repo/'docs'/p
  if not f.exists():
   # One historic document used hyphenated naming.
   if p=='AXIOM_Q_R27_MEASURED_TERMINAL_PROJECTION.md':f=repo/'docs'/'AXIOM-Q-R27-measured-terminal-projection.md'
  if not f.exists():raise FileNotFoundError(f)
  pins.append({'doc':str(f.relative_to(repo)),'sha256':sha(f),'headings':re.findall(r'^#{1,3} .*$',f.read_text(),re.M)[:8]})
 obs=[]
 for x in (a,b):
  if x:
   path=root/x
   obs.append({'path':x,'present':path.exists(),'sha256':sha(path)if path.exists()else None})
 rows.append({'family':name,'description':title,'status':status,'evidence':obs,'scope':note,'historic_docs':pins})
allpaths=[f for f in (repo/'docs').rglob('*.md')if re.search(r'AXIOM|nexus_r[1-6]|langlands_ccx|decoder_(gauge|structural)',str(f.relative_to(repo/'docs')),re.I)]
out={'scope':'Taxonomy of reduction methods at R1 through current named historical documentation, since revisions span multiple branches. File inventory not all source changes; explicitly scoped application/analogue/new kernel/refusal.','historical_document_inventory_count':len(allpaths),'reviewed_distinct_doc_pins':len({p['doc']for r in rows for p in r['historic_docs']}),'families':rows,'doc_inventory':[{'path':str(x.relative_to(repo)),'sha256':sha(x)}for x in sorted(allpaths)]}
(root/'root'/'transfer-ledger.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items()if k not in ('families','doc_inventory')})

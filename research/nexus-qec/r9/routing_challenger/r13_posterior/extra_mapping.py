"""Both remaining Pareto-admissible mapped 144-ECR neighbors from previous
frozen resource search. Re-lower with actual exact R13 lower + exact local
Clifford 2q pass. Select only on full nominal model Bayes X/Z nonregression;
no holdout labels. All use the same R9 calibrated ASAP contract.
"""
from pathlib import Path
import ast,json,sys
from collections import Counter
import numpy as np
from qiskit import QuantumCircuit,qpy
from physical_search import route_network,resources,model,LABELS,read_binary,native,convert,network,check_target,build_target,require,gate_stream,source_path
from topology import template,append_h,compact_single_qubit,interactions,bridge
from export import qiskit_circuit
from snapshot import GATES,QUBITS,NUM,audit_counts
from scientia_x.hardware_parity_tree import route_star,groups,linear
from apedp_dyn.nexus_hardware_r13 import verify_block
import snapshot as snap
out=Path(sys.argv[1]);prior=Path(sys.argv[2]);candidate=Path(sys.argv[3])
r13=snap.HERE.parent/'r13';jpath=r13/'joint_search.py'
tree=ast.parse(jpath.read_text());node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='lower')
exec(compile(ast.Module(body=[node],type_ignores=[]),str(jpath),'exec'),globals())
defs=(prior/'r13_exact_blocks.py').read_text().split('results={}')[0]
exec(defs,globals());rewrite2=rewrite
pdefs=Path(__file__).with_name('full_posterior.py').read_text().split('results={}')[0]
pdefs=pdefs.replace('holdout=18623719','holdout=20176127')
exec(pdefs,globals())
net=route_network()
rows0=json.loads((candidate/'neighborhood3-results.json').read_text())['rows']
pinned=[r for r in rows0 if r['name'] in ('swap-1-2','swap-15-16')]
assert len(pinned)==2
baseline=json.loads((out/'results.json').read_text())
rr={};cache={}
for item in pinned:
    label=item['name'];rr[label]={}
    for b in 'xz':
        qc=lower(native(b,3),item['mapping'],net,item['policy'])
        q2,rec2=rewrite2(qc)
        r2=physical_metric(q2)
        assert r2['ecr']<=144 and r2['qubits']<=18
        src=stim.Circuit((snap.HERE.parent/'r13/binaries'/f'rot-13-0-0-{b}.stim').read_text())
        qc=q2
        c=convert(qc,src);ll,counter,n,o=signatures(c)
        mat,dec,dist=posterior(ll,n,o);margin=direct_marginal(ll,n,o,mat)
        del mat;gc.collect()
        rr[label][b]=dict(resources=r2,bayes=dist,direct_margin=margin,blocks=rec2,mapping=item['mapping'],decision_sha256=hashlib.sha256(dec.tobytes()).hexdigest())
        cache[(label,b)]=(qc,c,src,dec)
        print(label,b,r2,dist['modeled_bayes_failure'],flush=True)
        with (out/f'extra-{label}-{b}.qpy').open('wb') as f:qpy.dump(qc,f)
        (out/'extra-static.json').write_text(json.dumps(rr,indent=2)+'\n')
# Equal basis hard nominal risk constraint, equal physical resource cap,
# choose minimum sum risk. No holdout labels in selection.
ok=[label for label,r in rr.items() if all(r[b]['bayes']['modeled_bayes_failure']<=baseline['incumbent144-'+b]['bayes']['modeled_bayes_failure'] and r[b]['resources']['duration_ns']<=baseline['incumbent144-'+b]['resources']['duration_ns']+1e-6 and r[b]['resources']['idle_active_wire_ns']<=baseline['incumbent144-'+b]['resources']['idle_active_wire_ns']+1e-6 for b in 'xz')]
sel=min(ok,key=lambda label:sum(rr[label][b]['bayes']['modeled_bayes_failure'] for b in 'xz')) if ok else None
print('selected',sel,flush=True)
(out/'extra-selection.json').write_text(json.dumps(dict(selected=sel,admissible=ok),indent=2)+'\n')
if sel:
    results={}
    for b in 'xz':
        qc,c,src,dec=cache[(sel,b)]
        with (prior/f'rot-13-0-0-{b}-exact3.qpy').open('rb') as f:q0,=qpy.load(f)
        c0=convert(q0,src);loc,_,n,o=signatures(c0);mat,d0,dist=posterior(loc,n,o);del mat;gc.collect()
        results[b]={'incumbent':sample(c0,q0,src,d0,b,'incumbent144'),'candidate':sample(c,qc,src,dec,b,sel)}
        (out/'extra-holdout.json').write_text(json.dumps(results,indent=2)+'\n')

"""Fresh resource-gated comparison of remapped R13 circuits vs exact 144.
Freeze Pareto candidates from neighborhood receipts before any noise. No
promotion based on historical R9 score. 135 resource-nonadmitted retained
as contrast arm. New untouched seed 10872713 in two models."""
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
out=Path(sys.argv[1]);prior=Path(sys.argv[2])
r13=snap.HERE.parent/'r13';jpath=r13/'joint_search.py'
tree=ast.parse(jpath.read_text());node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='lower')
exec(compile(ast.Module(body=[node],type_ignores=[]),str(jpath),'exec'),globals())
defs=(prior/'r13_exact_blocks.py').read_text().split('results={}')[0]
defs=defs.replace('seed=5832179+100','seed=10872713+100').replace('137247+int','137281+int').replace('seed=82177','seed=82199')
exec(defs,globals());rewrite2=rewrite
defs3=(prior/'r13_exact_3q.py').read_text().split('results={}')[0]
defs3=defs3.replace('seed=6946213+100','seed=10872713+100').replace('137251+int','137281+int').replace('seed=82179','seed=82199')
exec(defs3,globals());rewrite3=rewrite
net=route_network()
first=json.loads((out/'neighborhood-results.json').read_text())['best']
second=json.loads((out/'neighborhood2-results.json').read_text())
resource_row=next(r for r in second['rows'] if r['name']=='swap-13-14')
assert first['name']=='swap-3-7' and resource_row['x']['ecr']==resource_row['z']['ecr']==141
res={}
for b in 'xz':
    orig,src=read('rot-13-0-0',b)
    with (prior/f'rot-13-0-0-{b}-exact3.qpy').open('rb') as f:base,=qpy.load(f)
    base_m=metric(base)
    rows={};armlist={}
    for label,mapping in [('low-gate135',first),('resource141',resource_row)]:
        qc=lower(native(b,3),mapping['mapping'],net,mapping['policy'])
        q2,rec2=rewrite2(qc);q3,rec3=rewrite3(q2)
        r2,r3=metric(q2),metric(q3)
        # Predeclared rule: keep 3q only if its ECR, latency, idle, sites
        # are all no greater than q2 and strictly improves resource vector.
        choice='q3' if all(r3[k]<=r2[k]+1e-6 for k in ('ecr','asap_duration_ns','idle_active_wire_ns','used_qubits')) and any(r3[k]<r2[k]-1e-6 for k in ('ecr','asap_duration_ns','idle_active_wire_ns','sx_x')) else 'q2'
        chosen=q3 if choice=='q3' else q2
        rows[label]=dict(q2=r2,q3=r3,choice=choice,rec2=rec2,rec3=rec3)
        armlist[label]=chosen
        with (out/f'{label}-{b}.qpy').open('wb') as f:qpy.dump(chosen,f)
    # No noise used to select or change candidate. Test equal fresh budgets.
    row=dict(baseline=base_m,baseline_noise=evaluate(base,src,b),original=metric(orig),original_noise=evaluate(orig,src,b),rows=rows)
    for label,qc in armlist.items():
        row['rows'][label]['selected']=metric(qc)
        row['rows'][label]['noise']=evaluate(qc,src,b)
        row['rows'][label]['resource_pass']=all(metric(qc)[k]<=base_m[k]+1e-6 for k in ('asap_duration_ns','idle_active_wire_ns','used_qubits')) and metric(qc)['ecr']<base_m['ecr']
    res[b]=row
    print(b,{label:(r['selected'],r['resource_pass'],r['noise']) for label,r in rows.items()},flush=True)
(out/'remap-holdout.json').write_text(json.dumps(res,indent=2)+'\n')

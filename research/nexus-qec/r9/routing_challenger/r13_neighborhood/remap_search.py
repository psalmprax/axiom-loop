"""Reevaluate frozen R13 rotated-layout family with exact native 2q cancellation.
No sampled labels used in selection. Re-run actual lower function AST
only to avoid unrelated optional LDPC import; exact companion block verifier
and target checks still used.
"""
from pathlib import Path
import ast,json,sys,io,lzma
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
r13=snap.HERE.parent/'r13'
jpath=r13/'joint_search.py'
tree=ast.parse(jpath.read_text());node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='lower')
exec(compile(ast.Module(body=[node],type_ignores=[]),str(jpath),'exec'),globals())
# Use actual exact 2-wire candidate function, not reconstructed gate lists.
defs=(prior/'r13_exact_blocks.py').read_text().split('results={}')[0].replace('out=Path(sys.argv[1])','out=Path(sys.argv[1])')
exec(defs,globals())
net=route_network()
records=[]
for file in sorted((r13.parent/'evidence').glob('joint-training-*.json')):
    for row in json.loads(file.read_text()):
        if row.get('code') is None:records.append(row)
# 72? all selected rotated archive source candidates, ignore historical noise.
seen=set();rows=[];best={};bestm={}
for row in records:
    p=row['mapping'];policy=row['policy'];key=(tuple(p),policy)
    if key in seen:continue
    seen.add(key);r=dict(name=row['name'],mapping=p,policy=policy)
    try:
        # X/Z same physical routing interaction; first X screens resource count
        qc=lower(native('x',3),p,net,policy)
        raw=metric(qc)
        r['raw_x']=raw
        # The present candidate is 144 ECR, but allow wider gate envelope
        # before cancellation. Candidate still requires <=18 sites.
        if raw['used_qubits']>18 or raw['ecr']>216:
            r['refused']='static raw gate or footprint cap'
        else:
            qx,rx=rewrite(qc);mx=metric(qx);r['x']=mx;r['x_blocks']=rx
            if mx['ecr']<=144 and mx['used_qubits']<=18:
                qz=lower(native('z',3),p,net,policy)
                qz,rz=rewrite(qz);mz=metric(qz);r['z']=mz;r['z_blocks']=rz
                if mz['used_qubits']<=18 and mz['ecr']<=144:
                    k=(max(mx['ecr'],mz['ecr']),max(mx['asap_duration_ns'],mz['asap_duration_ns']),max(mx['idle_active_wire_ns'],mz['idle_active_wire_ns']))
                    if not bestm or k<bestm['rank']:
                        bestm=dict(rank=k,name=row['name'],mapping=p,policy=policy,x=mx,z=mz)
                        best={'x':qx,'z':qz}
    except Exception as e:r['refused']=str(e)
    rows.append(r);print(r['name'],r.get('raw_x',{}).get('ecr'),r.get('x',{}).get('ecr'),r.get('z',{}).get('ecr'),r.get('refused'),flush=True)
    (out/'remap-results.json').write_text(json.dumps(dict(rows=rows,best=bestm),indent=2)+'\n')
    for b,qc in best.items():
        with (out/f'remap-winner-{b}.qpy').open('wb') as f:qpy.dump(qc,f)

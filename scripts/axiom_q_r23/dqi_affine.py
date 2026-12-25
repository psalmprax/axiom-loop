"""Generate scaled legal domains independently of the compiler."""
import itertools,hashlib,json,sys,time
from pathlib import Path
import numpy as np
import kickmix as km
from dqi.verify_submission_dqi import FieldTables
from scientia_x.affine_conjecture import discover,tree_value
from axiom_loop.quantum.proof_phase import compile_affine
from axiom_loop.quantum.phase_lookup import compile_phase_lookup
from apedp_dyn.phase_contract import certify_phase

def legal_table(b,n):
    m=(1<<b)-1;F=FieldTables(km.GF2Field(b))
    anti=F.antilog;log=F.log
    # Distinct sparse error vectors: exact syndrome computed using independent
    # field reference multiplication, then packed in little-endian order.
    tab={0:0}
    for w in range(1,n//2+1):
        for pos in itertools.combinations(range(m),w):
            for vals in itertools.product(range(1,1<<b),repeat=w):
                s=[0]*n
                for j,v in zip(pos,vals):
                    for i in range(n):s[i]^=int(anti[(int(log[v])+j*(i+1))%m])
                key=sum(v<<(b*i) for i,v in enumerate(s));want=sum(v<<(b*j) for j,v in zip(pos,vals))
                if key in tab:raise ValueError('nonunique legal syndrome')
                tab[key]=want
    return tab

def main(b,n,trials):
    t=time.time();m=(1<<b)-1;table=legal_table(b,n);print('domain',b,n,len(table),flush=True)
    tree,search=discover(table,b*n,trials=trials)
    lines,res=compile_affine(tree,b,n,m)
    proof=certify_phase(lines,b*n,m*b,table)
    if proof is not None:assert proof['status'].startswith('EXACT'),proof
    # Baseline is previous R22 direct decision tree, not generic decoder.
    baseline,base=compile_phase_lookup(table,b,n,m)
    name=f'gf{1<<b}-n{n}'
    for label,program in [('affine',lines),('lookup',baseline)]:
        path=Path(f'r23/{name}-{label}.kmb')
        c=km.Circuit('\n'.join(program)+'\n');c.to_file(path,format='kmb')
        if label=='affine':
            assert c.num_qubits==res['qubits'];res['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();res['instructions']=len(c)
    # Mutate one phase condition to produce an actual adversarial witness.
    attack=lines.copy()
    i=next(i for i,s in enumerate(attack) if s.startswith(('NEG','Z ','CZ ')) and ' if b' in s and int(s.rsplit('b',1)[1])<m*b)
    attack.pop(i)
    mutation=certify_phase(attack,b*n,m*b,table)
    if mutation is not None:assert mutation['status']=='REJECT_COUNTEREXAMPLE',mutation
    rep=dict(scope=name,legal_syndromes=len(table),affine=res,baseline=base,proof=proof,mutation=mutation,search=search,seconds=time.time()-t)
    Path(f'r23/{name}.json').write_text(json.dumps(rep,indent=2));Path(f'r23/{name}-tree.json').write_text(json.dumps(tree))
    print({k:v for k,v in rep.items() if k!='search'},flush=True)
if __name__=='__main__':main(*map(int,sys.argv[1:]))

"""Independent exhaustive discrete-grid oracle for every fresh one-qubit case."""
import pathlib,json,numpy as np
p=pathlib.Path(__file__).parent
rows=json.loads((p/'receipt.json').read_text())['rows']
x=np.arange(256)*2*np.pi/256; a=np.cos(x[:,None]/2)+np.zeros((1,256));b=np.sin(x[:,None]/2)*np.exp(1j*x[None,:]);v=np.stack([a,b],axis=-1)
paulis=[np.eye(2),np.array([[0,1],[1,0]]),np.array([[0,-1j],[1j,0]]),np.diag([1,-1])]
out=[]
for case in [r for r in rows if r['width']==1 and r['sweeps']==1]:
    h=sum((k/1000*paulis[op] for op,k in case['terms']),np.zeros((2,2),complex))
    energies=np.einsum('abi,ij,abj->ab',v.conj(),h,v).real
    best=float(np.min(energies)); estimate=case['challenger'][0]/1e9
    assert abs(best-estimate)<=1e-9,(case['name'],best,estimate)
    out.append(dict(name=case['name'],grid_min=best,returned=estimate,difference=estimate-best))
res={'scope':'exhaustive independent 65536 parameter pairs per 1q case at one sweep','cases':len(out),'actual_parameter_pairs_tested':len(out)*65536,'max_absolute_error':max(abs(r['difference']) for r in out),'rows':out}
print(json.dumps({k:v for k,v in res.items() if k!='rows'},indent=2));(p/'grid_receipt.json').write_text(json.dumps(res,indent=2)+'\n')

from pathlib import Path
import sys,json,time,hashlib
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'stabilizer'))
from stabilizer_backend import _execute
from verify import verify_pinned_ghz,verify_two_ghz
def ghz(n,kind):
 g=[['H',0]]+[['CX',i-1,i]for i in range(1,n)]
 if kind=="GHZ_X":g += [['H',i]for i in range(n)]
 return dict(version="qos.circuit.v1",qubits=n,gates=g,measure=list(range(n)))
n=100_000;shots=8192
rows=[]
for basis,kind in [('z','GHZ_Z'),('x','GHZ_X')]:
 old=json.loads((P.parent/'stabilizer'/f'ghz-{basis}-receipt.json').read_text())
 t0=time.monotonic();r=verify_pinned_ghz(ghz(n,kind),kind,shots,old['backend_result']['seed'],_execute,old['backend_result'])
 assert r['passed'];r['elapsed_ms']=round((time.monotonic()-t0)*1000)
 rows.append(r);print(kind,'archived matched',r['confidence'],r['observations']['min_distribution_pvalue'],flush=True)
(P/'ghz-archived-independent.json').write_text(json.dumps({'passed':True,'scope':'independent invariant counting on exact deterministic reexecution of stored backend receipts','rows':rows},indent=2))
cases=[dict(kind=k,circuit=ghz(n,k),shots=shots,seed=s)for k,s in [('GHZ_Z',31122026111),('GHZ_X',31122026129)]]
fresh=verify_two_ghz(cases,_execute,pinned=True);assert fresh['passed']
(P/'ghz-fresh-independent.json').write_text(json.dumps(fresh,indent=2))
for r in fresh['receipts']:print(r['witness'],'fresh',r['confidence'],r['observations']['min_distribution_pvalue'],flush=True)

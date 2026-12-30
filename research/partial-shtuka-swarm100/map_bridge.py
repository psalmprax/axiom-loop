"""Transport all admitted source-local rewrites through exact fixed-Frobenius wrapper."""
import sys,json
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'tensor-refeed/native'))
from verify_tensor17 import K,sha,poly
p=Path(sys.argv[1]);o=Path(sys.argv[2])
plan=json.load(p.open());src=R.parent/'tensor-refeed/native/bridge-tensor17.kmb'
r=json.load(open(R.parent/'tensor-refeed/native/bridge-receipt.json'));assert r['source_sha256']==plan['source_sha256'] and r['candidate_sha256']==sha(src)
B=K(src);mapping=list(range(B.nq));loc=r['virtual_output_permutation'];prefix=r['prefix_quantum_CX']+r['prefix_classical_XOR']
for j in range(70):
 w=[x&0x7fffffff for x in B.regs[f'S{j}']]
 for i,q in enumerate(w):mapping[q]=w[loc[i]]
assert len(set(mapping))==B.nq
bounds=[p+prefix for w in plan['wins'] for p in (w['start'],w['end'])];rank=B.rank(bounds)
def mapped(ops):return [[g[0],*(mapping[q] for q in g[1:])] for g in ops]
cache={};wins=[]
for w in plan['wins']:
 u=w['unit'];a,b=w['start']+prefix,w['end']+prefix
 if u not in cache:cache[u]={s['id']:s for s in json.load(open(R/'input'/f'unit-{u:03}.json'))['windows']}
 old=cache[u][w['id']]['ops'];assert B.literal(a,b,rank)==mapped(old)
 wins.append({**w,'start':a,'end':b,'ops':mapped(w['ops'])})
out={**plan,'source_sha256':r['candidate_sha256'],'wins':wins,'wrapper_prefix_ops':prefix,'all_old_literals_exact_under_bijection':True}
o.write_text(json.dumps(out,separators=(',',':'))+'\n')
print('mapped',len(wins),'prefix',prefix)

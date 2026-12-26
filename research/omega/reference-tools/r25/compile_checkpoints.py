"""Compile legal-domain spectator compression on actual DQI windows.
Conservative: invariant support must be unwritten throughout the window;
omitted coordinates must never be operands, including phase/HMR operations.
All guarded and classical operations are preserved verbatim modulo wire relabeling.
"""
import concurrent.futures,hashlib,json,sys,subprocess
from pathlib import Path
import numpy as np
sys.path.insert(0,'r2')
from dqi_audit import parse
SRC='r2/dqi-optimized.kmb'; OUT=Path('r25/checkpoints')
NQ,NB,NR,CNT,REG,SEC=parse(SRC)
assert NQ==900 and not any(CNT[6:])
D={k:np.memmap(SRC,mode='r',dtype='u1' if k==1 else '<u4',offset=SEC[k][0],shape=(SEC[k][1]//(1 if k==1 else 4),)) for k in range(1,10)}
NAMES={0:'NEG',1:'POP_CONDITION',129:'PUSH_CONDITION',16:'Z',17:'X',32:'CZ',33:'CX',34:'SWAP',48:'CCZ',49:'CCX',50:'CSWAP',64:'BIT_STORE0',65:'BIT_STORE1',66:'BIT_INVERT',80:'HMR'}
def digest(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<22),b''):h.update(b)
 return h.hexdigest()
def op_counts(a,b):
 h=np.zeros(256,dtype=np.int64)
 for s in range(a,b,1<<22): h+=np.bincount(D[1][s:min(s+(1<<22),b)],minlength=256)
 k=np.arange(256)
 return [int(h[(k&48)==48].sum()),int(h[(k&48)==32].sum()),int(h[(k&48)==16].sum()),int(h[(k&64)!=0].sum()),int(h[(k&128)!=0].sum())]
def window(a,b,offset):
 c3,c2,c1,cbit,ccond=offset;out=[]
 for z in D[1][a:b]:
  z=int(z);base=z&127;k=(base&48)//16
  if k==3:q=tuple(int(D[j][c3]) for j in (2,3,4));c3+=1
  elif k==2:q=tuple(int(D[j][c2]) for j in (5,6));c2+=1
  elif k==1:q=(int(D[7][c1]),);c1+=1
  else:q=()
  bit=int(D[8][cbit]) if base&64 else None;cbit+=bool(base&64)
  guard=int(D[9][ccond]) if z&128 else None;ccond+=bool(z&128)
  out.append((NAMES[z if z==129 else base],q,bit,guard))
 return out
def support(p):return {x for m in p for x in m}
def parse_rel(s):
 out=[]
 for l in s.splitlines():
  i,q,n,*vals=map(int,l.split());p=set()
  for a in vals:
   m=[]
   while a:m.append((a&4095)-1);a>>=12
   p.add(tuple(m))
  assert len(p)==n
  out.append((i,q,p))
 return out
def basis_for(rel,touched,changed,limit,affine):
 cand=[p for _,_,p in rel if p and not support(p)&changed and max(support(p),default=-1)<NQ and all(len(m)<=(1 if affine else 2) for m in p)]
 forbidden={q for p in cand for m in p if len(m)==2 for q in m}
 eligible=set(range(NQ))-touched-forbidden
 basis={}
 for p in sorted(cand,key=lambda p:(sum(len(m)==2 for m in p),len(p),sorted(p))):
  p=p.copy()
  for q,r in basis.items():
   if (q,) in p:p^=r
  piv=sorted(q for q in eligible if (q,) in p)
  if not piv:continue
  q=piv[0]
  for a in basis:
   if (q,) in basis[a]:basis[a]^=p
  basis[q]=p
  if len(basis)==limit:break
 return basis
def render(op,q,bit=None,guard=None):
 return ' '.join([op]+['q'+str(x) for x in q]+(['b'+str(bit)] if bit is not None else [])+(['if','b'+str(guard)] if guard is not None else []))
def compile_one(g,ops):
 a,b=g['start'],g['end'];idx=g['index'];touch=set();changed=set();depth=0
 for op,q,bit,guard in ops:
  touch.update(q)
  if op in ('CX','CCX','X','HMR'):changed.add(q[-1])
  elif op=='SWAP':changed.update(q)
  elif op=='CSWAP':changed.update(q[1:])
  depth+=(op=='PUSH_CONDITION')-(op=='POP_CONDITION');assert depth>=0
 assert depth==0
 raw=subprocess.run(['r18/backwards2',SRC,str(a),'200000'],check=True,capture_output=True,text=True).stdout
 rel=parse_rel(raw)
 # Do not pay nonlinear costs when at least twelve affine invariants exist.
 basis=basis_for(rel,touch,changed,900,True)
 if len(basis)<12:basis=basis_for(rel,touch,changed,12,False)
 assert len(basis)>=12,(idx,len(basis))
 omit=set(basis);keep=[q for q in range(NQ) if q not in omit];mp={q:i for i,q in enumerate(keep)}
 assert not omit&touch
 enc=[]
 for q,p in sorted(basis.items()):
  assert (q,) in p and not support(p-{(q,)})&omit and not support(p)&changed
  for m in sorted(p-{(q,)}):
   enc.append(render({0:'X',1:'CX',2:'CCX'}[len(m)],m+(q,)))
 dec=enc[::-1]
 base=[render(*op) for op in ops]
 narrow=[render(op,tuple(mp[x] for x in q),bit,guard) for op,q,bit,guard in ops]
 stem=OUT/str(idx);stem.mkdir(parents=True,exist_ok=True)
 for name,lines in [('encode',enc),('decode',dec),('source',base),('reduced',narrow)]:
  (stem/(name+'.kmx')).write_text('\n'.join(lines)+'\n')
 (stem/'relations.tsv').write_text(raw)
 d={**g,'width':len(keep),'omitted':sorted(omit),'physical_to_original':keep,'constraints':{q:sorted(p) for q,p in sorted(basis.items())},'entry_ops':len(enc),'source_ops':len(base),'source_static_ccx':sum(x[0]=='CCX' for x in ops),'source_static_ccz':sum(x[0]=='CCZ' for x in ops),'roundtrip_ccx':2*sum(x.startswith('CCX ') for x in enc),'roundtrip_ops':2*len(enc),'phase_and_guard_ops_preserved':True,'hashes':{n:digest(stem/(n+'.kmx')) for n in ('encode','decode','source','reduced')}}
 (stem/'manifest.json').write_text(json.dumps(d,indent=2)+'\n')
 return d
def main():
 OUT.mkdir(exist_ok=True)
 groups=json.load(open('r19/group-screen.json'));sel=[g for g in groups if g['stable_rank']>=12 and not g['start_depth'] and not g['end_depth']]
 off=[0]*5;prev=0;records=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
  jobs=[]
  for g in sel:
   a,b=g['start'],g['end'];off=[x+y for x,y in zip(off,op_counts(prev,a))]
   ops=window(a,b,off)
   jobs.append(ex.submit(compile_one,g,ops))
   off=[x+y for x,y in zip(off,op_counts(a,b))];prev=b
  for job in concurrent.futures.as_completed(jobs):
   d=job.result();records.append(d);print('compiled',d['index'],d['width'],'extra CCX',d['roundtrip_ccx'],flush=True)
 records.sort(key=lambda g:g['start'])
 for i in range(len(records)-1):assert records[i]['end']<=records[i+1]['start']
 (OUT/'manifest.json').write_text(json.dumps({'source_sha256':digest(SRC),'source_width':NQ,'source_windows':len(groups),'total_peak_steps':sum(g['peak_steps'] for g in groups),'windows':[{k:v for k,v in d.items() if k not in ('constraints','physical_to_original')} for d in records]},indent=2)+'\n')
 (OUT/'cuts.txt').write_text(''.join(f"{d['index']} {d['start']}\n" for d in records))
if __name__=='__main__':main()

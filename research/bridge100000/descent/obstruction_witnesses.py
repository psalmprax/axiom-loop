"""Extract explicit closed chart-path linear holonomy witnesses for partial gluing cases.
All path products independently replayed as expanded prime-field matrices, no candidate field arithmetic.
"""
from groupoid import *

def invword(w):return tuple(-i for i in reversed(w))

def certificate(F,n,vs,edges):
 p,m=F.p,F.m;root=min(vs);I=np.eye(n*m,dtype=np.int64);table={};adj={v:[]for v in vs}
 for i,(u,v,k,A,l,B)in enumerate(edges,1):
  if u not in adj:continue
  assert v in adj;table[i]=(u,v,k,lin(F,A,k));table[-i]=(v,u,l,lin(F,B,l));adj[u].append(i);adj[v].append(-i)
 paths={root:()};todo=deque([root]);tree=set()
 while todo:
  u=todo.popleft()
  for z in adj[u]:
   _,v,_,_=table[z]
   if v not in paths:paths[v]=paths[u]+(z,);tree.add(abs(z));todo.append(v)
 assert len(paths)==len(vs)
 def matrix(w):
  current=root;k=0;T=I.copy()
  for z in w:
   u,v,a,X=table[z];assert current==u;current=v;k=(k+a)%m;T=X@T%p
  assert current==root;return k,T
 H=[]
 for i in sorted(table):
  if i<=0 or i in tree:continue
  u,v,k,T=table[i];w=paths[u]+(i,)+invword(paths[v]);a,M=matrix(w);H.append((w,a,M))
 reps={0:()};todo=deque([0])
 while todo:
  a=todo.popleft()
  for w,k,T in H:
   b=(a+k)%m
   if b not in reps:reps[b]=reps[a]+w;todo.append(b)
 for a,R0 in reps.items():
  for w,k,T in H:
   R1=reps[(a+k)%m];rel=R0+w+invword(R1);b,M=matrix(rel);assert b==0
   if not np.array_equal(M,I):
    col=int(np.flatnonzero(np.any(M!=I,axis=0))[0]);return {'root':root,'vertices':vs,'oriented_edge_word_signed_1_based':rel,'scalar_exponent':b,'differing_Fp_basis_index':col,'identity_output':I[:,col].tolist(),'actual_output':M[:,col].tolist(),'nonidentity_linear_holonomy':True}
 raise AssertionError('partial gluing with no linear kernel holonomy')

def main():
 cases=json.loads((R/'cases.json').read_text());out=[]
 for c in cases:
  q=c['criterion'];
  if not q.get('valid_groupoid_data') or q['effective_full_gluing']:continue
  x=c['input'];F=getfield(x['p'],x['m']);assert tuple(x['modulus_coefficients_low_to_high'])==F.mod
  res=[]
  for a in q['components']:
   if not a['effective_full_gluing']:res.append(certificate(F,a['rank'],a['vertices'],x['edges']))
  assert res;out.append({'id':c['id'],'family':x['family'],'certificates':res})
 assert len(out)==4000
 (R/'obstruction-witnesses.json').write_text(json.dumps({'cases':len(out),'certificates':sum(len(z['certificates'])for z in out),'witnesses':out,'scope':'supplementary constructive certificate extraction on numbered partial-gluing cases, not extra cases'},separators=(',',':'))+'\n');print('exact linear closed-path witnesses',len(out),flush=True)
if __name__=='__main__':main()

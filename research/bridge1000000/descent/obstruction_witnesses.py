"""Concrete independent witnesses for every 60k numbered counterexample.
Uses direct bit-vector replay and full compatibility equations, not candidate graph matrices.
"""
from coordinate import *

def closed_loop(site):
 ranks,E=site;V=[i for i,r in enumerate(ranks)if r>=0];adj={v:[]for v in V};table={}
 for k,(u,v,A,B)in enumerate(E,1):
  table[k]=(u,v,A);table[-k]=(v,u,B);adj[u].append(k);adj[v].append(-k)
 paths={};trees=set()
 def inverse_path(w):return tuple(-i for i in reversed(w))
 for root in V:
  if root in paths:continue
  paths[root]=(root,());todo=deque([root])
  while todo:
   u=todo.popleft()
   for tok in adj[u]:
    _,v,A=table[tok]
    if v in paths:continue
    paths[v]=(root,paths[u][1]+(tok,));trees.add(abs(tok));todo.append(v)
 for i,(u,v,A,B)in enumerate(E,1):
  if i in trees:continue
  root,w=paths[u];rt,z=paths[v];assert root==rt;loop=w+(i,)+inverse_path(z);n=ranks[root]
  for x in range(1<<n):
   y=x;cur=root
   for tok in loop:
    a,b,M=table[tok];assert a==cur;y=apply(M,ranks[b],ranks[a],y);cur=b
   assert cur==root
   if y!=x:return {'root_chart':root,'signed_1_based_edge_loop':loop,'input_vector_bits':x,'output_vector_bits':y,'nontrivial_linear_loop':True}
 raise AssertionError('no nontrivial loop')

def raw_kernel(site):
 ranks,E=site;V=[i for i,r in enumerate(ranks)if r>=0];off={};dim=0;rows=[]
 for v in V:off[v]=dim;dim+=ranks[v]
 for u,v,A,B in E:
  r,s=ranks[u],ranks[v]
  for i in range(s):rows.append((1<<(off[v]+i))^(row(A,i,r)<<off[u]))
  for i in range(r):rows.append((1<<(off[u]+i))^(row(B,i,s)<<off[v]))
 basis=rref_null(rows,dim)
 # To find a vector in projection kernel, add the direct projection-zero equations.
 for v in V:
  z=rref_null(rows+[1<<(off[v]+i)for i in range(ranks[v])],dim)
  if z:
   x=z[0];values={u:(x>>off[u])&((1<<ranks[u])-1)for u in V};assert any(values.values())and values[v]==0
   assert all(apply(A,ranks[b],ranks[a],values[a])==values[b] and apply(B,ranks[a],ranks[b],values[b])==values[a]for a,b,A,B in E)
   return {'chart_with_zero_projection':v,'nonzero_compatible_assignment':sorted(values.items()),'raw_equalizer_dimension':len(basis),'noninjective_projection':True}
 raise AssertionError('no projection kernel')

def main():
 count=Counter();path=R/'obstructions.jsonl.gz'
 with gzip.open(R/'cases.jsonl.gz','rt',encoding='utf-8')as f,gzip.open(path,'wt',compresslevel=1,encoding='utf-8')as out:
  for line in f:
   c=json.loads(line)
   if c['status']!='counterexample':continue
   family=c['family'];S=c['input']['sites'];M=c['metrics']['site_metrics'];w=None
   for i,(site,x)in enumerate(zip(S,M)):
    if family=='hole_cycle' and x.get('valid_local')and not x['all_components_coherent']:w=closed_loop(site);break
    if family=='disconnected_equal' and x.get('completion_exists')and not x['full_raw_effective']:w=raw_kernel(site);w['exact_completion_count']=x['completion_count'];break
    if family=='disconnected_rank_mismatch' and x.get('valid_local')and not x['completion_exists']:
     rr,E=site;a,b=next((a,b)for a in range(len(rr))for b in range(a+1,len(rr))if rr[a]>=0 and rr[b]>=0 and rr[a]!=rr[b]);assert all(rr[u]==rr[v]for u,v,*_ in E);w={'charts':[a,b],'ranks':[rr[a],rr[b]],'all_supplied_edges_isorank':True,'impossible_full_overlap_isomorphism':True};break
    if family=='uncovered' and not x['covered']:assert all(r<0 for r in site[0]);w={'uncovered_point':i,'global_summand_dimension_A':0,'global_summand_dimension_B':1,'same_restrictions_to_all_charts':True};break
   assert w is not None,(family,c['id']);count[family]+=1;out.write(json.dumps({'id':c['id'],'family':family,'point_index':i,'witness':w},separators=(',',':'))+'\n')
 assert sum(count.values())==60000 and count=={'disconnected_equal':15000,'disconnected_rank_mismatch':15000,'hole_cycle':20000,'uncovered':10000}
 (R/'obstructions-summary.json').write_text(json.dumps({'case_witnesses':sum(count.values()),'families':dict(count),'scope':'Concrete independent witness extraction for numbered counterexamples; no extra case count'},indent=2)+'\n');print(count,flush=True)
if __name__=='__main__':main()

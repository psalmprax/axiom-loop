import json
from pathlib import Path
from fractions import Fraction
from functools import lru_cache
import tempfile
from pair_projection import full_circuit,project_locations,graph,ROOT
from native_bound import run,B,DEN

P=Path(__file__).resolve().parent
R2=ROOT/'qos-nexus-qec-r2/circuit'
def exact_walk_census(b,K):
 c,_=full_circuit(b,3);q,ids,info,loc=project_locations(c);edges,n,z,a,_=graph(q,len(ids))
 keys=sorted(q);adj=[[]for _ in range(n)]
 for i,(u,v,*_) in enumerate(edges):adj[u].append((v,i));adj[v].append((u,i))
 @lru_cache(None)
 def moment(path):
  # Independent direct occupancy-state DP over every categorical location,
  # no product-no/probability shortcut from pair_bound.
  dist={0:Fraction(1)}
  for row in loc:
   probs=[Fraction(row.get(keys[e],0),DEN) for e in path]
   if not any(probs):continue
   nxt={k:Fraction(0) for k in range(1<<len(path))}
   for k,v in dist.items():
    nxt[k]+=v*(1-sum(probs))
    for j,p in enumerate(probs):nxt[k|(1<<j)]+=v*p
   dist=nxt
  return sum(p*B**sum(edges[e][4]*(1 if k>>j&1 else -1) for j,e in enumerate(path)) for k,p in dist.items())
 total=Fraction(0);count=0
 def visit(u,v,path,vertices):
  nonlocal total,count
  if v in z:
   factors=[moment(tuple(sorted(path[i:i+2]))) for i in range(0,len(path),2)]
   x=Fraction(1)
   for f in factors:x*=f
   total+=x;count+=1
  if len(path)==K:return
  for w,e in adj[v]:
   if w!=u and w not in vertices[-(len(path)%4+1):]:visit(v,w,path+[e],vertices+[w])
 for u in a:
  for v,e in adj[u]:visit(u,v,[e],[u,v])
 return total,count
def test_exact_short_walks(b):
 exact,count=exact_walk_census(b,6);assert count>0
 r=run(b,3,K=6,prior=R2/f'graph-{b}3.json')
 bound=Fraction(r['finite_upper'])
 assert exact<=bound and bound-exact<Fraction(1,10**7)
def test_frozen_improvement():
 for b,d in [('x',13)]:
  old=json.loads((ROOT/'qos-nexus-qec-r3/circuit'/f'tight-{b}{d}.json').read_text())
  p=json.loads((P/f'test-{b}{d}.json').read_text())
  prev=json.loads((ROOT/'qos-nexus-qec-r4/circuit'/f'block-{b}{d}.json').read_text())
  assert all(p[k]==prev[k] for k in ('finite_upper','oriented_triangles','oriented_quadrangles','r1_circuit_sha256','r2_graph_sha256'))
  assert Fraction(p['tail_upper'])<=Fraction(prev['tail_upper'])
  assert Fraction(p['per_memory_upper'])<Fraction(old['per_memory_upper'])
  assert not p['target_5e_minus_31_pass']
def test_tampered_prior(tmp_path):
 g=json.loads((R2/'graph-x3.json').read_text());g['graph'][0][3]+=1;p=tmp_path/'bad.json';p.write_text(json.dumps(g))
 try:
  run('x',3,4,p)
 except AssertionError:return
 raise AssertionError("tamper not rejected")

def test_exact_terminal_chain():
 import ctypes,numpy as np
 from native_bound import S,A
 U=ctypes.c_uint64;Ptr=ctypes.POINTER(U);f=ctypes.CDLL(str(P/'block_transfer.so')).transfer
 f.argtypes=[U,U,Ptr,Ptr,Ptr,Ptr,Ptr,U,Ptr,U,Ptr,U,U,ctypes.c_void_p,U];f.restype=ctypes.c_int
 arr=lambda x:np.asarray(x,dtype=np.uint64)
 uv=arr([0,1,1,2,2,3]);w=arr([S//10]*6);a=arr([1,0,0,0]);z=arr([0,0,0,1]);empty=arr([])
 ptr=lambda a:a.ctypes.data_as(Ptr);buf=ctypes.create_string_buffer(1024)
 assert f(4,6,ptr(uv),ptr(w),ptr(a),ptr(z),ptr(empty),0,ptr(empty),0,ptr(empty),0,2,buf,len(buf))==0
 paths,frontier,dot,backmax,steps,groups,sinks=map(int,buf.value.split())
 assert paths==0 and frontier==A//100 and dot==A*A//1000 and backmax==0 and steps==128
if __name__=="__main__":
 test_exact_short_walks("x");print("X exact short walks PASS")
 test_exact_short_walks("z");print("Z exact short walks PASS")
 test_frozen_improvement();print("Frozen bounds and exact tails PASS")
 with tempfile.TemporaryDirectory() as d:test_tampered_prior(Path(d))
 print("Tampered prior refused")
 test_exact_terminal_chain();print("Exact terminal-specific chain tail PASS")
 print("5 test groups passed")

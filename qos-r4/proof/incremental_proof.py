"""Exact support-component partition and content-addressed ANF proof reuse."""
from pathlib import Path
from itertools import zip_longest
import sys,hashlib
HERE=Path(__file__).parent
R3=HERE.parent.parent/'qos-r3'/'optimizer'
sys.path.insert(0,str(R3))
from semantic_proof import (canonical,digest,validate,verify,ProofRefusal,CLASSICAL,DEFAULT_LIMITS,VERSION,metric)
VERSION_R4='qos.support-components.v1'
class PartitionBudget(ProofRefusal):pass

def identity():
 return {'version':VERSION_R4,'implementation_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'r3_semantics_version':VERSION,'r3_semantics_sha256':hashlib.sha256((R3/'semantic_proof.py').read_bytes()).hexdigest(),'default_limits':DEFAULT_LIMITS}

def limits_for(x):
 lim=DEFAULT_LIMITS.copy()
 if x is not None:
  if type(x)is not dict or not set(x)<=set(lim)or any(type(v)is not int or not(1<=v<=lim[k])for k,v in x.items()):raise ProofRefusal('invalid proof limits')
  lim.update(x)
 return lim

def segments(g):
 p=0
 for i,x in enumerate(g):
  if x[0]not in CLASSICAL:
   yield p,i,x;p=i+1
 yield p,len(g),None

class DSU:
 def __init__(self):self.parent={};self.size={}
 def root(self,a):
  if a not in self.parent:self.parent[a]=a;self.size[a]=1;return a
  while a!=self.parent[a]:
   self.parent[a]=self.parent[self.parent[a]];a=self.parent[a]
  return a
 def union(self,a,b):
  a,b=self.root(a),self.root(b)
  if a==b:return
  if self.size[a]<self.size[b]or(self.size[a]==self.size[b]and a>b):a,b=b,a
  self.parent[b]=a;self.size[a]+=self.size[b]

def _partition(s,a,c,b):
 d=DSU()
 # Critical invariant: ownership from UNION source and candidate supports.
 for g,start,end in ((s,a[0],a[1]),(c,b[0],b[1])):
  for i in range(start,end):
   w=g[i][1:];d.root(w[0])
   for v in w[1:]:d.union(w[0],v)
 groups={}
 for w in d.parent:groups.setdefault(d.root(w),[[],[],[]])[0].append(w)
 for k,(g,start,end)in enumerate(((s,a[0],a[1]),(c,b[0],b[1])),1):
  for i in range(start,end):
   x=g[i];r=d.root(x[1])
   if any(d.root(w)!=r for w in x[1:]):raise ProofRefusal('internal partition ownership mismatch')
   groups[r][k].append(x)
 if sum(len(x[1])for x in groups.values())!=a[1]-a[0]or sum(len(x[2])for x in groups.values())!=b[1]-b[0]:raise ProofRefusal('incomplete gate ownership')
 out=[]
 for w,sg,cg in groups.values():w.sort();out.append((w,sg,cg))
 out.sort(key=lambda x:x[0][0])
 return out

def _local(w,g):
 m={x:i for i,x in enumerate(w)}
 return {'version':'qos.circuit.v1','qubits':len(w),'gates':[[x[0],*[m[y]for y in x[1:]]]for x in g],'measure':[]}

def _key(sh,ch,lim):
 return digest({'source_sha256':sh,'candidate_sha256':ch,'limits':lim,'verifier':identity()})

def _trusted(prior,pin,lim):
 if pin is None:return {}
 if type(pin)is not str or len(pin)!=64 or prior is None or digest(prior)!=pin:raise ProofRefusal('trusted prior certificate hash mismatch')
 if type(prior)is not dict or prior.get('passed')is not True or prior.get('version')!=VERSION_R4 or prior.get('identity')!=identity():raise ProofRefusal('trusted prior certificate version mismatch')
 if prior.get('mode')!='partition' or prior.get('limits')!=lim:return {}
 proofs=prior.get('proofs')
 if type(proofs)is not dict:raise ProofRefusal('invalid trusted proof cache')
 for key,p in proofs.items():
  if type(p)is not dict or p.get('passed')is not True or p.get('version')!=VERSION or p.get('limits')!=lim or _key(p.get('source_sha256'),p.get('candidate_sha256'),lim)!=key:raise ProofRefusal('trusted cached proof identity mismatch')
 return proofs

def certify(source,candidate,*,prior_certificate=None,trusted_prior_sha256=None,limits=None,max_regions=200_000,fallback=True):
 lim=limits_for(limits)
 if type(max_regions)is not int or not(1<=max_regions<=1_000_000)or type(fallback)is not bool:raise ProofRefusal('invalid partition budget')
 validate(source,max_gates=lim['max_gates'],max_qubits=lim['max_qubits']);validate(candidate,max_gates=lim['max_gates'],max_qubits=lim['max_qubits'])
 if source['qubits']!=candidate['qubits']or source['measure']!=candidate['measure']:raise ProofRefusal('width or ordered measure changed')
 trusted=_trusted(prior_certificate,trusted_prior_sha256,lim);proofs={};regions=[];barriers=[]
 new_work=0;logical_work=0;counts={'regions':0,'literal_equal_regions':0,'fresh_anf_regions':0,'trusted_reused_regions':0,'same_run_reused_regions':0,'source_gates_owned':0,'candidate_gates_owned':0}
 src=source['gates'];cand=candidate['gates'];base={'version':VERSION_R4,'identity':identity(),'passed':True,'source_sha256':digest(source),'candidate_sha256':digest(candidate),'source_metric':metric(source),'candidate_metric':metric(candidate),'qubits':source['qubits'],'measure_sha256':digest(source['measure']),'limits':lim}
 try:
  for i,(a,b)in enumerate(zip_longest(segments(src),segments(cand))):
   if a is None or b is None or a[2]!=b[2]:raise ProofRefusal('opaque sequence changed')
   if a[2] is not None:barriers.append(a[2])
   for w,sg,cg in _partition(src,a,cand,b):
    if counts['regions']>=max_regions:raise PartitionBudget('component count cap')
    counts['regions']+=1;counts['source_gates_owned']+=len(sg);counts['candidate_gates_owned']+=len(cg)
    ss=_local(w,sg);cc=_local(w,cg);sh=digest(ss);ch=digest(cc);key=_key(sh,ch,lim)
    # Exact same hash must correspond to exact literal equality. Reuse key
    # covers local sorted-wire relabeling, preserving arbitrary dirty inputs.
    if ss==cc:
     counts['literal_equal_regions']+=1;kind='literal_equal';proofid=None
    else:
     proofid=key
     if key in proofs:
      p=proofs[key];counts['same_run_reused_regions']+=1;kind='same_run_reused'
     elif key in trusted:
      p=trusted[key];counts['trusted_reused_regions']+=1;kind='trusted_reused'
     else:
      p=verify(ss,cc,limits=lim);new_work+=p['work'];counts['fresh_anf_regions']+=1;kind='fresh_anf'
     if p['source_sha256']!=sh or p['candidate_sha256']!=ch or p['source_metric']!=metric(ss)or p['candidate_metric']!=metric(cc):raise ProofRefusal('proof/local identity mismatch')
     proofs[key]=p;logical_work+=p['work']
     if new_work>lim['max_work']:raise ProofRefusal('partition cumulative fresh ANF work cap')
    regions.append({'segment':i,'wires_sha256':digest(w),'wire_count':len(w),'min_wire':w[0],'source_sha256':sh,'candidate_sha256':ch,'proof_id':proofid,'kind':kind,'source_gates':len(sg),'candidate_gates':len(cg)})
 except PartitionBudget:
  if not fallback:raise
  p=verify(source,candidate,limits=lim)
  return {**base,'mode':'full_fallback','fallback_reason':'component count cap','proof':p,'new_anf_work':p['work']+new_work,'partial_work_before_fallback':new_work,'logical_anf_work':p['work'],'scope':'full independent R3 ANF; no partition reuse claimed'}
 if counts['source_gates_owned']+len(barriers)!=len(src)or counts['candidate_gates_owned']+len(barriers)!=len(cand):raise ProofRefusal('global gate ownership mismatch')
 return {**base,'mode':'partition','barriers_sha256':digest(barriers),'opaque_barriers':len(barriers),'regions':regions,'proofs':proofs,'counts':counts,'new_anf_work':new_work,'logical_anf_work':logical_work,'prior_certificate_sha256':trusted_prior_sha256,'scope':'union support components per unchanged opaque barrier; exact local ANF proves arbitrary dirty/coherent permutation semantics; external trusted prior digest required for cross-run reuse'}

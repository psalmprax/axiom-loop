"""Independent exact ANF verifier. No compiler proof flags trusted."""
from collections import Counter
import hashlib,json
ARITY={'I':1,'X':1,'Y':1,'Z':1,'H':1,'S':1,'SDG':1,'T':1,'TDG':1,'CX':2,'CZ':2,'SWAP':2,'CCX':3,'CCZ':3}
CLASSICAL={'I','X','CX','SWAP','CCX'}
VERSION='qos.semantic.anf.v1'
class ProofRefusal(ValueError):pass

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()

def validate(c,*,max_gates=3_000_000,max_qubits=10_000_000):
 if type(c)is not dict or set(c)!={'version','qubits','gates','measure'} or c['version']!='qos.circuit.v1':raise ProofRefusal('unsupported circuit identity/schema')
 n=c['qubits'];g=c['gates'];m=c['measure']
 if type(n)is not int or not(1<=n<=max_qubits)or type(g)is not list or len(g)>max_gates:raise ProofRefusal('invalid width/gate budget')
 if type(m)is not list or any(type(w)is not int or not 0<=w<n for w in m)or len(set(m))!=len(m):raise ProofRefusal('invalid ordered measurement')
 for x in g:
  if type(x)is not list or not x or type(x[0])is not str or x[0]not in ARITY or len(x)!=ARITY[x[0]]+1:raise ProofRefusal('invalid gate schema')
  if any(type(w)is not int or not 0<=w<n for w in x[1:])or len(set(x[1:]))!=len(x)-1:raise ProofRefusal('invalid wire coordinates')
 return c

def metric(c):
 g=c['gates'];return {'gates':len(g),'toffoli_like':sum(x[0]in ('CCX','CCZ')for x in g)}
def strict_pareto(a,b):
 return b['gates']<=a['gates'] and b['toffoli_like']<=a['toffoli_like'] and b!=a

def _iter_segments(g):
 start=0
 for i,x in enumerate(g):
  if x[0]not in CLASSICAL:
   yield start,i,x;start=i+1
 yield start,len(g),None

def _evaluate(g,start,end,limits,work):
 state={};live=0
 def get(w):return state.get(w,frozenset({(w,)}))
 def put(w,v):
  nonlocal live
  old=state.get(w);live-=len(old)if old is not None else 0
  if len(v)>limits['max_terms_per_wire']:raise ProofRefusal('ANF per-wire term cap')
  if v==frozenset({(w,)}):state.pop(w,None)
  else:state[w]=v;live+=len(v)
  if live>limits['max_live_terms']:raise ProofRefusal('ANF live-term cap')
 def charge(k):
  work[0]+=k
  if work[0]>limits['max_work']:raise ProofRefusal('ANF work cap')
 for i in range(start,end):
  op,*w=g[i]
  if op=='I':charge(1);continue
  if op=='X':a=get(w[0]);charge(len(a)+1);put(w[0],a^frozenset({()}))
  elif op=='CX':
   a,b=get(w[0]),get(w[1]);charge(len(a)+len(b));put(w[1],a^b)
  elif op=='SWAP':
   a,b=get(w[0]),get(w[1]);charge(len(a)+len(b));put(w[0],b);put(w[1],a)
  elif op=='CCX':
   a,b,t=get(w[0]),get(w[1]),get(w[2]);charge(len(a)*len(b)+len(t));p=set()
   for x in a:
    for y in b:
     z=tuple(sorted(set(x)|set(y)))
     if len(z)>limits['max_degree']:raise ProofRefusal('ANF monomial degree cap')
     if z in p:p.remove(z)
     else:p.add(z)
     if len(p)>limits['max_terms_per_wire']:raise ProofRefusal('ANF product term cap')
   put(w[2],t^p)
  else:raise ProofRefusal('unexpected classical operator')
 return state

DEFAULT_LIMITS={'max_gates':3_000_000,'max_qubits':10_000_000,'max_terms_per_wire':100_000,'max_live_terms':5_000_000,'max_work':100_000_000,'max_degree':64}
def verify(source,candidate,*,limits=None):
 l=DEFAULT_LIMITS.copy()
 if limits is not None:
  if type(limits)is not dict or not set(limits)<=set(l)or any(type(x)is not int or x<1 or x>l[k]for k,x in limits.items()):raise ProofRefusal('invalid proof limits')
  l.update(limits)
 validate(source,max_gates=l['max_gates'],max_qubits=l['max_qubits']);validate(candidate,max_gates=l['max_gates'],max_qubits=l['max_qubits'])
 if source['qubits']!=candidate['qubits'] or source['measure']!=candidate['measure']:raise ProofRefusal('width or ordered measurement changed')
 if source==candidate:return {'version':VERSION,'source_sha256':digest(source),'candidate_sha256':digest(candidate),'classical_segments':0,'opaque_barriers':0,'changed_wire_identities':0,'nontrivial_terms':0,'work':0,'anf_sha256':digest({'identical':digest(source)}),'passed':True,'limits':l,'source_metric':metric(source),'candidate_metric':metric(candidate),'scope':'exact literal circuit identity; no ANF expansion needed'}
 from itertools import zip_longest
 work=[0];segments=0;changed=0;terms=0;opaque=0;h=hashlib.sha256()
 for a,b in zip_longest(_iter_segments(source['gates']),_iter_segments(candidate['gates'])):
  if a is None or b is None or a[2]!=b[2]:raise ProofRefusal('opaque gate sequence or placement changed')
  aa=_evaluate(source['gates'],a[0],a[1],l,work);bb=_evaluate(candidate['gates'],b[0],b[1],l,work)
  if aa!=bb:raise ProofRefusal('exact Boolean ANF mismatch')
  segments+=1;changed+=len(aa);terms+=sum(map(len,aa.values()));opaque+=a[2] is not None
  h.update(canonical([segments,a[2],len(aa)])+b'\n')
  for w,p in sorted(aa.items()):h.update(canonical([w,sorted(p)])+b'\n')
 return {'version':VERSION,'source_sha256':digest(source),'candidate_sha256':digest(candidate),'classical_segments':segments,'opaque_barriers':opaque,'changed_wire_identities':changed,'nontrivial_terms':terms,'work':work[0],'anf_sha256':h.hexdigest(),'passed':True,'limits':l,'source_metric':metric(source),'candidate_metric':metric(candidate),'scope':'exact sparse Boolean ANF per segment; unchanged opaque gates and ordered measurements; arbitrary dirty basis identities imply equality on coherent inputs'}

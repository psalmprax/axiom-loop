"""Quantum OS exact bounded-bond MPS adapter."""
from __future__ import annotations
from pathlib import Path
import hashlib,random,time
try:import resource
except ImportError:resource=None
try:
 from .exact_mps import ExactMPS,ResourceRefusal
 from . import dense_oracle
except ImportError:
 from exact_mps import ExactMPS,ResourceRefusal
 import dense_oracle

class ExactMPSBackend:
 name='exact-mps'
 @property
 def dependency_identity(self):
  base=Path(__file__).parent
  hashes=','.join(hashlib.sha256((base/f).read_bytes()).hexdigest()for f in ('exact_mps.py','dense_oracle.py','backend.py'))
  return f'axiom.exact-mps/v1:bond={self.max_bond}:bytes={self.max_bytes}:qubits={self.max_qubits}:shots={self.max_shots}:sources={hashes}'
 def __init__(self,max_bond=8,max_bytes=512*1024**2,max_qubits=100000,max_shots=4096):
  self.max_bond=max_bond;self.max_bytes=max_bytes;self.max_qubits=max_qubits;self.max_shots=max_shots
 def _profile(self,c):
  if c.get('version')!='qos.circuit.v1':raise ResourceRefusal('IR version')
  n=c.get('qubits');g=c.get('gates');m=c.get('measure')
  if type(n)is not int or not 1<=n<=self.max_qubits or not isinstance(g,list)or not isinstance(m,list):raise ResourceRefusal('bad circuit')
  if len(set(m))!=len(m)or any(type(q)is not int or q<0 or q>=n for q in m):raise ResourceRefusal('bad measurement wires')
  bonds=[1]*(n-1);work=0
  for entry in g:
   if not isinstance(entry,list)or not entry:raise ResourceRefusal('gate format')
   op,*qs=entry;arity=1 if op in ('H','X','Y','Z','S','SDG','T','TDG')else 2 if op in ('CX','CZ','SWAP')else 3 if op in ('CCX','CCZ')else 0
   if not arity or len(qs)!=arity or len(set(qs))!=len(qs)or any(type(q)is not int or q<0 or q>=n for q in qs):raise ResourceRefusal('unsupported operation/bad operands')
   if arity==1:work+=1;continue
   lo,hi=min(qs),max(qs);k=8 if op=='SWAP'else 2
   for q in range(lo,hi):
    z=bonds[q]*k
    if z>self.max_bond:raise ResourceRefusal('prospective MPO bond cap')
    bonds[q]=z;work+=z*z
  dl=[1]+bonds;dr=bonds+[1];logical=64*sum(a*b for a,b in zip(dl,dr));env=192*sum(x*x for x in dr);mem=2*logical+env
  if mem>self.max_bytes:raise ResourceRefusal('prospective tensor/environment memory cap')
  return n,g,m,logical,env,mem,work
 def validate(self,circuit):self._profile(circuit)
 def estimate(self,circuit,shots):
  n,g,m,logical,env,mem,work=self._profile(circuit)
  if type(shots)is not int or not 1<=shots<=self.max_shots:raise ResourceRefusal('shot cap')
  if mem+shots*len(m)>self.max_bytes:raise ResourceRefusal('shot memory cap')
  return dict(memory_bytes=mem+shots*len(m),work_units=work+shots*n*self.max_bond**4)
 def execute(self,circuit,shots,seed):
  n,g,m,*_=self._profile(circuit);self.estimate(circuit,shots);s=ExactMPS(n,max_bond=self.max_bond,max_bytes=self.max_bytes);t=time.monotonic()
  for op,*qs in g:s.apply(op,*qs)
  build=time.monotonic()-t;assert s.norm_is_one();t=time.monotonic();samples,sm=s.sample_z(shots,seed,m,return_metrics=True);measure_time=time.monotonic()-t
  h=hashlib.sha256(b''.join(samples)).hexdigest();r=dict(shots=shots,measurement_bits=len(m),measurement_encoding='raw uint8 row-major, one byte per measured bit per shot, physical ascending conditional sampling followed by requested measure order',measurement_sha256=h,metrics={**s.metrics(),**sm,'build_seconds':f'{build:.6f}','measurement_seconds':f'{measure_time:.6f}','process_peak_rss_bytes':(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024 if resource is not None else None)})
  if len(m)<=16:
   counts={}
   for b in samples:
    k=''.join(str(x)for x in b);counts[k]=counts.get(k,0)+1
   r['counts']=counts
  return r
 def verify(self,circuit,shots,seed,result):
  n,g,m,*_=self._profile(circuit)
  if result.get('shots')!=shots or result.get('measurement_bits')!=len(m):return dict(passed=False,independent=True,scope='receipt mismatch')
  if n<=12:
   v,e=dense_oracle.execute(n,g);samples=dense_oracle.sample(n,v,shots,seed,m);want=hashlib.sha256(b''.join(samples)).hexdigest();ok=want==result.get('measurement_sha256')
   return dict(passed=ok,independent=True,scope='separate exact dense Z[zeta8] circuit evolution and exact conditional sampler; no MPS operations reused.')
  # Independently check a theorem-backed scalable family: initial H on every
  # wire, followed only by computational-basis monomial gates. Absolute
  # amplitude is uniform, regardless of entangling phase/permutation graph.
  if len(g)>=n and all(len(x)==2 and x[0]=='H'for x in g[:n])and {x[1]for x in g[:n]}==set(range(n)) and all(x[0]in ('X','Y','Z','S','SDG','T','TDG','CX','CZ','SWAP','CCX','CCZ')for x in g[n:]):
   rng=random.Random(seed);h=hashlib.sha256()
   for _ in range(shots):
    bits=bytes(rng.getrandbits(1)for q in range(n));h.update(bytes(bits[q]for q in m))
   return dict(passed=h.hexdigest()==result.get('measurement_sha256'),independent=True,scope='independent uniform-amplitude theorem for exact initial H-on-all followed by monomial gates, independently generated exact random-bit transcript. This certifies terminal Z measurement only, not arbitrary observables.')
  return dict(passed=False,independent=False,scope='exact MPS execution supported but no independent scalable certification for this circuit; refuse verified admission.')

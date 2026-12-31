"""Locally trusted optimizer implementations; results never trusted without proof."""
from pathlib import Path
import sys
HERE=Path(__file__).parent
R2=HERE.parent.parent/'qos-r2'/'compiler'
sys.path.insert(0,str(R2))
from optimizer_v3 import optimize
try:
 from .semantic_proof import CLASSICAL
except ImportError:
 from semantic_proof import CLASSICAL
sys.path.insert(0,str(HERE.parent/'local'))
from disjoint_cancel import reduce as _cancel

def v3_deep(circuit):
 r=optimize(circuit['qubits'],circuit['gates'],deep=True)
 return {**circuit,'gates':r['gates'],'measure':circuit['measure'].copy()}

def v3_refeed(circuit):
 r=optimize(circuit['qubits'],circuit['gates'],deep=False)
 return {**circuit,'gates':r['gates'],'measure':circuit['measure'].copy()}

def local_cancel(circuit):
 # Deliberately keep opaque gates as exact barriers to permit independent
 # segment-by-segment ANF proof, even if a disjoint opaque gate could commute.
 out=[];chunk=[]
 def flush():
  if chunk:
   r=_cancel({**circuit,'gates':chunk});out.extend(r['circuit']['gates']);chunk.clear()
 for g in circuit['gates']:
  if g[0] in CLASSICAL:chunk.append(g)
  else:flush();out.append(g.copy())
 flush()
 return {**circuit,'gates':out,'measure':circuit['measure'].copy()}

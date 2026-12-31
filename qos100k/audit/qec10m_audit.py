"""Independent exact d15 graph-count tilted-walk bound and 10M CSS scaling."""
from pathlib import Path
import collections,hashlib,json,math
from fractions import Fraction
import numpy as np
from verify import require
from qec_audit import css_table,ceil_fraction
P=Path(__file__).resolve().parent
Q=P.parent/'qec'
def dig(b):return hashlib.sha256(b).hexdigest()
def ceil(v,s):return (v.numerator*s+v.denominator-1)//v.denominator
def dec(v):return ceil_fraction(v,30)

def graph(basis,d):
 import stim
 c0=stim.Circuit.generated('surface_code:rotated_memory_'+basis,distance=d,rounds=d,
    before_round_data_depolarization=.001,before_measure_flip_probability=.001)
 lines=[]
 for s in str(c0).splitlines():
    if 'DEPOLARIZE1' in s:lines.extend((s.replace('DEPOLARIZE1','X_ERROR'),s.replace('DEPOLARIZE1','Z_ERROR')))
    else:lines.append(s)
 c=stim.Circuit('\n'.join(lines));dem=c.detector_error_model(decompose_errors=False)
 groups=collections.Counter()
 for inst in dem.flattened():
    if inst.type!='error':continue
    targets=inst.targets_copy();det=[];l=0
    for t in targets:
       if t.is_relative_detector_id():det.append(t.val)
       elif t.is_logical_observable_id()and t.val==0:l^=1
       else:raise ValueError("ungraphlike or unexpected logical mechanism")
    require(len(det)in (1,2)and len(set(det))==len(det) and (not l or len(det)==1),"invalid graphlike mechanism")
    p=inst.args_copy()[0]
    matches=[m for m in range(1,9)if abs(float((1-Fraction(998,1000)**m)/2)-p)<1e-14]
    require(len(matches)==1,"unbound fault multiplicity")
    groups[(tuple(sorted(det)),l)]+=matches[0]
 E=[];boundary=c.num_detectors;labels={}
 for (D,l),m in sorted(groups.items()):
    p=(1-Fraction(998,1000)**m)/2
    if len(D)==1:
      labels[boundary]=l;a,b=D[0],boundary;boundary+=1
    else:a,b=D
    E.append((a,b,l,p,m))
 adj=[[]for _ in range(boundary)]
 for i,(a,b,*_) in enumerate(E):
    adj[a].append(b);adj[b].append(a)
 frontier=collections.deque(q for q,l in labels.items()if l==0)
 dist={q:0 for q in frontier}
 while frontier:
    a=frontier.popleft()
    for b in adj[a]:
      if b not in dist:dist[b]=dist[a]+1;frontier.append(b)
 shortest=min(dist[b]for b,l in labels.items()if l==1)
 require(shortest==d and shortest==len(dem.shortest_graphlike_error(ignore_ungraphlike_errors=False)),"distance mismatch")
 return c,dem,E,labels,adj

def count_independent(E,labels,adj,t,S=10**16,Q=1000,K=31):
 # Construct actual predecessor index arrays from graph adjacency; avoid
 # producer's incoming-sum-minus-reverse vectorization.
 N=len(adj);M=2*len(E)
 src=[];dst=[];p0=[];p1=[]
 for a,b,l,p,m in E:
    src.extend((a,b));dst.extend((b,a));p0.extend((ceil((1-p)/t,Q),)*2);p1.extend((ceil(p*t,Q),)*2)
 old_by_dst=[[]for _ in range(N)]
 for i,b in enumerate(dst):old_by_dst[b].append(i)
 width=max(len(a)for a in old_by_dst)-1
 require(width<=5,"degree exceeds independent bounded arithmetic check")
 pre=np.full((M,width),M,dtype=np.int64)
 for i,a in enumerate(src):
    z=[j for j in old_by_dst[a]if j!=(i^1)]
    pre[i,:len(z)]=z
 p0=np.array(p0,dtype=np.int64);p1=np.array(p1,dtype=np.int64);w=p0+p1
 s0=np.array([labels.get(a)==1 for a in src]);s1=np.array([labels.get(b)==0 for b in dst])
 r=Fraction(max(sum(int(w[x])for x in pre[i]if x<M)for i in range(M)),Q)
 # Reverse-edge correspondence means the max continuation sums equals
 # producer max outgoing minus reverse. Verify contraction.
 require(0<r<1,"nonconvergent walk bound")
 x=np.stack((np.where(s0,(p0*S+Q-1)//Q,0),np.where(s0,(p1*S+Q-1)//Q,0)))
 terms=[]
 for l in range(1,K+1):
    m=[sum(map(int,z))for z in x[:,s1]]
    if l<15:require(not any(m),"logical walk below distance")
    else:
       term=sum(Fraction(m[j],S*t**(2*j-l))for j in range((l+1)//2,l+1))
       terms.append((l,term))
    if l==K:break
    require(int(x.max())*width<2**63,"sum arithmetic cap")
    padded=np.pad(x,((0,0),(0,1)));y=np.zeros_like(x)
    for j in range(width):y+=padded[:,pre[:,j]]
    require(int(y.max())*int(w.max())+Q<2**63,"fixedpoint multiply cap")
    z=np.zeros((len(x)+1,M),np.int64);z[:-1]+=y*p0;z[1:]+=y*p1
    x=(z+Q-1)//Q
 finite=sum(v for _,v in terms)
 terminal=Fraction(sum(sum(map(int,z))for z in x),S)
 tail=terminal*r/(1-r);total=finite+tail
 return total,finite,tail,r,terms

def run():
 receipt=json.loads((Q/'scale_10m_receipt.json').read_text());require(receipt['logical_blocks']==10_000_000,"scale mismatch")
 rows=[];vals=[]
 for basis in 'xz':
    row=[r for r in receipt['graph_rows']if r['d']==15 and r['basis']==basis][0]
    c,dem,E,labels,adj=graph(basis,15)
    p=row['proof'];require(p['t']==28 and p['K']==31 and p['fixedpoint_state_scale']==10**16 and p['fixedpoint_weight_scale']==1000,"unexpected proof parameters")
    u,f,t,r,terms=count_independent(E,labels,adj,p['t'])
    require(dig(f'{u.numerator}/{u.denominator}'.encode())==p['exact_sha256'] and dec(u)==p['per_logical_upper'] and dec(f)==p['finite_upper'] and dec(t)==p['tail_upper'] and dec(r)==p['r_upper'],"independent graph bound mismatch")
    require([[l,dec(v)]for l,v in terms]==p['term_uppers'],"finite path-length terms mismatch")
    N=10_000_000;require(dec(N*u)==row['joint_one_basis_upper'] and row['physical_per_logical']==len(c.get_final_qubit_coordinates()) and row['physical_for_10m']==N*len(c.get_final_qubit_coordinates()),"scaled resource/bound mismatch")
    vals.append(u);rows.append(dict(basis=basis,distance=15,physical_per_logical=len(c.get_final_qubit_coordinates()),detectors=c.num_detectors,graph_edges=len(E),per_logical_upper=dec(u),joint_10m_one_basis_upper=dec(N*u),exact_sha256=p['exact_sha256']))
    print(basis,dec(N*u),flush=True)
 total=10_000_000*sum(vals);claimed=[r for r in receipt['graph_rows']if r['d']==15 and r['basis']=='z'][0]
 require(dec(total)==claimed['both_bases_union_upper']and dig(f'{total.numerator}/{total.denominator}'.encode())==claimed['both_bases_exact_sha256']and total<Fraction(1,2000),"both basis union certificate mismatch")
 # Same independent CSS matrix/census as previous audit, exact 10M composition.
 lut,counts=css_table();p=[Fraction(999,1000),Fraction(1,3000),Fraction(1,3000),Fraction(1,3000)];css=[]
 for l,row in enumerate(receipt['css_rows'],1):
    p=[sum(Fraction(num)*math.prod(pr**k for pr,k in zip(p,exp))for exp,num in c.items())for c in counts]
    q=sum(p[1:]);u=min(Fraction(1),10_000_000*q)
    require(q>=0 and sum(p)==1 and dec(q)==row['per_logical_any_pauli_upper'] and dec(u)==row['joint_10m_failure_union_upper'] and dig(f'{q.numerator}/{q.denominator}'.encode())==row['logical_probability_sha256'],"CSS scale certificate mismatch")
    css.append(dict(level=l,logical_probability_upper=dec(q),union_10m_upper=dec(u),strictly_below_target=u<Fraction(1,2000),physical_data_wires=10_000_000*7**l))
 out=dict(passed=True,scope="independent d15 graphlike phenomenological memory tilted path count with exact outward integer rounding, combined separate X/Z 10M logical union bound; ideal gates/reset, independent data and readout faults, NOT fully noisy quantum computation; exact CSS perfect-recovery model separate",
    graph_rows=rows,both_bases_union_10m_upper=dec(total),both_bases_strictly_below_target=True,modeled_physical_wires_per_basis=10_000_000*449,css_rows=css)
 (P/'qec10m-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out),flush=True)
if __name__=="__main__":run()

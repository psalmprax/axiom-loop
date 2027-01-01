"""Independent R3 phenomenological randomized matching bound replay.
Uses existing independent graph extraction (not QEC optimizer's graph code)
and explicit predecessor adjacency DP with separate aggregate state.
"""
import sys,json,hashlib
from pathlib import Path
from fractions import Fraction
import numpy as np
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
sys.path.insert(0,str(ROOT/'qos100k/audit'))
from qec10m_audit import graph
from qec_audit import ceil_fraction
def require(v,msg):
    if not v:raise ValueError(msg)
def dig(s):return hashlib.sha256(s).hexdigest()
def up(x):return ceil_fraction(x,30)
def count(E,labels,adj,d,t,Q=10000,S=10**16,K=31,M=64):
    src=[];dst=[];p0=[];p1=[]
    ceiling=lambda x:(x.numerator*Q+x.denominator-1)//x.denominator
    for a,b,l,p,m in E:
        src.extend((a,b));dst.extend((b,a));p0.extend((ceiling((1-p)/t),)*2);p1.extend((ceiling(p*t),)*2)
    src=np.array(src);dst=np.array(dst);p0=np.array(p0,dtype=np.int64);p1=np.array(p1,dtype=np.int64);w=p0+p1
    n=len(src);incoming=[[]for _ in adj]
    for i,b in enumerate(dst):incoming[b].append(i)
    width=max(map(len,incoming))-1;pre=np.full((n,width),n,dtype=np.int64)
    for i,a in enumerate(src):
        z=[j for j in incoming[a]if j!=(i^1)];pre[i,:len(z)]=z
    r=Fraction(max(sum(int(w[j])for j in row if j<n)for row in pre),Q);require(r<1,'tail contraction')
    start=np.array([labels.get(a)==1 for a in src]);end=np.array([labels.get(b)==0 for b in dst])
    x=np.stack((np.where(start,p0*(S//Q),0),np.where(start,p1*(S//Q),0)))
    ag=x.sum(axis=0);terms=[];by={};
    for l in range(1,K+1):
        m=[sum(map(int,z))for z in x[:,end]]
        if l<d:require(not any(m),'logical path below distance')
        else:
            term=Fraction(0)
            for j in range((l+1)//2,l+1):
                z=(Fraction(M+1,2*M)if 2*j==l else 1)*Fraction(m[j],S*t**(2*j-l));term+=z;by[j]=by.get(j,Fraction(0))+z
            terms.append((l,term))
        if l==K:break
        require(int(x.max())*width<2**63 and int(ag.max())*width<2**63,'sum overflow')
        # Predecessors differ from producer's sum-minus-immediate-reverse.
        padded=np.pad(x,((0,0),(0,1)));pa=np.pad(ag,(0,1))
        y=np.zeros_like(x);ya=np.zeros_like(ag)
        for j in range(width):
            y+=padded[:,pre[:,j]];ya+=pa[pre[:,j]]
        require(int(y.max())*int(w.max())+Q<2**63 and int(ya.max())*int(w.max())+Q<2**63,'multiplication overflow')
        z=np.zeros((len(x)+1,n),np.int64);z[:-1]+=y*p0;z[1:]+=y*p1
        x=(z+Q-1)//Q;ag=(ya*w+Q-1)//Q
    finite=sum(t for _,t in terms);tail=Fraction(sum(map(int,ag)),S)*r/(1-r);total=finite+tail
    return total,finite,tail,r,terms,by
def main():
    q=ROOT/'qos-r3/qec';summary=json.loads((q/'receipt.json').read_text());rows=[]
    for width,d,tag in [(100000,11,'w100k'),(10000000,13,'w10m')]:
        inc=summary['runs'][tag+'_resume']['incumbent'];path=q/(tag+'.json.proofs')/(inc['id']+'.json');a=json.loads(path.read_text())
        require(dig(path.read_bytes())==inc['artifact_sha256'],'R3 proof artifact mismatch')
        contract=a['contract'];require(contract['logical_width']==width and contract['noise']=={'data_x':'1/1000','data_z':'1/1000','gate':'0','independent_faults':True,'readout':'1/1000','reset':'0'} and contract['rounds']=='distance' and contract['tie_range']==64 and contract['joint_failure_budget']=='1/2000','model scope mismatch')
        vals=[];brows=[]
        for basis in 'xz':
            c,dem,E,labels,adj=graph(basis,d)
            p=a['proofs'][basis];require(p['t']==30 and p['K']==31 and p['fixedpoint_weight_scale']==10000 and p['fixedpoint_state_scale']==10**16 and p['tie_probability_upper']=='65/128','fixedpoint identity')
            v,f,t,r,terms,_=count(E,labels,adj,d,30)
            h=dig(f'{v.numerator}/{v.denominator}'.encode())
            require(h==p['exact_sha256'] and up(v)==p['per_logical_upper'] and up(f)==p['finite_upper'] and up(t)==p['tail_upper'] and up(r)==p['r_upper'] and [[j,up(x)]for j,x in terms]==p['term_uppers'],'independent R3 algebra mismatch')
            require(len(c.get_final_qubit_coordinates())==inc['physical_per_logical'],'resource mismatch')
            vals.append(v);brows.append(dict(basis=basis,detectors=c.num_detectors,graph_edges=len(E),exact_sha256=h,upper=up(v),distance=d,physical_per_logical=len(c.get_final_qubit_coordinates())))
        total=width*sum(vals)
        # R3 stores an outward upper from each already-rounded per-basis bound.
        bound=width*sum(Fraction(a['proofs'][b]['per_logical_upper'])for b in 'xz')
        require(bound>=total and bound==Fraction(inc['joint_upper'])and bound<Fraction(1,2000),'combined bound mismatch')
        rows.append(dict(logical_width=width,incumbent_id=inc['id'],proof_raw_sha256=dig(path.read_bytes()),distance=d,rows=brows,joint_exact_numerator=str(total.numerator),joint_exact_denominator=str(total.denominator),joint_upper=up(bound),modeled_physical_qubits=width*inc['physical_per_logical'],below_target=True))
    out=dict(passed=True,rows=rows,scope='independent exact graphlike path count at R3 accepted tilt=30, separate X/Z memory union, independent data/readout Bernoulli .001 ideal gates/reset, tie-averaged randomized decoder; no real extraction gate noise guarantee')
    (P/'r3-bound-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()

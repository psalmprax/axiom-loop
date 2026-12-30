"""Exact bounded three-bit repetition-code X-error recovery under stated classical noise.
Finite probabilistic bridge trace and independent enumeration; not general quantum fault tolerance.
"""
from pathlib import Path
import sys,json,random,itertools
from fractions import Fraction as F
P=Path(__file__).parent
sys.path.insert(0,str(P.parents[1]/'bridge100000/engine'))
from local_trace import certify,verify_certificate
B=(0,1);CHOICES=(0,1,2,4)
def bits(n):return tuple((n>>i)&1 for i in range(3))
def syn(n):
    a,b,c=bits(n);return (a^b,b^c)
standard={(0,0):0,(1,0):1,(1,1):2,(0,1):4}
def bern(b,p):return p if b else 1-p
def joint_errors(ps,qs):
    out={}
    for e in range(8):
        prior=F(1)
        for b,p in zip(bits(e),ps):prior*=bern(b,p)
        s=syn(e)
        for y in itertools.product(B,repeat=2):
            out[(e,y)]=prior*bern(y[0]^s[0],qs[0])*bern(y[1]^s[1],qs[1])
    assert sum(out.values())==1;return out
def correct_distribution(c,r):
    return [(0,F(1))]if not c else [(c,1-r),(0,r)]
def expected(joint,policy,r):
    restored=F(0);logical=F(0)
    for (e,y),p in joint.items():
        for actual,x in correct_distribution(policy[y],r):
            residual=e^actual
            restored+=p*x*(residual==0)
            logical+=p*x*(sum(bits(residual))>=2)
    return restored,logical
def optimal(joint,r):
    out={}
    for y in itertools.product(B,repeat=2):
        def credit(c):return sum(joint[(e,y)]*q for e in range(8)for a,q in correct_distribution(c,r)if e==a)
        out[y]=max(CHOICES,key=lambda c:(credit(c),-c))
    return out
def pareto(joint,r):
    ys=list(itertools.product(B,repeat=2));rest0,log0=expected(joint,standard,r)
    cells={}
    for y in ys:
        for c in CHOICES:
            rest=log=F(0)
            for e in range(8):
                for a,p in correct_distribution(c,r):
                    z=e^a;w=joint[e,y]*p;rest+=w*(z==0);log+=w*(sum(bits(z))>=2)
            cells[y,c]=(rest,log)
    winner=None
    for cs in itertools.product(CHOICES,repeat=4):
        rest=sum(cells[y,c][0]for y,c in zip(ys,cs));log=sum(cells[y,c][1]for y,c in zip(ys,cs))
        if rest<rest0 or log>log0:continue
        key=(rest,-log,tuple(-c for c in cs))
        if winner is None or key>winner[0]:winner=(key,dict(zip(ys,cs)))
    assert winner is not None
    return winner[1]
def fstr(x):return str(F(x))
def graph(ps,qs,policy,r):
    # variables all physical bit errors e, reported syndrome y, actual correction c (8 masks);
    # explicit output predicates restored and logical error (ideal final majority decode).
    v={'e0':2,'e1':2,'e2':2,'y0':2,'y1':2,'c':8,'restored':2,'logical':2}
    fs=[{'scope':[f'e{i}'],'values':[fstr(1-p),fstr(p)]}for i,p in enumerate(ps)]
    for i,q in enumerate(qs):
        fs.append({'scope':[f'e{i}',f'e{i+1}',f'y{i}'],'values':[fstr(bern(a^b^y,q))for a,b,y in itertools.product(B,repeat=3)]})
    values=[]
    for y0,y1,c in itertools.product(B,B,range(8)):
        prob=sum(q for a,q in correct_distribution(policy[(y0,y1)],r)if a==c)
        values.append(fstr(prob))
    fs.append({'scope':['y0','y1','c'],'values':values})
    for name in ('restored','logical'):
        values=[]
        for a,b,c0,c,y in itertools.product(B,B,B,range(8),B):
            e=a+(b<<1)+(c0<<2);z=e^c
            k=(z==0)if name=='restored'else sum(bits(z))>=2
            values.append(int(y==k))
        fs.append({'scope':['e0','e1','e2','c',name],'values':values})
    return {'semiring':'probability','variables':v,'factors':fs,'keep':['restored','logical'],'normalize':False}
def main():
    rows=[];rng=random.Random(301231);wins=0;logical_losses=0;base_tot=opt_tot=F(0)
    for i in range(96):
        ps=[F(rng.randrange(1,21),100)for _ in range(3)]
        qs=[F(rng.randrange(0,21),100)for _ in range(2)]
        if i%12==0:ps=[F(i//12+1,100)]*3;qs=[F(0)]*2
        r=F(0) if i%12==0 else F(rng.randrange(0,21),100)
        j=joint_errors(ps,qs);alt=pareto(j,r)
        expected_a,log_a=expected(j,standard,r);expected_b,log_b=expected(j,alt,r)
        assert expected_b>=expected_a and log_b<=log_a;wins+=expected_b>expected_a;logical_losses+=log_b>log_a
        if not any(qs)and r==0 and ps[0]==ps[1]==ps[2]:
            p=ps[0];assert log_a==3*p*p-2*p**3
        outputs=[]
        for policy,rest,log in [(standard,expected_a,log_a),(alt,expected_b,log_b)]:
            s=graph(ps,qs,policy,r);c=certify(s);assert verify_certificate(s,c)
            vals=list(map(F,c['output']['values']));assert sum(vals)==1 and vals[2]+vals[3]==rest and vals[1]+vals[3]==log
            outputs.append({'policy':{str(k):a for k,a in policy.items()},'spec_sha256':c['spec_sha256'],'restoration':fstr(rest),'logical_error':fstr(log),'peak_local_assignments':c['peak_local_assignments']})
        base_tot+=expected_a;opt_tot+=expected_b
        rows.append({'physical_bit_flip':list(map(fstr,ps)),'syndrome_report_flip':list(map(fstr,qs)),'correction_gate_failure':fstr(r),'baseline':outputs[0],'optimized':outputs[1],'strict_restoration_win':expected_b>expected_a,'logical_error_regression':log_b>log_a})
    n=len(rows);out={'scope':'synthetic X-only 3-bit repetition code, ideal syndrome extraction with reported bit flips and failed X recovery; exhaustive 256 admissible deterministic maps maximize restoration with no modeled logical regression; not fault-tolerant threshold or new QEC code','cases':n,'strict_modeled_restoration_improvements':wins,'baseline_mean_restoration':fstr(base_tot/n),'optimized_mean_restoration':fstr(opt_tot/n),'logical_error_regressions':logical_losses,'max_local_assignments':max(r['optimized']['peak_local_assignments']for r in rows),'rows':rows}
    (P/'qec-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='rows'})
if __name__=='__main__':main()

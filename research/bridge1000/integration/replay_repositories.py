"""Opt-in cross-repository reference replay; preserves all production gates."""
from pathlib import Path
import sys,json,hashlib,copy,random,tempfile
from fractions import Fraction as F
from itertools import product
R=Path(__file__).parent
sys.path[:0]=[str(R/'sources'),str(R.parent/'engine')]
from representation_bridge import certify,verify,transport_certificate,optimize,Refused
from axiom_gtc.tensor import Tensor,contract
from axiom_loop.core import Ledger,FrozenHoldout,IntegrityError,digest,PairedResult,gate
from scientia_x.verification import verify_polynomial_equivalence
from apedp_referee.experiment_ledger import FullLineageExperimentLedger,DatasetRole,fingerprint_holdout_slice,HoldoutContaminationError
from metrology.certified_minimax import verify as minimax_verify

def f(x):return str(F(x))
def exact_dot(a,b):
    s={'semiring':'rational','variables':{'j':len(a)},'factors':[{'scope':['j'],'values':[f(v)for v in a]},{'scope':['j'],'values':[f(v)for v in b]}],'keep':[]}
    c=certify(s);assert verify(s,c);return F(c['output']['values'][0]),c['spec_sha256']
def gtc():
    rows=[];rng=random.Random(301227)
    for i in range(16):
        m,k,n=2+i%3,2+(i//3)%3,2+(i//9)%3
        a=[F(rng.randrange(-5,6),rng.randrange(1,5))for _ in range(m*k)]
        b=[F(rng.randrange(-5,6),rng.randrange(1,5))for _ in range(k*n)]
        expected=contract(Tensor((m,k),a),Tensor((k,n),b),[1],[0])
        s={'semiring':'rational','variables':{'i':m,'j':k,'l':n},'factors':[{'scope':['i','j'],'values':[f(v)for v in a]},{'scope':['j','l'],'values':[f(v)for v in b]}],'keep':['i','l']}
        c=certify(s);assert verify(s,c);assert tuple(map(F,c['output']['values']))==expected.data
        t=transport_certificate(s,state_permutations={'j':list(reversed(range(k)))},axis_orders={0:['j','i']})
        assert list(map(F,t['pullback_values']))==list(expected.data)
        rows.append({'spec_sha256':c['spec_sha256'],'shape':[m,k,n],'exact_contract':True,'exact_chart':True})
    return rows

V=lambda v:['var',v];C=lambda v:['const',v];A=lambda a,b:['add',a,b];M=lambda a,b:['mul',a,b];S=lambda a,b:['sub',a,b]
def pe(e,x):
    k=e[0]
    if k=='var':return F(x)
    if k=='const':return F(e[1])
    a,b=pe(e[1],x),pe(e[2],x)
    return {'add':lambda:a+b,'sub':lambda:a-b,'mul':lambda:a*b,'div':lambda:a/b}[k]()
def polynomial_table(pol,grid):
    # Independent factor contraction of exact monomial normal form.
    n=max(1,len(pol));co=[F(*p['coefficient'])for p in pol] or [F(0)]
    vals=[f(F(x)**p['powers'][0])for x in grid for p in (pol or [{'powers':[0]}])]
    s={'semiring':'rational','variables':{'x':len(grid),'term':n},'factors':[{'scope':['term'],'values':list(map(f,co))},{'scope':['x','term'],'values':vals}],'keep':['x']}
    c=certify(s);return list(map(F,c['output']['values'])),c['spec_sha256']
def scientia():
    rows=[];x=V('x')
    for i in range(16):
        a,b,c=i-7,1+i%4,2-i%5
        left=M(A(M(C(a),x),C(b)),A(x,C(c)))
        right=A(A(M(C(a),M(x,x)),M(C(a*c+b),x)),C(b*c+(1 if i%4==0 else 0)))
        v=verify_polynomial_equivalence(left,right,variables=['x'])
        # Degree <=2; 3 distinct evaluation points are decisive for Q-polynomials.
        grid=[-2,0,3]
        L,h1=polynomial_table(v.certificate['left_normal_form'],grid)
        Q,h2=polynomial_table(v.certificate['right_normal_form'],grid)
        assert L==[pe(left,t)for t in grid] and Q==[pe(right,t)for t in grid]
        assert (L==Q)==(v.status=='VERIFIED_EQUIVALENT')==(i%4!=0)
        rows.append({'status':v.status,'grid':grid,'degree_bound':2,'bridge_hashes':[h1,h2]})
    bad=verify_polynomial_equivalence(['div',x,x],C(1),variables=['x'])
    assert bad.status=='UNRESOLVED';rows.append({'status':'UNRESOLVED','control':'domain-changing division refused'})
    return rows
def loop():
    rows=[]
    with tempfile.TemporaryDirectory()as d:
        p=Path(d)/'evidence.jsonl';led=Ledger(p)
        tasks=[{'seed':i,'states':2+i%2}for i in range(12)]
        frozen=FrozenHoldout.freeze('representation',tasks,digest);frozen.check()
        for t in tasks:
            s={'semiring':'counting','variables':{'v':t['states']},'factors':[{'scope':['v'],'values':[1+t['seed']+j for j in range(t['states'])]}],'keep':[]}
            c=certify(s);assert verify(s,c)
            rows.append({'task':t,'receipt':c['spec_sha256'],'event_hash':led.append('research_bridge_verified',{'task':t,'proof':c['spec_sha256']})})
        assert led.verify()==led.head
        assert all(r['kind']=='research_bridge_verified' for r in led.records())
        bad=copy.deepcopy(c);bad['output']['values'][0]+=1;assert not verify(s,bad)
        try:frozen.assert_disjoint([digest(tasks[0])]);raise AssertionError('reuse admitted')
        except IntegrityError:pass
        tied=PairedResult.from_costs('representation',[1]*12,[1]*12)
        assert gate([tied])[0] is False
        # Tamper ledger actual source gate.
        z=p.read_text();p.write_text(z.replace('research_bridge_verified','promote',1))
        try:led.verify();raise AssertionError('tamper admitted')
        except IntegrityError:pass
        rows.append({'holdout_reuse_refused':True,'tie_promotion_refused':True,'ledger_tamper_refused':True,'certificate_tamper_refused':True})
    return rows
def apedp():
    rows=[]
    # Dimensional multiplications are integer exponent addition, not physical law validation.
    lean=(R/'sources/apedp_referee/Dimensions.lean').read_text()
    assert 'massExp + b.massExp' in lean and 'lengthExp * n' in lean
    for i in range(12):
        # Exponent-vector power law = exact signed dot on exponent coefficients.
        exps=[(1,0,0),(0,1,0),(0,0,1),(1,1,-2)];powers=[i%4-2,2-i%3,i%5-2,1-i%2]
        direct=[sum(p*e[j] for p,e in zip(powers,exps))for j in range(3)]
        actual=[exact_dot(powers,[e[j]for e in exps])[0] for j in range(3)]
        assert actual==direct
        rows.append({'dimensions':[int(z)for z in actual],'equal_to_source_definition':True})
    with tempfile.TemporaryDirectory() as d:
        l=FullLineageExperimentLedger(Path(d)/'evidence.jsonl',require_holdout_fingerprint=True)
        for k in ('bridge-a','bridge-b'):l.register_candidate(k,'research','synthetic finite representation only')
        data=[[1,2],[4,6],[9,11],[16,18]]
        fp=fingerprint_holdout_slice(data,index=[1,2,3,4])
        l.record_data_exposure('bridge-a','synthetic','original',DatasetRole.CONFIRMATION_HOLDOUT,outcome_status='FAILED',fingerprint=fp)
        # Coordinate relabel must not create another holdout.
        q=fingerprint_holdout_slice([[r[1],r[0]]for r in data],index=[1,2,3,4])
        try:l.record_data_exposure('bridge-b','synthetic','renamed',DatasetRole.CONFIRMATION_HOLDOUT,fingerprint=q);raise AssertionError('holdout reuse admitted')
        except HoldoutContaminationError:pass
        assert l.is_holdout_burned('synthetic','original')
        rows.append({'actual_guard_rejects_relabelled_holdout':True,'no_new_lean_kernel_replay':True,'no_scientific_promotion':True})
    return rows
def mag():
    rows=[]
    # Abstract exact primal-dual linear readout arithmetic, no device model.
    for i in range(16):
        a,b=F(i%5+1),F((i+2)%7+1);cols=[(F(1),F(0)),(F(0),F(1)),(F(1),F(1))]
        target=[a,b];limits=[F(1),F(1),F(3)];w=[a,b,F(0)];dual=[F(1),F(1)]
        assert minimax_verify(cols,target,limits,w,dual)
        x=[exact_dot(w,row)[0]for row in zip(*cols)];assert x==target
        assert all(abs(exact_dot(c,dual)[0])<=e for c,e in zip(cols,limits))
        primal=exact_dot(list(map(abs,w)),limits)[0];d=exact_dot(target,dual)[0];assert primal==d
        assert not minimax_verify(cols,target,limits,[a,b,F(1)],dual)
        rows.append({'abstract_certificate_exact':True,'tamper_refused':True,'objective':f(primal)})
    return rows

def main():
    pins=json.loads((R/'source-pins.json').read_text())
    for p in pins:
        data=(R/'sources'/p['local']).read_bytes()
        assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==p['git_blob_sha']
    result={}
    for name,run in [('AXIOM-GTC',gtc),('SCIENTIA-X',scientia),('AXIOM-LOOP',loop),('APEDP',apedp),('MAG-GRAV',mag)]:
        result[name]=run();print(name,len(result[name]),'checks')
    out={'scope':'opt-in replay of pinned existing narrow reference entrypoints; not merged or production-adopted','source_pin_count':len(pins),'checks':sum(len(v)for v in result.values()),'rows':result}
    (R/'repo-replay.json').write_text(json.dumps(out,indent=2)+'\n');print('complete',out['checks'])
if __name__=='__main__':main()

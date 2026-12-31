"""AXIOM-NEXUS R1 geometry/representation transfer, units 33–48.
Real pinned stage producers and independent APEDP checkers; exact finite domains only.
"""
from __future__ import annotations
import copy, functools, hashlib, importlib, importlib.util, itertools, json, random, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(__file__).resolve().parent
PINS={'axiom-loop':'91fe28bb09c20a22acb2413d4f656a30fd34bdf4','axiom-gtc':'eed94a2069f0011530ac3030bf68c30ec777ab29','non-neural-program-search':'e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7','science':'c21bfb37d480104425bac447fd7571a894779f3b'}
LOOP='axiom-loop';GTC='axiom-gtc';SCI='non-neural-program-search';AP='science'
LBR='axiom_loop/research/omega_adelic.py';GAD='src/axiom_gtc/omega_adelic.py';GSU='src/axiom_gtc/omega_adelic_support.py';GTO='src/axiom_gtc/omega_tower_field.py';GAT='src/axiom_gtc/omega_actual_tower.py';AFI='apedp_dyn/omega_field_isotopy_certificate.py';AAD='apedp_dyn/omega_adelic_arithmetic.py';ASY='apedp_dyn/omega_qdc_symbolic.py';SPF='src/scientia_x/projected_field_tensor.py';SEM='research/partial-shtuka-bridge/semilinear_equations.py';DUAL='research/weighted-chart-r10/mask/PROOF.md'

def jsonable(x):
    if type(x) is tuple:return [jsonable(y) for y in x]
    if type(x) is list:return [jsonable(y) for y in x]
    if type(x) is dict:return {str(k):jsonable(v) for k,v in x.items()}
    if x is None or type(x) in (str,int,bool):return x
    raise TypeError(type(x))

@functools.lru_cache(None)
def head(path):return subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True).strip()
def source(repos,slug,path):
    root=Path(repos[slug]).resolve();rev=head(root)
    if rev!=PINS[slug]:raise ValueError(f'{slug} stage pin mismatch: {rev}')
    raw=(root/path).read_bytes()
    return {'repository':'psalmprax/'+slug,'revision':rev,'path':path,'sha256':hashlib.sha256(raw).hexdigest()}
def init(repos):
    for slug in PINS:
        root=Path(repos[slug]).resolve();assert head(root)==PINS[slug]
        pp=root/'src' if slug in (GTC,SCI) else root
        if str(pp) not in sys.path:sys.path.insert(0,str(pp))
    import axiom_loop
    contract=P.parent/'contract'/'axiom_loop'
    if contract.is_dir() and str(contract) not in axiom_loop.__path__:axiom_loop.__path__.append(str(contract))
    from axiom_loop.nexus.contract import make_problem,make_candidate,make_receipt,finite_field,validate_problem,validate_candidate,validate_receipt
    return make_problem,make_candidate,make_receipt,finite_field,validate_problem,validate_candidate,validate_receipt

def mod_file(repos,slug,path,name):
    spec=importlib.util.spec_from_file_location(name,Path(repos[slug])/path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def mul(a,b,p):
    # Independent carryless multiplication followed by polynomial long division.
    raw=0;d=p.bit_length()-1
    for i in range(d):
        if b>>i&1:raw^=a<<i
    while raw.bit_length()>d:raw^=p<<(raw.bit_length()-p.bit_length())
    return raw

def powers(x,k,p):
    for _ in range(k):x=mul(x,x,p)
    return x

def xor(xs):
    z=0
    for x in xs:z^=x
    return z

def linear(cols,x):return xor(c for i,c in enumerate(cols)if x>>i&1)
def dot(x,y):return (x&y).bit_count()&1

def refused(fn):
    try:fn()
    except (ValueError,AssertionError):return True
    return False

def identity_terms(d,p):return [(1<<i,1<<j,mul(1<<i,1<<j,p))for i in range(d)for j in range(d)]

def literal_run(gates,state):
    for op,*q in gates:
        if op=='X':state^=1<<q[0]
        elif op=='CX':state^=((state>>q[0])&1)<<q[1]
        elif op=='CCX':state^=((state>>q[0])&(state>>q[1])&1)<<q[2]
        else:raise ValueError('unsupported literal gate')
    return state


def frobenius_compile(unit,repos):
    from axiom_loop.research.omega_adelic import compile_frobenius_multiply
    from apedp_dyn.omega_qdc_symbolic import verify_symbolic
    k=(0,1,6,11)[unit-33];p=0x1053;r=compile_frobenius_multiply(p,k)
    rng=random.Random(310000+unit);cases=[(1<<i,1<<j,rng.randrange(4096))for i in range(12)for j in range(12)]+[(rng.randrange(4096),rng.randrange(4096),rng.randrange(4096))for _ in range(64)]+[(0,0,4095)]
    mismatch=0
    for a,b,t in cases:
        s=a|(b<<12)|(t<<24);expected=s^(mul(powers(a,k,p),b,p)<<24)
        mismatch+=literal_run(r['gates'],s)!=expected
    poison=[*r['gates'],('X',24)];negative=refused(lambda:verify_symbolic(r['problem'],36,poison))
    observed={'literal_tests':len(cases),'literal_mismatches':mismatch,'tampered_refused':negative,'basis_products':r['basis_certificate']['basis_products'],'ccx':r['certificate']['ccx'],'cx':r['certificate']['cx'],'baseline_cx':r['baseline_certificate']['cx'],'symbolic_method':r['certificate']['method']}
    expected={'literal_tests':209,'literal_mismatches':0,'tampered_refused':True,'basis_products':288,'ccx':42,'symbolic_method':'EXACT_SYMBOLIC_NONLINEAR_ORACLE'}
    paths=[(GTC,GAD),(AP,ASY),(LOOP,LBR),(AP,AAD),(AP,AFI),(GTC,GTO),(GTC,GAT),(AP,'apedp_dyn/omega_qdc_virtual.py'),(AP,'apedp_dyn/omega_qdc_measurement.py'),(AP,'apedp_dyn/omega_qdc_certificate.py')]
    return observed,expected,{'field_polynomial':p,'frobenius_power':k},jsonable({'gates':r['gates'],'symbolic_spec':r['problem'],'producer_arithmetic':r['arithmetic']}),paths,'GF(4096) fused Frobenius-multiply arbitrary-target XOR; independent exact ANF and bounded literal bit replay; no full decoder/physical claim'


def support_case(unit,repos):
    from axiom_loop.research.omega_adelic import recover_support
    from apedp_dyn.omega_adelic_arithmetic import verify_support
    d,p,t,w=((4,19,3,0),(6,67,5,3),(8,0x11b,8,4),(12,0x1053,35,35))[unit-37]
    rng=random.Random(310000+unit);support=sorted((x,rng.randrange(1,1<<d))for x in rng.sample(range(1,1<<d),w));s=[0]*(2*t)
    for x,a in support:
        v=a
        for i in range(2*t):v=mul(v,x,p);s[i]^=v
    r=recover_support(p,s,t);result=r['result'];got=sorted(tuple(x)for x in result['support']);bad=copy.deepcopy(result)
    if w:bad['support'][0][1]^=1
    else:bad['locator'].append(1)
    negative=refused(lambda:verify_support(p,s,t,bad));obs={'support':jsonable(got),'weight':r['certificate']['weight'],'syndromes':r['certificate']['syndromes'],'tampered_refused':negative,'method':r['certificate']['method']};exp={'support':jsonable(support),'weight':w,'syndromes':2*t,'tampered_refused':True,'method':'EXACT_LEGAL_SYNDROME_SUPPORT'}
    return obs,exp,{'polynomial':p,'t':t,'syndrome':s},jsonable(result),[(GTC,GSU),(AP,AAD),(LOOP,LBR),(GTC,GAD),(AP,AFI),(AP,'apedp_dyn/omega_qdc_certificate.py')],'Bounded legal finite-field support recovery from 2t moments; producer BM/root solve, independent APEDP Vandermonde certificate; host only'


def projected_field(unit,repos):
    from scientia_x.projected_field_tensor import recover_projected_field
    from apedp_dyn.omega_field_isotopy_certificate import verify_terms
    d,p=((3,11),(4,19),(5,37),(6,67))[unit-41];o=d-1
    a=[1<<i for i in range(d)];b=a.copy();a[0]^=a[1];b[-1]^=b[0];mask=(1<<o)-1
    T=[[mul(x,y,p)&mask for y in b]for x in a]
    matrices=[[sum(((T[i][j]>>k)&1)<<j for j in range(d))for i in range(d)]for k in range(o)]
    terms=identity_terms(d,p);r=recover_projected_field(matrices,d,d,d,p,terms)
    if not r:raise AssertionError('unexpected projected field refusal')
    cert=verify_terms(T,r['factors']);err=0
    for x in range(1<<d):
        for y in range(1<<d):
            v=xor(z for l,m,z in r['factors']if dot(l,x)and dot(m,y));err+=v!=(mul(linear(a,x),linear(b,y),p)&mask)
    poison=copy.deepcopy(T);poison[0][0]^=1
    neg=refused(lambda:verify_terms(poison,r['factors']))
    obs={'basis_pairs':cert['basis_pairs'],'exhaustive_pairs':1<<(2*d),'mismatches':err,'tampered_refused':neg,'left_rank':r['left_rank'],'right_rank':r['right_rank'],'output_rank':r['output_rank'],'factor_count':len(r['factors'])};exp={'basis_pairs':d*d,'exhaustive_pairs':1<<(2*d),'mismatches':0,'tampered_refused':True,'left_rank':d,'right_rank':d,'output_rank':o}
    return obs,exp,{'degree':d,'polynomial':p,'left_columns':a,'right_columns':b,'output_bits':o,'tensor':T},jsonable(r),[(SCI,SPF),(AP,AFI)],'SCIENTIA-X recognizes projected GF(2^d) multiplication in scrambled coordinates; APEDP independently verifies full bilinear basis, literal exhaustive small field pairs; no global rank-optimality claim'


def dual_mask(unit,repos):
    from axiom_gtc.omega_adelic import optimize_square_chain
    from apedp_dyn.omega_adelic_arithmetic import verify_square_chain
    p=0x1053;k=(1,11)[unit-45];r=optimize_square_chain(p,[k]);cert=verify_square_chain(r)
    cols=[powers(1<<i,k,p)for i in range(12)];invcols=[powers(1<<i,12-k,p)for i in range(12)]
    err=wrong=0
    for x in range(4096):
        y=linear(cols,x)
        if linear(invcols,y)!=x:err+=1
        for j in range(12):
            m=1<<j;dual=sum(dot(m,c)<<i for i,c in enumerate(invcols));err+=dot(dual,y)!=dot(m,x);wrong+=dot(linear(cols,m),y)!=dot(m,x)
    bad=copy.deepcopy(r);bad['cycle_shift']=(bad['cycle_shift']+1)%12
    neg=refused(lambda:verify_square_chain(bad));obs={'basis_vectors':cert['basis_vectors'],'roundtrip_cases':4096,'dual_pair_checks':49152,'mismatches':err,'wrong_dual_detected':wrong>0,'wrong_dual_mismatches':wrong,'tampered_refused':neg};exp={'basis_vectors':12,'roundtrip_cases':4096,'dual_pair_checks':49152,'mismatches':0,'wrong_dual_detected':True,'tampered_refused':True}
    return obs,exp,{'polynomial':p,'frobenius_power':k},jsonable({'square_chain':r,'columns':cols,'inverse_columns':invcols}),[(GTC,GAD),(AP,AAD),(LOOP,DUAL),(AP,AFI)],'Finite GF(4096) Frobenius coordinate/inverse-transpose dual-mask transport. Basis masks extend linearly to arbitrary masks; no full decoder improvement'


def semilinear(unit,repos):
    from apedp_dyn.omega_qdc_symbolic import verify_symbolic
    from apedp_dyn.omega_field_isotopy_certificate import product
    m,p=((2,7),(3,11))[unit-47];s=mod_file(repos,LOOP,SEM,'nexus_semilinear_equations')
    a=((1,2),(0,1));b=((1,2),(0,1));q=s.inv(b,m,p);c=s.mm(s.mm(q,a,m,p),s.frob(b,m,p),m,p);wrong=s.mm(s.mm(q,a,m,p),b,m,p)
    def mv(A,x):return tuple(xor(product(y,z,p)for y,z in zip(row,x))for row in A)
    def sigma(x):return tuple(product(y,y,p)for y in x)
    # Build actual LOOP producer map in the new chart, independent source direct action expected.
    n=2*m;out=[[]for _ in range(n)];g=[];err=wrong_count=0;wrap=lambda x:x[0]|(x[1]<<m);decode=lambda x:(x&((1<<m)-1),x>>m)
    for i in range(n):
        x=decode(1<<i);y=mv(c,sigma(x));want=mv(q,mv(a,sigma(mv(b,x))))
        if y!=want:err+=1
        for j in range(n):
            if wrap(want)>>j&1:out[j].append(1<<i)
            if wrap(y)>>j&1:g.append(('CX',i,n+j))
    spec={'schema':'axiom.qdc.symbolic/v1','inputs':n,'outputs':out,'phase':[]}
    cert=verify_symbolic(spec,2*n,g)
    for i in range(1<<n):
        x=decode(i);y=mv(c,sigma(x));want=mv(q,mv(a,sigma(mv(b,x))));err+=y!=want;wrong_count+=mv(wrong,sigma(x))!=want
        d0=(i*17+3)&((1<<n)-1);err+=literal_run(g,i|(d0<<n))!=(i|((d0^wrap(want))<<n))
    neg=refused(lambda:verify_symbolic(spec,2*n,[*g,('X',n)]));obs={'basis_checks':n,'vector_checks':1<<n,'mismatches':err,'ordinary_similarity_wrong':wrong_count>0,'wrong_similarity_mismatches':wrong_count,'tampered_refused':neg,'method':cert['method']};exp={'basis_checks':n,'vector_checks':1<<n,'mismatches':0,'ordinary_similarity_wrong':True,'tampered_refused':True,'method':'EXACT_SYMBOLIC_NONLINEAR_ORACLE'}
    return obs,exp,{'polynomial':p,'matrix':jsonable(a),'chart':jsonable(b)},jsonable({'recharted_matrix':c,'gates':g,'symbolic_spec':spec}),[(LOOP,SEM),(AP,ASY),(AP,AFI),(AP,'apedp_dyn/omega_qdc_virtual.py'),(AP,'apedp_dyn/omega_qdc_measurement.py'),(AP,'apedp_dyn/omega_qdc_certificate.py')],'Finite semilinear rank-two coordinate covariance, independent APEDP GF arithmetic and exact binary symbolic map; ordinary similarity counterexample; not an absolute shtuka theorem'


def run_case(unit_id:int,repos:dict)->dict:
    if type(unit_id)is not int or not 33<=unit_id<=48:raise ValueError('geometry owns units33–48 only')
    make_problem,make_candidate,make_receipt,finite_field,validate_problem,validate_candidate,validate_receipt=init(repos)
    fn=frobenius_compile if unit_id<=36 else support_case if unit_id<=40 else projected_field if unit_id<=44 else dual_mask if unit_id<=46 else semilinear
    observed,expected,inputs,result,paths,scope=fn(unit_id,repos);sources=[source(repos,*x)for x in paths];passed=all(k in observed and observed[k]==v for k,v in expected.items())
    modulus=inputs.get('polynomial',inputs.get('field_polynomial'));degree=modulus.bit_length()-1
    field=finite_field(2,[(modulus>>i)&1 for i in range(degree+1)],[1]+[0]*(degree-1))
    encoding={'kind':'polynomial_bitmask','least_significant_bit':'constant_coefficient','field_unit':field}
    inputs={**inputs,'coordinate_encoding':encoding};result={'coordinate_encoding':encoding,'payload':result}
    problem=make_problem(domain='geometry',inputs=jsonable(inputs),objective=scope,assumptions=['Exact finite binary extension field in polynomial bitmask coordinates','Declared finite domain only'],units={},constraints=['No general absolute shtuka or complete decoder claim'],provenance=sources)
    candidate=make_candidate(problem,producer=sources[0],result=jsonable(result),provenance=[sources[0]],assumptions=problem['assumptions'])
    receipt=make_receipt(problem,candidate,verifier=sources[1],status='pass' if passed else 'fail',checks=[{'name':k,'passed':observed.get(k)==v,'evidence':{'observed':observed.get(k),'expected':v}}for k,v in expected.items()],provenance=sources[1:],reason=None if passed else 'independent exact comparison mismatch')
    validate_problem(problem);validate_candidate(candidate,problem);validate_receipt(receipt,problem,candidate)
    return {'unit_id':unit_id,'passed':passed,'observed':observed,'expected':expected,'scope':scope,'sources':sources,'problem':problem,'candidate':candidate,'receipt':receipt}

if __name__=='__main__':
    repos={k:str(P.parent/'repositories'/k)for k in PINS};rows=[run_case(k,repos)for k in range(33,49)];assert all(x['passed']for x in rows)
    (P/'receipt.json').write_text(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps([{'unit_id':r['unit_id'],'passed':r['passed'],'observed':r['observed']}for r in rows],indent=2))

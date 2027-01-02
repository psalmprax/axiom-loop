#!/usr/bin/env python3
"""R14 independently executed host companion discovery and checkpoint reuse.
Native Rust is a distinct implementation; --native optionally compares its ABI.
Run only from trusted, read-only companion checkouts with exact source pins.
"""
import argparse, copy, ctypes, hashlib, importlib, json, math, random, re, shutil, subprocess, sys
from fractions import Fraction as Q
from pathlib import Path
from functools import reduce

PINS={
 "loop": {
 "axiom_loop/geometry/invariants.py":"6816948e535b291e268b246d29bd8c31d21ebb03af5f69f028130676ffb36229",
 "axiom_loop/nexusq/scientific_dispatch.py":"eea003a89261fb854f659df507dda686cb4dd456b95c77b5de14aa8cc92d3181",
 "axiom_loop/nexusq/scientific_portfolio.py":"a91077223f2775a5bed29753aadabf8b633fa37ac6732d4ea2d6292902bd9ea6",
 "axiom_loop/nexusq/scientific/discovery/app.py":"cc2796c9a532a5dc51d09dfee9849f6a113ddd1add351a6eb84b701c33f27dd5",
 "axiom_loop/nexusq/scientific/discovery/implicit_geometry.py":"a57e9b5cbd7a3c70812237b853dd5f003a08fad3ed16357dbdfe598e831d1dc3",
 "axiom_loop/nexusq/scientific/discovery/implicit_geometry_verify.py":"7370521d46bd94f25635faf5d46000cf284f084b0aee432f376307e170e520a3"},
 "scientia":{"src/scientia_x/polynomial_trajectory.py":"4146d27ba01005e602dc975edac6809d918e7bab82ca9e45b237d8aabc753e3f",
 "src/scientia_x/linear_discovery.py":"71927799afa9b2623f89253f617f98b6832239b02ae3bded146221f14e82d638",
 "src/scientia_x/implicit_geometry.py":"a57e9b5cbd7a3c70812237b853dd5f003a08fad3ed16357dbdfe598e831d1dc3",
 "src/scientia_x/implicit_geometry_verify.py":"7370521d46bd94f25635faf5d46000cf284f084b0aee432f376307e170e520a3",
 "src/scientia_x/verification.py":"efb0572503d149310fb6e9be6d69adf16e677069994bccc44149c62f57dab2bf"},
 "gtc":{"src/axiom_gtc/rank2_skeleton.py":"6e152a32cdc73ab82c2c675177d58a130b2ad65a50c3dccabde1c20e49e3dc0f"}}
COMMITS={"loop":"7d80a0102f66b03aa117bf5ccbe48aeb76eb4e3b",
"scientia":"0a3909c751e5fd33c41ee7ae04170717ceb2e2d2",
"gtc":"bc163d2537d4444f2d0ea505785688c6a4c54df6"}
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):return sha(p.read_bytes())
def git(root,*args):return subprocess.check_output(["git","-C",str(root),*args],stderr=subprocess.PIPE)
def require(cond,msg):
    if not cond: raise AssertionError(msg)
def verify_sources(roots,commits):
    ans={}
    for project,root in roots.items():
        head=git(root,"rev-parse","HEAD").decode().strip()
        require(head==commits[project],f"wrong {project} checkout: {head}")
        files={}
        for rel,pin in PINS[project].items():
            f=root/rel
            require(not f.is_symlink() and f.is_file() and file_sha(f)==pin,f"pin mismatch {rel}")
            require(sha(git(root,"show",head+":"+rel))==pin,f"embedded Git blob mismatch {rel}")
            files[rel]=pin
        ans[project]={"commit":head,"source_sha256":files}
    return ans
def module(name,project,roots):
    m=importlib.import_module(name)
    p=Path(m.__file__).resolve()
    rel=str(p.relative_to(roots[project]))
    require(PINS[project].get(rel)==file_sha(p),"import provenance mismatch "+name)
    return m
def canonical(v):
    den=math.lcm(*(Q(x).denominator for x in v))
    a=[int(den*Q(x)) for x in v]
    g=math.gcd(*a);require(g!=0,"zero vector")
    a=[x//g for x in a]
    return a
# explicit sign normalization for relation vectors.
def primitive(v):
    a=canonical(v)
    return a if next(x for x in a if x)>0 else [-x for x in a]
def eval_vec(a,row):return sum(x*y for x,y in zip(a,row))
def c(x):return ("const",int(x))
def add(x,y):return ("add",x,y)
def mul(x,y):return ("mul",x,y)
def sub(x,y):return ("sub",x,y)
def div(x,y):return ("div",x,y)
def poly_ast(coeffs):
    t=("var","t");s=c(0);prod=c(1)
    for k,coef in enumerate(coeffs):
        if k:prod=mul(prod,sub(t,c(k-1)))
        s=add(s,mul(c(coef),div(prod,c(math.factorial(k)))))
    return s
def power_coeffs(coeffs):
    """Expand Newton falling products using independent polynomial convolution."""
    p=[Q(1)];tot=[Q(0)]*len(coeffs)
    for k,coef in enumerate(coeffs):
        if k:
            nxt=[Q(0)]*(len(p)+1)
            for i,a in enumerate(p):nxt[i]-=(k-1)*a;nxt[i+1]+=a
            p=nxt
        for i,a in enumerate(p):tot[i]+=a*Q(coef,math.factorial(k))
    return tot
def horner(coeffs):
    s=c(0)
    for v in reversed(coeffs):s=add(mul(s,("var","t")),div(c(v.numerator),c(v.denominator)))
    return s

def poly_observation(coeff,n):return sum(a*math.comb(n,k) for k,a in enumerate(coeff))
def geodesign(row):
    x,y=row;return (1,x,y,x*x,x*y,y*y)

def rec_rows(vals,order,n):
    return [tuple(vals[i-j] for j in range(order+1)) for i in range(order,n)]
def seq(kind,coef,initial,n=12):
    a=list(initial)
    while len(a)<n:
        v=sum(q*a[-j-1] for j,q in enumerate(coef))
        require(v.denominator==1,"noninteger recurrence")
        a.append(int(v))
    require(max(map(abs,a))<=1_000_000,"range");return a

def points(index,kind,rng):
    # Determinant-one affine charts preserve primitive line/conic class.
    b=index%5-2; d=(index*3)%7-3
    a=b*d+1; cx=3*index-19;cy=17-2*index
    ticks=list(range(-12,12));rng.shuffle(ticks)
    pts=[]
    for t in ticks:
        u=(index%4+1)*t+index-5 if kind=="line" else t*t+(index%3-1)*t+index-5
        pts.append([a*t+b*u+cx,d*t+u+cy])
    require(len({tuple(z) for z in pts})==24,"duplicate")
    return [pts[:12],pts[12:16],pts[16:20],pts[20:]]
def terms_vector(terms):
    pos={(0,0):0,(1,0):1,(0,1):2,(2,0):3,(1,1):4,(0,2):5}
    v=[0]*6
    for exp,coef in terms:v[pos[tuple(exp)]]=int(coef)
    return primitive(v)
def expect_refusal(fn,why):
    try:fn()
    except (ValueError,TypeError,ArithmeticError,OSError) as exc:return type(exc).__name__+": "+str(exc)[:150]
    raise AssertionError("not refused: "+why)
def native_call(native,k,train,vals,expected):
    out=(ctypes.c_int64*12)(*([-123456]*12));a=(ctypes.c_int64*len(vals))(*vals)
    ret=native(k,train,a,len(vals),out)
    require(ret==0,"native valid input refused")
    actual=list(out)
    require(actual==expected,(k,train,actual,expected))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in PINS:p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--native",type=Path)
    for k, head in COMMITS.items():p.add_argument("--"+k+"-commit",default=head,help="explicit current exact Git HEAD; all pinned source bytes must still agree")
    opt=p.parse_args();roots={k:getattr(opt,k).resolve() for k in PINS}
    out=opt.out.resolve()
    require(not any(out.is_relative_to(r) for r in roots.values()),"output overlaps source")
    require(not out.exists(),"fresh output required")
    out.mkdir(parents=True)
    sys.dont_write_bytecode=True
    commits={k:getattr(opt,k+"_commit") for k in COMMITS}
    require(all(re.fullmatch(r"[0-9a-f]{40}",v) is not None for v in commits.values()),"exact Git commits required")
    provenance=verify_sources(roots,commits)
    sys.path[:0]=[str(roots["loop"]),str(roots["scientia"]/"src"),str(roots["gtc"]/"src")]
    import numpy as np
    poly=module("scientia_x.polynomial_trajectory","scientia",roots)
    bm=module("scientia_x.linear_discovery","scientia",roots)
    ig=module("scientia_x.implicit_geometry","scientia",roots)
    iv=module("scientia_x.implicit_geometry_verify","scientia",roots)
    verify=module("scientia_x.verification","scientia",roots)
    geo=module("axiom_loop.geometry.invariants","loop",roots)
    gtc=module("axiom_gtc.rank2_skeleton","gtc",roots)
    dispatch=module("axiom_loop.nexusq.scientific_dispatch","loop",roots)
    portfolio=module("axiom_loop.nexusq.scientific_portfolio","loop",roots)
    native=None
    if opt.native:
        lib=ctypes.CDLL(str(opt.native.resolve()));native=lib.nx_math_discover
        native.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.POINTER(ctypes.c_int64),ctypes.c_uint32,ctypes.POINTER(ctypes.c_int64)];native.restype=ctypes.c_int32
    rng=random.Random(141370121); rows=[]; controls=[]; tests={"gtc_reconstruction_entries":0,"gtc_executor_entries":0,"scientia_signed_heldout":0,"geo_exact_vanishing":0,"native_cases":0};cases=[]
    def gtc_check(m,want):
        a=tuple(tuple(r) for r in m)
        cert=gtc.discover_rank2_skeleton(a)
        ok=gtc.verify_rank2_skeleton(a,cert);require(ok==want,"GTC rank mismatch")
        if ok:
            tests["gtc_reconstruction_entries"]+=len(a)*len(a[0])
            require(not gtc.verify_rank2_skeleton(a,gtc.Rank2SkeletonCertificate((len(a),), (0,))),"bad skeleton")
            tests["gtc_invalid_cert_rejected"]=tests.get("gtc_invalid_cert_rejected",0)+1
            r=np.array([[rng.randrange(-5,6) for _ in range(3)] for _ in range(len(a[0]))],dtype=np.int64)
            ex=gtc.prepare_rank2_skeleton(a,cert)
            expected=[[sum(a[i][k]*int(r[k,j]) for k in range(len(a[0]))) for j in range(3)] for i in range(len(a))]
            require(ex(r).tolist()==expected,"GTC executor mismatch")
            tests["gtc_executor_entries"]+=len(a)*3
            return len(cert.rows)
        tests["gtc_rank_exceed_refused"]=tests.get("gtc_rank_exceed_refused",0)+1
        return None
    def addnative(k,train,vals,coef,den,status=1):
        output=[k,status,len(coef) if status==1 else 0,train,len(vals)//(2 if k==3 else 1)-train,den if status==1 else 0]+(coef+[0]*(6-len(coef)) if status==1 else [0]*6)
        cases.append({"kind":k,"train":train,"values":vals,"expected_accepted":status==1,"coefficients":coef,"denominator":den,"expected_receipt":output})
        if native is not None:
            native_call(native,k,train,vals,output);tests["native_cases"]+=1
    # Polynomial trajectories: actual SCIENTIA candidate, independent exact normal form,
    # withheld observations, then negative candidate and withheld perturbation.
    for degree in range(6):
        for j in range(5):
            coeff=[rng.randrange(-7,8) for _ in range(degree)]+[rng.choice([k for k in range(-7,8) if k])]
            vals=[poly_observation(coeff,n) for n in range(12)]
            model=poly.infer([[v] for v in vals[:9]],max_degree=5)[0]
            require(model==coeff,"SCIENTIA polynomial mismatch")
            held=[poly.state_at([model],n)[0] for n in range(9,12)]
            require(held==vals[9:],"withheld prediction mismatch")
            tests["scientia_signed_heldout"]+=len(held)
            ordinary=power_coeffs(coeff)
            ident=verify.verify_polynomial_equivalence(poly_ast(model),horner(ordinary),variables=["t"])
            require(ident.status=="VERIFIED_EQUIVALENT","symbolic equality")
            bad=list(model);bad[0]+=1
            require(verify.verify_polynomial_equivalence(poly_ast(bad),horner(ordinary),variables=["t"]).status=="NOT_EQUIVALENT","symbolic negative")
            altered=vals[:];altered[-1]+=1;require(held!=altered[9:],"bad holdout")
            addnative(1,9,vals,model,1);addnative(1,9,altered,[],0,2)
            tests["polynomial_mutations_rejected"]=tests.get("polynomial_mutations_rejected",0)+1
            if degree<=1:
                require(gtc_check([(1,n,vals[n]) for n in range(12)],True) in (1,2),"line rank")
            rows.append({"kind":"polynomial","degree":degree,"train":vals[:9],"heldout":vals[9:],"newton":model,"symbolic_certificate_sha256":ident.certificate_digest})
    # Homogeneous rational recurrence: GEO rational nullspace and actual SCIENTIA
    # finite-field Berlekamp-Massey cross-check, not rational BM identification alone.
    specs=[]
    for i in range(8):
        q=Q([-2,-1,1,2][i%4]);specs.append(([q],[i+1]))
    for i in range(10):
        q=[Q(i%3-1),Q([-1,1][i%2])]
        candidates=[[k,k+3] for k in range(1,15)]
        for initial in candidates:
            vals=seq("rec",q,initial)
            if geo.rank(rec_rows(vals,2,8))==2:
                specs.append((q,initial));break
        else: raise AssertionError("underdetermined fixture")
    # Two distinct order-two rational recurrences, integer trajectories.
    specs += [([Q(1,2),Q(1,2)],[1+2**11,1-2**10]),
              ([Q(-1,2),Q(1,2)],[1+2**11,-1+2**10])]
    for co,initial in specs:
        vals=seq("rec",co,initial);order=len(co);m=rec_rows(vals,order,8)
        ns=geo.nullspace(m,order+1)
        require(len(ns)==1,"GEO recurrence rank")
        prim=primitive(ns[0]);den=prim[0];require(den>0,"invalid relation")
        rec=[-x for x in prim[1:]]
        require([Q(x,den) for x in rec]==co,"GEO rational result")
        finite=bm.discover([x%bm.MODULUS for x in vals[:8]])
        require(finite["lag"]==[(-Q(x,den).numerator*pow(Q(x,den).denominator,-1,bm.MODULUS))%bm.MODULUS for x in rec],"finite-field cross-check")
        require(all(eval_vec(prim,r)==0 for r in rec_rows(vals,order,12)),"held-out recurrence")
        tests["geo_exact_vanishing"]+=12-order
        tests["scientia_signed_heldout"]+=4
        require(gtc_check(rec_rows(vals,order,12),True)==order,"GTC recurrence")
        altered=vals[:];altered[-1]+=1
        require(eval_vec(prim,rec_rows(altered,order,12)[-1])!=0,"false recurrence")
        addnative(2,8,vals,rec,den);addnative(2,8,altered,[],0,2)
        tests["recurrence_mutations_rejected"]=tests.get("recurrence_mutations_rejected",0)+1
        rows.append({"kind":"recurrence","order":order,"values":vals,"denominator":den,"coefficients":rec,"scientia_modulus":bm.MODULUS,"scientia_lag":finite["lag"]})
    # Geometry: exact SCIENTIA certificate + independent source verifier, GEO
    # nullspace on same training set, GTC rank-2 conic refusal (scope boundary).
    ops=[]
    for typ in ("line","conic"):
        for i in range(12):
            b=points(i,typ,rng)
            cert=ig.discover(b[0],degree=2,max_scope=2)
            verified=iv.verify(cert,b[0],adjudication=b[1],forward=b[2],replication=b[3])
            require(verified["admitted"]==1,"expected one admitted geometric generator")
            kc=3 if typ=="line" else 6
            m=[geodesign(z)[:kc] for z in b[0]]
            ns=geo.nullspace(m,kc)
            require(len(ns)==1,"GEO nonunique geometry")
            v=primitive(ns[0])+[0]*(6-kc)
            candidate=terms_vector(cert["generators"][0])
            require(v==candidate,"GEO versus SCIENTIA relationship disagreement")
            require(all(eval_vec(v,geodesign(z))==0 for block in b for z in block),"geometry heldout")
            tests["geo_exact_vanishing"]+=24;tests["scientia_signed_heldout"]+=12
            gtc_check(m,typ=="line")
            # Deliberately break a held-out point; candidate is never refit.
            bad=copy.deepcopy(b)
            x,y=bad[2][0]
            bad[2][0]=[x,y+1]
            while eval_vec(v,geodesign(bad[2][0]))==0 or tuple(bad[2][0]) in {tuple(r) for block in b for r in block}:
                bad[2][0][0]+=1;bad[2][0][1]+=2
            rejected=iv.verify(cert,bad[0],adjudication=bad[1],forward=bad[2],replication=bad[3])
            require(rejected["admitted"]==0,"bad geometry admitted")
            forged=copy.deepcopy(cert);forged["generators"][0][0][1]=str(int(forged["generators"][0][0][1])+1)
            controls.append(expect_refusal(lambda:iv.verify(forged,b[0],adjudication=b[1],forward=b[2],replication=b[3]),"mutant certificate"))
            raw=[z for block in b for pt in block for z in pt]
            badraw=[z for block in bad for pt in block for z in pt]
            addnative(3,12,raw,v[:kc],1);addnative(3,12,badraw,[],0,2)
            rows.append({"kind":typ,"observations":b,"primitive":v,"direct_verified":verified["admitted"],"intervention_admitted":rejected["admitted"],"certificate_sha256":dispatch.digest(cert)})
            tests["geometric_mutations_rejected"]=tests.get("geometric_mutations_rejected",0)+1
            if i<2:
                for mode,blocks in (("good",b),("intervention",bad)):
                    ops.append({"id":typ+str(i)+"-"+mode,"request":dispatch.descriptor("discovery.implicit_polynomial",{"degree":2,"max_scope":2,**dict(zip(("observations","adjudication","forward","replication"),blocks))})})
    # Actual AXIOM-LOOP fixed scientific portfolio, round 1 then restart and
    # verify cached certificates, then no-op. No runtime cost claim.
    request={"schema":portfolio.REQUEST,"operations":ops}
    ck=out/"portfolio";r1=portfolio.run(request,ck,max_jobs=len(ops),rounds=2)
    require(r1["metrics"]["fresh_router_calls"]==len(ops) and r1["metrics"]["refused"]==0,"portfolio round 1")
    r2=portfolio.run(request,ck,max_jobs=len(ops),rounds=2)
    require(r2["metrics"]["replay_router_calls"]==len(ops) and r2["metrics"]["promoted_reuse"]==len(ops),"portfolio round 2")
    oldbytes=(ck/"portfolio.json").read_bytes()
    r3=portfolio.run(request,ck,max_jobs=len(ops),rounds=2)
    require(r3["status"]=="no_new_work" and (ck/"portfolio.json").read_bytes()==oldbytes,"portfolio no-op")
    old=portfolio.read_state(ck/"portfolio.json")
    for item in ops:
        k=item["id"];inc=old["entries"][k]["incumbent"]
        require(inc["metrics"]["admitted"]==int(k.endswith("-good")),"portfolio mismatched heldout decision")
    # Tampered checkpoint detection, distinct copied scratch (not retained incumbent).
    hostile=out/"hostile";shutil.copytree(ck,hostile)
    f=hostile/"portfolio.json"
    d=json.loads(f.read_text());d["binding"]="0"*64;dispatch.atomic_json(f,d)
    controls.append(expect_refusal(lambda:portfolio.run(request,hostile,max_jobs=1,rounds=3),"tampered seal"))
    d["seal"]=dispatch.digest({k:v for k,v in d.items() if k!="seal"});dispatch.atomic_json(f,d)
    controls.append(expect_refusal(lambda:portfolio.run(request,hostile,max_jobs=1,rounds=3),"resealed stale binding"))
    shutil.rmtree(hostile)
    hostile=out/"hostile-child";shutil.copytree(ck,hostile);k=ops[0]["id"]
    f=hostile/(k+".child.json");d=json.loads(f.read_text());d["certificate"]["degree"]=3;dispatch.atomic_json(f,d)
    before=f.read_bytes();r4=portfolio.run(request,hostile,max_jobs=1,rounds=3)
    require(r4["metrics"]["refused"]==1 and f.read_bytes()==before,"tampered child accepted or changed")
    tests["hostile_child_refused"]=1
    # A second replay of all outputs on the unchanged exact input can be run
    # from the saved plan; no claim finite samples prove nature's laws.
    report={"schema":"nexus.native-math.crossrepo.v1","seed":141370121,"scope":"host actual pinned companion calls; native Rust separate bounded implementation; no universal equation or physical claim",
        "source_pins":provenance,"script_sha256":file_sha(Path(__file__)),"native_binary_sha256":file_sha(opt.native) if opt.native else None,"positive_cases":len(rows),"negative_holdout_cases":len(rows),"checks":tests,"certificate_controls":controls,"portfolio":{"initial":r1,"resume":r2,"no_work":r3,"mutant_child":r4,"checkpoint_sha256":file_sha(ck/"portfolio.json")},"cases":rows}
    dispatch.atomic_json(out/"receipt.json",report)
    dispatch.atomic_json(out/"native-panel.json",{"cases":cases})
    dispatch.atomic_json(out/"portfolio-request.json",request)
    print(json.dumps({k:v for k,v in report.items() if k not in ("cases","source_pins","certificate_controls","portfolio")},indent=2))
if __name__=="__main__":main()

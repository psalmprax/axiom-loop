"""R5: proof-producing guarded rational equivalence and exact off-grid witnesses.

Extends R4 without weakening its certificate. New nonzero guards may be removed
only in rational domain using verified Sturm, modular root obstruction, or
diagonally-dominant monomial-square certificates. Counterexamples use exact
source AST evaluation after constructive polynomial or affine-fiber search.
"""
from __future__ import annotations
import copy
import hashlib
import itertools
import math
from fractions import Fraction
from pathlib import Path
import sympy as sp
from . import semantic as sx, semantic_r3 as r3, semantic_r4 as r4
from .contract import ContractError,canonical_bytes,content_id,rational,validate_problem

SCHEMA="axiom-nexus/partial-rational-5"
MAX_WITNESS_TERMS=4096
MAX_WITNESS_DEGREE=96
MAX_FIBERS=256
MAX_PROOF_BITS=8192
PRIMES=(2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97)

def _used(f):
    return [i for i,x in enumerate(f.gens)if f.degree(x)>0]

def _trim(p):
    p=list(p)
    while p and not p[0]:p.pop(0)
    return p

def _rem(a,b):
    a=_trim(a);b=_trim(b)
    if not b:raise ArithmeticError("zero polynomial remainder divisor")
    while len(a)>=len(b):
        q=a[0]/b[0]
        for j,t in enumerate(b):a[j]-=q*t
        a=_trim(a)
        if any(max(x.numerator.bit_length(),x.denominator.bit_length())>MAX_PROOF_BITS for x in a):
            raise sx.SemanticError("Sturm coefficient bound")
    return a

def _sign(x):
    return 1 if x>0 else -1 if x<0 else 0

def _variation(signs):
    v=[s for s in signs if s]
    return sum(a!=b for a,b in zip(v,v[1:]))

def _endpoint_variations(seq):
    return [_variation([_sign(p[0])*(-1 if side<0 and (len(p)-1)%2 else 1)for p in seq])for side in (-1,1)]

def _sturm(f):
    used=_used(f)
    if len(used)!=1:return None
    j=used[0];u=sp.Poly(f.as_expr(),f.gens[j],domain=sp.QQ)
    a=[r4._q(q)for q in u.all_coeffs()]
    b=[v*(len(a)-1-i)for i,v in enumerate(a[:-1])]
    seq=[a,b]
    try:
        while len(seq[-1])>1:
            rem=_rem(seq[-2],seq[-1])
            if not rem:return None # not squarefree
            seq.append([-x for x in rem])
            if len(seq)>sx.MAX_DEGREE+1:return None
    except sx.SemanticError:return None
    variations=_endpoint_variations(seq)
    if variations[0]!=variations[1]:return None
    return {"kind":"sturm_no_real_roots","variable":j,"sequence":[[r4._tag(q)for q in p]for p in seq],"variations":variations}

def _modular(f):
    used=_used(f)
    if len(used)!=1:return None
    j=used[0];u=sp.Poly(f.as_expr(),f.gens[j],domain=sp.QQ)
    ints=r4._primitive(u)
    for p in PRIMES:
        if ints[0]%p==0:continue
        vals=[]
        for x in range(p):
            y=0
            for c in ints:y=(y*x+c)%p
            vals.append(y)
        if all(vals):
            return {"kind":"modular_rational_root_obstruction","variable":j,"prime":p,"primitive_coefficients":ints,"residues":vals}
    return None

def _sos(f):
    # Sufficient exact condition: allocate cross monomials to pairs of
    # already-present square monomials, paying equal diagonal cost.
    ts={m:r4._q(q)for m,q in f.terms()if q};zero=(0,)*len(f.gens)
    if ts.get(zero,Fraction(0))<=0:return None
    diag={tuple(k//2 for k in m):q for m,q in ts.items()if not any(k%2 for k in m)}
    if any(v<0 for v in diag.values()):return None
    crosses=[(m,q)for m,q in ts.items()if any(k%2 for k in m)]
    squares=[]
    for ex,coef in sorted(crosses):
        w=abs(coef)/2
        pairs=[(a,b)for a in diag for b in diag if a<b and tuple(x+y for x,y in zip(a,b,strict=True))==ex
               and diag[a]>=w and diag[b]>=w and (a!=zero or diag[a]>w)and(b!=zero or diag[b]>w)]
        if not pairs:return None
        a,b=max(pairs,key=lambda ab:(min(diag[ab[0]],diag[ab[1]]),ab))
        diag[a]-=w;diag[b]-=w
        squares.append({"a":list(a),"b":list(b),"sign":_sign(coef),"weight":r4._tag(w)})
    if not squares or diag.get(zero,Fraction(0))<=0:return None
    remainder={tuple(2*k for k in ex):v for ex,v in diag.items()if v}
    return {"kind":"positive_monomial_squares","squares":squares,"remainder":r3._terms(remainder)}

def _prove(f):
    return _sturm(f) or _modular(f) or _sos(f)

def _verify(f,proof):
    """Independent exact certificate verifier (not the proof generator)."""
    if type(proof)is not dict:return False
    kind=proof.get("kind")
    if kind in {"sturm_no_real_roots","modular_rational_root_obstruction"}:
        j=proof.get("variable")
        if type(j)is not int or _used(f)!=[j]:return False
        x=f.gens[j];u=sp.Poly(f.as_expr(),x,domain=sp.QQ)
        if kind=="sturm_no_real_roots":
            if set(proof)!={"kind","variable","sequence","variations"}:return False
            seq=proof["sequence"]
            if type(seq)is not list or not 2<=len(seq)<=sx.MAX_DEGREE+1:return False
            ps=[];coeffs=[]
            for row in seq:
                if type(row)is not list or not 1<=len(row)<=sx.MAX_DEGREE+1:return False
                qs=[sx._fraction(q)for q in row]
                if not qs[0]or any(max(q.numerator.bit_length(),q.denominator.bit_length())>MAX_PROOF_BITS for q in qs):return False
                ps.append(sp.Poly.from_list([sp.Rational(q.numerator,q.denominator)for q in qs],x,domain=sp.QQ));coeffs.append(qs)
            # Verify the exact Euclidean recurrence with separate SymPy engine.
            if ps[0]!=u or ps[1]!=u.diff() or ps[-1].degree()!=0:return False
            if any(ps[i]!=-ps[i-2].rem(ps[i-1])or ps[i].degree()>=ps[i-1].degree()for i in range(2,len(ps))):return False
            signs=[]
            for side in (-1,1):
                ss=[_sign(p.LC())*(-1 if side==-1 and p.degree()%2 else 1)for p in ps]
                signs.append(sum(a!=b for a,b in zip(ss,ss[1:])))
            return proof["variations"]==signs and signs[0]==signs[1]
        if set(proof)!={"kind","variable","prime","primitive_coefficients","residues"}:return False
        prime=proof["prime"]
        if type(prime)is not int or prime<2 or prime>97 or any(prime%d==0 for d in range(2,math.isqrt(prime)+1)):return False
        # Independently reconstruct primitive integral polynomial by denominator LCM.
        cs=[r4._q(q)for q in u.all_coeffs()];scale=math.lcm(*(q.denominator for q in cs))
        ints=[int(q*scale)for q in cs];g=math.gcd(*(abs(q)for q in ints));ints=[z//g for z in ints]
        if ints!=proof["primitive_coefficients"]or not ints[0]%prime:return False
        n=len(ints)-1
        residues=[sum((c%prime)*pow(a,n-i,prime)for i,c in enumerate(ints))%prime for a in range(prime)]
        return residues==proof["residues"]and all(residues)
    if kind=="positive_monomial_squares":
        if set(proof)!={"kind","squares","remainder"}or type(proof["squares"])is not list or not 1<=len(proof["squares"])<=sx.MAX_TERMS:return False
        rem=r4._poly(proof["remainder"],f.gens)
        if rem.coeff_monomial((0,)*len(f.gens))<=0 or any(q<=0 or any(k%2 for k in m)for m,q in rem.terms()):return False
        total=rem
        for row in proof["squares"]:
            if type(row)is not dict or set(row)!={"a","b","sign","weight"}or type(row["sign"])is not int or row["sign"]not in (-1,1):return False
            aa,bb=row["a"],row["b"];w=sx._fraction(row["weight"])
            if w<=0:return False
            if any(type(m)is not list or len(m)!=len(f.gens)or any(type(k)is not int or k<0 for k in m)or sum(m)>sx.MAX_DEGREE//2 for m in (aa,bb)):return False
            a=sp.prod(x**k for x,k in zip(f.gens,aa,strict=True))
            b=sp.prod(x**k for x,k in zip(f.gens,bb,strict=True))
            total+=sp.Poly(sp.Rational(w.numerator,w.denominator)*(a+row["sign"]*b)**2,*f.gens,domain=sp.QQ)
        return total==f
    return False

def certify(problem):
    parent=r4.certify(problem)
    old=parent["form"]
    if old["schema"]!=r4.SCHEMA or validate_problem(problem)["domain"]!="rational":
        return {"form":old,"r4_parent":parent,"retained":parent["kept"],"removed":[]}
    syms=sp.symbols(f"q0:{len(old['roles'])}")
    kept=[];removed=[];g=sp.Poly(1,*syms,domain=sp.QQ)
    for terms in parent["kept"]:
        f=r4._poly(terms,syms);proof=_prove(f)
        if proof is not None:
            if not _verify(f,proof):raise sx.SemanticError("new nonvanishing proof failed independent replay")
            removed.append({"factor":terms,"proof":proof})
        else:kept.append(terms);g=r4._check(g*f)
    return {"form":{**old,"schema":SCHEMA,"nonzero_guard":r4._terms(g.monic())},"r4_parent":parent,
            "retained":kept,"removed":removed}

def semantic_form(obj):return certify(obj)["form"]
def semantic_id(obj):return content_id(semantic_form(obj))

def verify_certificate(problem,cert,*,scientia_checker=None):
    if type(cert)is not dict or set(cert)!={"form","r4_parent","retained","removed"}:return False
    parent=cert["r4_parent"]
    if not r4.verify_certificate(problem,parent,scientia_checker=scientia_checker):return False
    old=parent["form"]
    if old["schema"]!=r4.SCHEMA or validate_problem(problem)["domain"]!="rational":
        return cert=={"form":old,"r4_parent":parent,"retained":parent["kept"],"removed":[]}
    if type(cert["retained"])is not list or type(cert["removed"])is not list:return False
    kept=cert["retained"];drops=cert["removed"]
    all_terms=kept+[row["factor"]for row in drops]
    if sorted(map(canonical_bytes,all_terms))!=sorted(map(canonical_bytes,parent["kept"])):return False
    syms=sp.symbols(f"q0:{len(old['roles'])}");g=sp.Poly(1,*syms,domain=sp.QQ)
    for terms in kept:g=r4._check(g*r4._poly(terms,syms))
    for row in drops:
        if set(row)!={"factor","proof"}or not _verify(r4._poly(row["factor"],syms),row["proof"]):return False
    return cert["form"]=={**old,"schema":SCHEMA,"nonzero_guard":r4._terms(g.monic())}

def _literal_witness(a,b,roles,coords):
    coords=dict(zip(roles,map(Fraction,coords),strict=True))
    x,y=r4._literal(a,coords),r4._literal(b,coords)
    if x==y:return None
    return {"coordinates":{k:r4._tag(v)for k,v in coords.items()},"left":r3._tag(x),"right":r3._tag(y)}

def _bounded(p):
    if p.total_degree()>MAX_WITNESS_DEGREE or len(p.terms())>MAX_WITNESS_TERMS or any(max(int(q.p).bit_length(),int(q.q).bit_length())>MAX_PROOF_BITS for _,q in p.terms()):
        raise sx.SemanticError("off-grid witness resource bound")
    return p

def _nonzero_point(p):
    # Constructive Schwartz-Zippel witness: choose one coordinate at a time
    # so the remaining specialization is not the zero polynomial.
    if p.is_zero:return None
    expr=p.as_expr();coords=[]
    for i,x in enumerate(p.gens):
        remaining=p.gens[i+1:];degree=int(sp.Poly(expr,x).degree())
        for k in range(degree+1):
            v=expr.subs(x,k)
            nonzero=not sp.Poly(v,*remaining,domain=sp.QQ).is_zero if remaining else v!=0
            if nonzero:
                coords.append(Fraction(k));expr=v;break
        else:raise ArithmeticError("nonzero polynomial specialization contradiction")
    return coords

def _find_witness(a,b,ac,bc):
    af,bf=ac["form"],bc["form"];syms=sp.symbols(f"q0:{len(af['roles'])}")
    n,d,g=[r4._poly(af[k],syms)for k in ("numerator","denominator","nonzero_guard")]
    m,e,h=[r4._poly(bf[k],syms)for k in ("numerator","denominator","nonzero_guard")]
    try:
        diff=_bounded(n*e-m*d)
        if not diff.is_zero:
            coords=_nonzero_point(_bounded(_bounded(diff*g)*h))
            if coords is not None:
                witness=_literal_witness(a,b,af["roles"],coords)
                if witness:return witness,"constructive_polynomial_specialization"
    except sx.SemanticError:pass
    # For distinct domain guards, find exact rational zeros of unmatched
    # factors via affine fibers or univariate ground roots. No root search
    # result is accepted without literal definedness/value verification.
    ga={content_id(t):t for t in ac["retained"]};gb={content_id(t):t for t in bc["retained"]}
    factors=[ga[k]if k in ga else gb[k]for k in sorted(set(ga)^set(gb))]
    vals=(0,1,-1,2,-2,Fraction(1,2),Fraction(-1,2))
    tries=0
    for terms in factors:
        f=r4._poly(terms,syms)
        for j in _used(f):
            rest=[i for i in range(len(syms))if i!=j]
            for tup in itertools.product(vals,repeat=len(rest)):
                tries+=1
                if tries>MAX_FIBERS:return None,None
                u=sp.Poly(f.as_expr().subs({syms[i]:sp.Rational(v)for i,v in zip(rest,tup,strict=True)}),syms[j],domain=sp.QQ)
                roots=[]
                if u.is_zero:roots=[sp.Rational(0),sp.Rational(1),sp.Rational(-1)]
                elif u.degree()==1:roots=[-u.nth(0)/u.nth(1)]
                elif u.degree()>1:roots=list(u.ground_roots())
                for root in roots:
                    if root.is_Rational is not True:continue
                    coords=[Fraction(0)]*len(syms);coords[j]=r4._q(root)
                    for i,v in zip(rest,tup,strict=True):coords[i]=Fraction(v)
                    w=_literal_witness(a,b,af["roles"],coords)
                    if w:return w,"exact_rational_fiber_root"
    return None,None

def compare(left,right):
    prior=r4.compare(left,right)
    try:
        a,b=validate_problem(left),validate_problem(right)
        ac,bc=certify(a),certify(b);af,bf=ac["form"],bc["form"]
    except (ContractError,sx.SemanticError,sp.PolynomialError,KeyError,TypeError,ZeroDivisionError) as exc:
        # Retain previously established exact contract judgments; new failure
        # never turns an unresolved result into a positive/negative claim.
        return prior
    if af.get("schema")!=SCHEMA or bf.get("schema")!=SCHEMA:return prior
    result={"syntactic_ids":[content_id(a),content_id(b)],"semantic_ids":[content_id(af),content_id(bf)],"same_syntax":content_id(a)==content_id(b)}
    if af==bf:
        try:
            if verify_certificate(a,ac)and verify_certificate(b,bc):
                return {**result,"status":"EXACT_EQUIVALENT","reason":"independently verified R5 rational-domain certificates"}
        except (ContractError,sx.SemanticError,sp.PolynomialError):pass
        return prior
    if prior["status"]!="UNRESOLVED":return {**prior,"semantic_ids":result["semantic_ids"]}
    if a["assumptions"]or a["constraints"]or af["context"]!=bf["context"]or af["roles"]!=bf["roles"]or af["output_unit"]!=bf["output_unit"]:return prior
    try:
        w,method=_find_witness(a,b,ac,bc)
    except (sx.SemanticError,sp.PolynomialError,ArithmeticError,ValueError):return prior
    if w:return {**result,"status":"NOT_EQUIVALENT_IN_CONTRACT","reason":"exact off-grid literal witness","witness":w,"witness_method":method}
    return {**prior,"semantic_ids":result["semantic_ids"]}

HOLDOUT_SHA="fa019e282c2ded70af2959aa2a040d8bf0dd5eb92c60e15e1f5de10e6b12bff6"
def run_study(repos):
    import gzip,json
    from . import semantic_r5_fixtures
    root=Path(__file__).parent
    fixture=root/"semantic_r5_holdout.json.gz"
    raw=gzip.decompress(fixture.read_bytes())
    if hashlib.sha256(raw).hexdigest()!=HOLDOUT_SHA or raw!=canonical_bytes(semantic_r5_fixtures.generate()):
        raise sx.SemanticError("R5 locked fixture commitment mismatch")
    rows=json.loads(raw)["cases"]
    sc=sx._repo(repos,"non-neural-program-search")
    src=sx._source(sc,"non-neural-program-search","src/scientia_x/verification.py")
    checker=sx._scientia(sc)
    ap=sx._repo(repos,"science");src2=sx._source(ap,"science","apedp_dyn/omega_field_isotopy_certificate.py")
    output=Path(repos["study_output"])if repos.get("study_output")else None
    if output:output.mkdir(parents=True,exist_ok=True)
    stats={"cases":len(rows),"passed":0,"r4_exact":0,"r4_different":0,"r4_unresolved":0,"r5_exact":0,"r5_different":0,"r5_unresolved":0,
           "r4_refused_resolved":0,"independent_exact_certificate_replays":0,"literal_checks":0,"tamper_rejected":0,
           "new_nonvanishing_proofs":{},"new_witness_methods":{}}
    def problem(row,key,source):
        p=sx._poly_problem([tuple(b)for b in row["bindings"]],row[key],source,constraints=row.get("constraints",[]))
        p["domain"]=row["domain"]
        if row.get(key+"_domain")is not None:p["inputs"]["nonzero_domain"]=row[key+"_domain"]
        return p
    def eval_form(f,coords):
        def terms(ts):
            return sum((sx._fraction(t["coefficient"])*math.prod(coords[k]**n for k,n in zip(f["roles"],t["powers"],strict=True))for t in ts),Fraction(0))
        return None if not terms(f["nonzero_guard"])else terms(f["numerator"])/terms(f["denominator"])
    label={"EXACT_EQUIVALENT":"exact","NOT_EQUIVALENT_IN_CONTRACT":"different","UNRESOLVED":"unresolved"}
    records=[]
    for i,row in enumerate(rows):
        a,b=problem(row,"left",src),problem(row,"right",src2)
        old,new=r4.compare(a,b),compare(a,b)
        assert new["status"]==row["expected"],(row["case"],new)
        stats["passed"]+=1;stats["r4_"+label[old["status"]]]+=1;stats["r5_"+label[new["status"]]]+=1
        stats["r4_refused_resolved"]+=old["status"]=="UNRESOLVED"and new["status"]!="UNRESOLVED"
        rec={"case":row["case"],"r4":old,"r5":new,"expected":row["expected"],"certificates":[]}
        if new.get("witness_method"):
            key=new["witness_method"];stats["new_witness_methods"][key]=stats["new_witness_methods"].get(key,0)+1
            coords={k:sx._fraction(v)for k,v in new["witness"]["coordinates"].items()}
            x,y=r4._literal(a,coords),r4._literal(b,coords)
            assert x!=y and r3._tag(x)==new["witness"]["left"]and r3._tag(y)==new["witness"]["right"]
        if row["case"]!="zero-denominator":
            for p in (a,b):
                c=certify(p);assert verify_certificate(p,c,scientia_checker=checker),row["case"]
                stats["independent_exact_certificate_replays"]+=1
                f=c["form"]
                for tup in itertools.product([Fraction(-2),Fraction(-1),Fraction(0),Fraction(1,2),Fraction(1),Fraction(2)],repeat=len(f["roles"])):
                    coords=dict(zip(f["roles"],tup,strict=True))
                    assert eval_form(f,coords)==r4._literal(p,coords),row["case"]
                    stats["literal_checks"]+=1
                for item in c["removed"]:
                    key=item["proof"]["kind"];stats["new_nonvanishing_proofs"][key]=stats["new_nonvanishing_proofs"].get(key,0)+1
                if c["removed"]:
                    bad=copy.deepcopy(c);proof=bad["removed"][0]["proof"];kind=proof["kind"]
                    if kind=="sturm_no_real_roots":proof["variations"][0]+=1
                    elif kind=="modular_rational_root_obstruction":proof["residues"][0]=0
                    else:proof["squares"][0]["weight"]=rational(-1)
                    assert not verify_certificate(p,bad);stats["tamper_rejected"]+=1
                    bad=copy.deepcopy(c);bad["removed"].pop()
                    assert not verify_certificate(p,bad);stats["tamper_rejected"]+=1
                if c["retained"]:
                    bad=copy.deepcopy(c);bad["retained"].pop()
                    assert not verify_certificate(p,bad);stats["tamper_rejected"]+=1
                rec["certificates"].append(c)
        # Store individually canonicalized records to avoid coordinator JSON
        # node cap on full nested certificate archive.
        data=canonical_bytes(rec)
        ident=hashlib.sha256(data).hexdigest()
        records.append({"case":row["case"],"sha256":ident,"r4":old["status"],"r5":new["status"]})
        if output:(output/f"semantic-r5-case-{i:03d}.json").write_bytes(data)
    # Replay every previously unresolved R4 fixture (40 original rows).
    oldraw=gzip.decompress((root/"semantic_r4_holdout.json.gz").read_bytes())
    if hashlib.sha256(oldraw).hexdigest()!=r4.HOLDOUT_SHA:raise sx.SemanticError("R4 fixture commitment mismatch")
    rr=[]
    for row in json.loads(oldraw)["cases"]:
        if not row["case"].startswith(("off-grid-pole-","symbolic-keep-","opaque-context-","invalid-domain-")):continue
        a,b=problem(row,"left",src),problem(row,"right",src2)
        before,after=r4.compare(a,b),compare(a,b)
        expect="NOT_EQUIVALENT_IN_CONTRACT"if row["case"].startswith("off-grid-pole-")else"UNRESOLVED"
        assert before["status"]=="UNRESOLVED"and after["status"]==expect,(row["case"],after)
        rr.append({"case":row["case"],"r4":before,"r5":after})
    assert len(rr)==40
    stats["original_r4_refusals_replayed"]=len(rr)
    stats["original_r4_refusals_now_resolved"]=sum(r["r5"]["status"]!="UNRESOLVED"for r in rr)
    summary={"schema":"axiom-nexus/r5-semantic-holdout-receipt-1","fixture_sha256":HOLDOUT_SHA,"records":records,"original_r4_refusal_replays":rr,"summary":stats}
    receipt=canonical_bytes(summary)
    if output:(output/"semantic-r5-summary.json").write_bytes(receipt)
    sources=[src,src2]+[{"path":"axiom_loop/nexus/"+name,"sha256":hashlib.sha256((root/name).read_bytes()).hexdigest()}for name in ("semantic_r5.py","semantic_r5_fixtures.py","semantic_r5_holdout.json.gz")]
    result={"schema":"axiom-nexus/r5-semantic-study-1","scope":"bounded Q exact guard pruning by independently verified Sturm/modular/SOS; exact constructive off-grid literal witnesses; no general domain equality claim","passed":True,
            "summary":stats,"fixture_sha256":HOLDOUT_SHA,"receipt_sha256":hashlib.sha256(receipt).hexdigest(),"sources":sources,
            "provenance_note":"Synthetic fixture envelopes with SCIENTIA/APEDP source commitments; actual SCIENTIA cross-products replayed, APEDP not a rational proof oracle."}
    canonical_bytes(result)
    return result

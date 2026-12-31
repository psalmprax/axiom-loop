"""R4 exact rational-point domain entailment, with replayable nonvanishing proofs.

Only domain=rational permits Q-specific guard pruning. Opaque R1 text constraints
are never parsed. Explicit nonzero_domain predicates are typed polynomial ASTs.
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import math
from fractions import Fraction
from pathlib import Path
import sympy as sp

from . import semantic as r2, semantic_r3 as r3
from .contract import ContractError, canonical_bytes, content_id, rational, validate_problem

SCHEMA="axiom-nexus/partial-rational-4"
MAX_ROOT_BOUND=1<<20
MAX_ROOT_CANDIDATES=4096
MAX_DOMAIN_PREDICATES=8

def _q(x):
    return Fraction(int(x.p),int(x.q))

def _tag(x):
    x=Fraction(x)
    return rational(x.numerator,x.denominator)

def _poly(terms,symbols):
    if type(terms)is not list or len(terms)>r2.MAX_TERMS:
        raise r2.SemanticError("polynomial certificate term budget")
    d={}
    for t in terms:
        r2._exact_keys(t,{"powers","coefficient"},"term")
        m=t["powers"]
        if type(m)is not list or len(m)!=len(symbols) or any(type(k)is not int or k<0 for k in m) or sum(m)>r2.MAX_DEGREE:
            raise r2.SemanticError("invalid exponent")
        k=tuple(m);q=r2._fraction(t["coefficient"])
        if not q or k in d or max(q.numerator.bit_length(),q.denominator.bit_length())>r2.MAX_COEFF_BITS:
            raise r2.SemanticError("invalid canonical coefficient")
        d[k]=sp.Rational(q.numerator,q.denominator)
    if list(d)!=sorted(d):raise r2.SemanticError("noncanonical terms")
    return sp.Poly.from_dict(d,symbols,domain=sp.QQ)

def _terms(p):
    return r3._terms({m:_q(q)for m,q in p.terms() if q})

def _check(p):
    if p.total_degree()>r2.MAX_DEGREE or len(p.terms())>r2.MAX_TERMS or any(max(int(q.p).bit_length(),int(q.q).bit_length())>r2.MAX_COEFF_BITS for _,q in p.terms()):
        raise r2.SemanticError("domain polynomial resource bound")
    return p

def _sqfree(p):
    if p.is_zero:raise r2.SemanticError("empty explicit domain")
    return _check(p.sqf_part().monic())

def _strip(problem):
    p=validate_problem(problem)
    if type(p["inputs"])is not dict or p["inputs"].get("representation")not in {"rational_polynomial","rational_function"}:
        return p, []
    raw=p["inputs"].get("nonzero_domain",[])
    if type(raw)is not list or len(raw)>MAX_DOMAIN_PREDICATES:
        raise r2.SemanticError("bounded explicit nonzero_domain AST list required")
    if "nonzero_domain" in p["inputs"] and p["domain"]!="rational":
        raise r2.SemanticError("explicit nonzero domain is scoped to rational coordinates")
    p=copy.deepcopy(p);p["inputs"].pop("nonzero_domain",None)
    return p,raw

def _divisors(n):
    n=abs(n)
    low=[];high=[]
    for d in range(1,math.isqrt(n)+1):
        if n%d==0:
            low.append(d)
            if d*d!=n:high.append(n//d)
    return low+high[::-1]

def _primitive(p):
    # Primitive integer coefficients are a rational-root theorem certificate.
    z=p.clear_denoms(convert=True)[1].primitive()[1]
    return [int(v)for v in z.all_coeffs()]

def _root_proof(f):
    used=[i for i in range(len(f.gens))if f.degree(f.gens[i])>0]
    if len(used)!=1:return None
    j=used[0];un=sp.Poly(f.as_expr(),f.gens[j],domain=sp.QQ)
    cs=_primitive(un)
    if not cs[-1] or max(map(abs,cs))>MAX_ROOT_BOUND:return None
    ps,qs=_divisors(cs[-1]),_divisors(cs[0])
    if len(ps)*len(qs)*2>MAX_ROOT_CANDIDATES:return None
    candidates=sorted({Fraction(sign*p,q)for p in ps for q in qs for sign in (-1,1)})
    for x in candidates:
        v=Fraction(0)
        for c in cs:v=v*x+c
        if not v:return None
    return {"kind":"rational_root_theorem","variable":j,"primitive_coefficients":cs,"checked_roots":len(candidates)}

def _even_proof(f):
    ts=f.terms()
    c=f.coeff_monomial((0,)*len(f.gens))
    if c>0 and all(q>0 and all(k%2==0 for k in m)for m,q in ts):
        return {"kind":"positive_even_monomials"}
    return None

def _quadratic_proof(f):
    if f.total_degree()>2:return None
    n=len(f.gens);zero=(0,)*n
    A=[[Fraction(0)for _ in range(n)]for _ in range(n)]
    b=[Fraction(0)for _ in range(n)]
    c=_q(f.coeff_monomial(zero))
    for powers,q in f.terms():
        coeff=_q(q);degree=sum(powers)
        if degree==1:b[powers.index(1)]=coeff
        elif degree==2:
            if 2 in powers:A[powers.index(2)][powers.index(2)]=coeff
            else:
                i,j=[k for k,e in enumerate(powers)if e]
                A[i][j]=A[j][i]=coeff/2
    squares=[]
    for i in range(n):
        d=A[i][i]
        if d<0:return None
        if not d:
            if b[i] or any(A[i][j]for j in range(i+1,n)):return None
            continue
        v=[Fraction(0)]*n;v[i]=Fraction(1)
        for j in range(i+1,n):v[j]=A[i][j]/d
        off=b[i]/(2*d)
        squares.append({"weight":_tag(d),"linear":[_tag(x)for x in v],"offset":_tag(off)})
        c-=d*off*off
        for j in range(i+1,n):
            b[j]-=2*d*off*v[j]
            for k in range(i+1,n):A[j][k]-=d*v[j]*v[k]
    if c<=0:return None
    return {"kind":"positive_quadratic_squares","constant":_tag(c),"squares":squares}

def _prove_nonzero(f):
    return _even_proof(f) or _quadratic_proof(f) or _root_proof(f)

def _verify_nonzero(f,proof):
    """Independent receipt check using literal square expansion or integer divisibility.

    Does not call the proof generator and rejects unknown certificate fields.
    """
    if type(proof)is not dict:return False
    kind=proof.get("kind")
    if kind=="positive_even_monomials":
        return set(proof)=={"kind"} and f.coeff_monomial((0,)*len(f.gens))>0 and all(q>0 and not any(k&1 for k in m)for m,q in f.terms())
    if kind=="positive_quadratic_squares":
        if set(proof)!={"kind","constant","squares"} or type(proof["squares"])is not list or not 1<=len(proof["squares"])<=len(f.gens):return False
        c=r2._fraction(proof["constant"])
        if not c>0:return False
        rhs=sp.Poly(sp.Rational(c.numerator,c.denominator),*f.gens,domain=sp.QQ)
        for row in proof["squares"]:
            if type(row)is not dict or set(row)!={"weight","linear","offset"} or type(row["linear"])is not list or len(row["linear"])!=len(f.gens):return False
            w=r2._fraction(row["weight"]);o=r2._fraction(row["offset"]);v=[r2._fraction(x)for x in row["linear"]]
            if w<=0:return False
            def rr(x):return sp.Rational(x.numerator,x.denominator)
            a=sp.Poly(rr(o)+sum(rr(q)*x for q,x in zip(v,f.gens,strict=True)),*f.gens,domain=sp.QQ)
            rhs+=rr(w)*a*a
        return rhs==f
    if kind=="rational_root_theorem":
        if set(proof)!={"kind","variable","primitive_coefficients","checked_roots"}:return False
        j=proof["variable"]
        if type(j)is not int or not 0<=j<len(f.gens) or any(f.degree(x)>0 for i,x in enumerate(f.gens)if i!=j) or f.degree(f.gens[j])<1:return False
        un=sp.Poly(f.as_expr(),f.gens[j],domain=sp.QQ)
        # Reconstruct integer coefficients independently from denominator LCM.
        coeffs=[_q(q)for q in un.all_coeffs()]
        common=math.lcm(*(q.denominator for q in coeffs))
        ints=[int(q*common)for q in coeffs]
        g=math.gcd(*(abs(q)for q in ints))
        ints=[q//g for q in ints]
        if ints!=proof["primitive_coefficients"] or not ints[-1] or max(map(abs,ints))>MAX_ROOT_BOUND:return False
        # Independently enumerate divisor pairs via direct integer modular scan.
        def all_div(n):
            n=abs(n);res=set()
            for k in range(1,math.isqrt(n)+1):
                if n%k==0:res.update((k,n//k))
            return res
        ps,qs=all_div(ints[-1]),all_div(ints[0])
        if 2*len(ps)*len(qs)>MAX_ROOT_CANDIDATES:return False
        roots={(sign*a//math.gcd(a,b),b//math.gcd(a,b))for a in ps for b in qs for sign in (-1,1)}
        # Homogenized integer polynomial avoids Fraction/Horner implementation.
        n=len(ints)-1
        if len(roots)!=proof["checked_roots"]:return False
        return all(sum(v*a**(n-i)*b**i for i,v in enumerate(ints))!=0 for a,b in roots)
    return False

def _domain_poly(base,node):
    # Use R2 bounded polynomial compiler; no rational domain condition syntax
    # inference or non-polynomial predicates.
    data,names,roles,units=r3._bindings(base)
    comp=r2._Polynomial(names,roles,units)
    p,u=comp.compile(node)
    if not p:raise r2.SemanticError("identically zero domain predicate")
    return p,u

def certify(problem):
    base,predicates=_strip(problem)
    old=r3.semantic_form(base)
    if old["schema"]!=r3.SCHEMA:
        return {"form":old,"scope":"unchanged R2 representation","base_form":old,"explicit_polynomials":[],"kept":[],"discarded":[]}
    syms=sp.symbols(f"q0:{len(old['roles'])}")
    guard=_poly(old["nonzero_guard"],syms);pred_rows=[]
    for node in predicates:
        p,u=_domain_poly(base,node)
        h=sp.Poly.from_dict(dict(p),syms,domain=sp.QQ)
        pred_rows.append({"terms":_terms(h),"unit":list(u)})
        guard=_check(guard.lcm(_sqfree(h)).monic())
    factors=guard.factor_list()[1]
    kept=[];discarded=[];newguard=sp.Poly(1,*syms,domain=sp.QQ)
    for f,m in factors:
        if m!=1:raise r2.SemanticError("guard not squarefree")
        f=f.monic();terms=_terms(f)
        proof=_prove_nonzero(f) if base["domain"]=="rational" else None
        if proof is not None:
            if not _verify_nonzero(f,proof):raise r2.SemanticError("nonvanishing proof replay failed")
            discarded.append({"factor":terms,"proof":proof})
        else:kept.append(terms);newguard=_check(newguard*f)
    kept.sort(key=canonical_bytes);discarded.sort(key=lambda z:canonical_bytes(z["factor"]))
    form={**old,"schema":SCHEMA,"nonzero_guard":_terms(newguard.monic())}
    return {"form":form,"scope":"exact bounded Q domains; only independently replayed nonvanishing factors pruned",
            "base_form":old,"explicit_polynomials":pred_rows,"kept":kept,"discarded":discarded}

def semantic_form(obj):
    return certify(obj)["form"]

def semantic_id(obj):
    return content_id(semantic_form(obj))

def verify_certificate(problem,cert,*,scientia_checker=None):
    """Independent original AST replay + guard reconstruction + proof checks."""
    base,predicates=_strip(problem)
    old=cert.get("base_form",{})
    if old.get("schema")!=r3.SCHEMA:
        return cert==certify(problem)
    if not r3.verify_rational_form(base,old,scientia_checker=scientia_checker):return False
    if type(cert)is not dict or set(cert)!={"form","scope","base_form","explicit_polynomials","kept","discarded"}:return False
    syms=sp.symbols(f"q0:{len(old['roles'])}")
    if len(predicates)!=len(cert["explicit_polynomials"]):return False
    accumulated=_poly(old["nonzero_guard"],syms)
    for ast,row in zip(predicates,cert["explicit_polynomials"],strict=True):
        # Build a separate R3 certificate for the predicate. Raw independent
        # verifier must accept supplied polynomial and dimension, not trust R4.
        pred=copy.deepcopy(base);pred["inputs"]["expression"]=ast;pred["inputs"]["output_unit"]=row["unit"]
        cf={**old,"output_unit":row["unit"],"numerator":row["terms"],
            "denominator":_terms(sp.Poly(1,*syms,domain=sp.QQ)),"nonzero_guard":_terms(sp.Poly(1,*syms,domain=sp.QQ))}
        if not r3.verify_rational_form(pred,cf,scientia_checker=scientia_checker):return False
        h=_poly(row["terms"],syms)
        if h.is_zero:return False
        # Independent squarefree reconstruction by derivatives, no factor_list.
        g=h
        for x in syms:g=g.gcd(h.diff(x))
        h=h.exquo(g).monic()
        accumulated=_check(accumulated*h.exquo(accumulated.gcd(h)))
    total=sp.Poly(1,*syms,domain=sp.QQ);kept=sp.Poly(1,*syms,domain=sp.QQ)
    seen=set()
    if type(cert["kept"])is not list or type(cert["discarded"])is not list:return False
    for terms,dropped,proof in [(x,False,None)for x in cert["kept"]]+[(x["factor"],True,x["proof"])for x in cert["discarded"]]:
        f=_poly(terms,syms);ident=content_id(terms)
        if ident in seen or f.is_zero or f.total_degree()<1 or f.LC()!=1 or total.gcd(f).total_degree()!=0:return False
        seen.add(ident);total=_check(total*f)
        if dropped:
            if base["domain"]!="rational" or not _verify_nonzero(f,proof):return False
        else:kept=_check(kept*f)
    # No dropped factor may disappear without a proof; no spurious split or
    # extra restriction may change the domain.
    if total!=accumulated.monic():return False
    return cert["form"]=={**old,"schema":SCHEMA,"nonzero_guard":_terms(kept.monic())}

def _literal(obj,coords):
    base,conds=_strip(obj)
    names={b["name"]:coords[b["role"]]for b in base["inputs"]["variables"]}
    try:
        if any(not r2._evaluate_literal(e,names)for e in conds):return None
    except ZeroDivisionError:return None
    return r3._literal(base,coords)

def compare(left,right):
    try:
        a,b=validate_problem(left),validate_problem(right)
        aid,bid=content_id(a),content_id(b)
        ac,bc=certify(a),certify(b);af,bf=ac["form"],bc["form"]
    except (ContractError,r2.SemanticError,sp.PolynomialError,KeyError,TypeError,ZeroDivisionError) as exc:
        return {"status":"UNRESOLVED","semantic_ids":None,"reason":str(exc)}
    out={"syntactic_ids":[aid,bid],"semantic_ids":[content_id(af),content_id(bf)],"same_syntax":aid==bid}
    if af.get("schema")!=SCHEMA or bf.get("schema")!=SCHEMA:
        return r3.compare(a,b)
    if af==bf:
        # Positive new admission is replayed through independent exact verifier.
        try:
            if not verify_certificate(a,ac) or not verify_certificate(b,bc):
                return {**out,"status":"UNRESOLVED","reason":"independent certificate replay refused"}
        except (ContractError,r2.SemanticError,sp.PolynomialError) as exc:
            return {**out,"status":"UNRESOLVED","reason":str(exc)}
        return {**out,"status":"EXACT_EQUIVALENT","reason":"independently verified reduced rational-point guarded forms"}
    if af["context"]!=bf["context"] or af["roles"]!=bf["roles"] or af["output_unit"]!=bf["output_unit"]:
        return {**out,"status":"NOT_EQUIVALENT_IN_CONTRACT","reason":"distinct typed contexts"}
    if a["assumptions"]or a["constraints"]:
        return {**out,"status":"UNRESOLVED","reason":"opaque context precludes verified witness"}
    vals=[0,1,-1,2,-2,3,-3,4,-4,5,-5,Fraction(1,2),Fraction(-1,2)]
    for count,tup in enumerate(itertools.product(vals,repeat=len(af["roles"])),1):
        coords=dict(zip(af["roles"],map(Fraction,tup),strict=True))
        x,y=_literal(a,coords),_literal(b,coords)
        if x!=y:return {**out,"status":"NOT_EQUIVALENT_IN_CONTRACT","reason":"exact admissible literal witness",
                       "witness":{"coordinates":{k:_tag(v)for k,v in coords.items()},"left":r3._tag(x),"right":r3._tag(y)},"witness_points":count}
        if count>=r3.MAX_WITNESSES:break
    return {**out,"status":"UNRESOLVED","reason":"different guarded forms without proven rational-point difference","witness_points":count}

HOLDOUT_SHA="2db40ca45866def3ca92ecdeacc667666ae3509f013129f854c101ace3c29483"
def run_study(repos):
    """Actual locked holdout replay against R3; proof inspection and controls."""
    import gzip
    import json
    from . import semantic_r4_fixtures
    root=Path(__file__).parent
    fixture=root/"semantic_r4_holdout.json.gz"
    raw=gzip.decompress(fixture.read_bytes())
    if hashlib.sha256(raw).hexdigest()!=HOLDOUT_SHA or raw!=canonical_bytes(semantic_r4_fixtures.generate()):
        raise r2.SemanticError("held-out fixture commitment mismatch")
    cases=json.loads(raw)["cases"]
    s1=r2._repo(repos,"non-neural-program-search")
    src=r2._source(s1,"non-neural-program-search","src/scientia_x/verification.py")
    checker=r2._scientia(s1)
    s2=r2._repo(repos,"science")
    src2=r2._source(s2,"science","apedp_dyn/omega_field_isotopy_certificate.py")
    rows=[];certs=0;direct_checks=0;tamper_rejected=0;proofs={}
    valid=0
    def make(row,key,source):
        p=r2._poly_problem([tuple(b)for b in row["bindings"]],row[key],source,constraints=row["constraints"])
        p["domain"]=row["domain"]
        dom=row[key+"_domain"]
        if dom is not None:p["inputs"]["nonzero_domain"]=dom
        return p
    def form_literal(f,coords):
        def terms(ts):
            return sum((r2._fraction(t["coefficient"])*math.prod(coords[k]**n for k,n in zip(f["roles"],t["powers"],strict=True))for t in ts),Fraction(0))
        return None if not terms(f["nonzero_guard"]) else terms(f["numerator"])/terms(f["denominator"])
    for row in cases:
        a,b=make(row,"left",src),make(row,"right",src2)
        old,new=r3.compare(a,b),compare(a,b)
        assert new["status"]==row["expected"],(row["case"],new)
        receipt={"case":row["case"],"r3":old,"r4":new,"expected":row["expected"],"verified_forms":0,"literal_checks":0,"tamper_rejections":0}
        if not row["case"].startswith("invalid-domain"):
            valid+=1
            for p in (a,b):
                c=certify(p)
                assert verify_certificate(p,c,scientia_checker=checker),row["case"]
                certs+=1;receipt["verified_forms"]+=1
                f=c["form"]
                for tup in itertools.product([Fraction(-4),Fraction(-1),Fraction(0),Fraction(1,2),Fraction(1),Fraction(4)],repeat=len(f["roles"])):
                    coords=dict(zip(f["roles"],tup,strict=True))
                    assert form_literal(f,coords)==_literal(p,coords),row["case"]
                    direct_checks+=1;receipt["literal_checks"]+=1
                for dropped in c["discarded"]:
                    kind=dropped["proof"]["kind"];proofs[kind]=proofs.get(kind,0)+1
                if c["discarded"]:
                    corrupt=copy.deepcopy(c);corrupt["discarded"][0]["proof"]={"kind":"unproved"}
                    assert not verify_certificate(p,corrupt)
                    tamper_rejected+=1;receipt["tamper_rejections"]+=1
                if c["kept"]:
                    # Illegally erase a true/potential domain hole from both
                    # certificate list and reduced form; reconstruction refuses.
                    corrupt=copy.deepcopy(c);removed=corrupt["kept"].pop()
                    syms=sp.symbols(f"q0:{len(f['roles'])}")
                    corrupt["form"]["nonzero_guard"]=_terms(_poly(f["nonzero_guard"],syms).exquo(_poly(removed,syms)))
                    assert not verify_certificate(p,corrupt)
                    tamper_rejected+=1;receipt["tamper_rejections"]+=1
                if c["explicit_polynomials"]:
                    corrupt=copy.deepcopy(c)
                    # Replace first explicit predicate by constant one.
                    corrupt["explicit_polynomials"][0]["terms"]=[{"powers":[0]*len(f["roles"]),"coefficient":rational(1)}]
                    assert not verify_certificate(p,corrupt)
                    tamper_rejected+=1;receipt["tamper_rejections"]+=1
                receipt.setdefault("certificates",[]).append(c)
        rows.append(receipt)
    summary={"cases":len(rows),"passed":len(rows),"r3_exact":sum(r["r3"]["status"]=="EXACT_EQUIVALENT"for r in rows),
             "r3_different":sum(r["r3"]["status"]=="NOT_EQUIVALENT_IN_CONTRACT"for r in rows),
             "r3_unresolved":sum(r["r3"]["status"]=="UNRESOLVED"for r in rows),
             "r4_exact":sum(r["r4"]["status"]=="EXACT_EQUIVALENT"for r in rows),
             "r4_different":sum(r["r4"]["status"]=="NOT_EQUIVALENT_IN_CONTRACT"for r in rows),
             "r4_unresolved":sum(r["r4"]["status"]=="UNRESOLVED"for r in rows),
             "r3_refused_resolved":sum(r["r3"]["status"]=="UNRESOLVED"and r["r4"]["status"]!="UNRESOLVED"for r in rows),
             "independent_exact_certificate_replays":certs,
             "literal_checks":direct_checks,"tamper_rejected":tamper_rejected,"nonvanishing_proofs":proofs}
    artifact={"schema":"axiom-nexus/r4-semantic-holdout-receipt-1","fixture_sha256":HOLDOUT_SHA,"rows":rows,"summary":summary}
    # Keep coordinator receipt compact; full certificate panels saved separately.
    artifact_raw=canonical_bytes(artifact)
    out=Path(repos["study_output"])if repos.get("study_output")else None
    if out:
        out.mkdir(parents=True,exist_ok=True)
        (out/"semantic-r4-holdout-receipt.json").write_bytes(artifact_raw)
    sources=[src,src2]+[{"path":"axiom_loop/nexus/"+name,"sha256":hashlib.sha256((root/name).read_bytes()).hexdigest()}for name in ("semantic_r4.py","semantic_r4_fixtures.py","semantic_r4_holdout.json.gz")]
    result={"schema":"axiom-nexus/r4-semantic-study-1","passed":True,
            "scope":"frozen Q guarded-domain holdout, positive even/weighted-square/rational-root proof; explicit nonzero polynomial entailment; no unrestricted rational point decision",
            "summary":summary,"fixture_sha256":HOLDOUT_SHA,"receipt_sha256":hashlib.sha256(artifact_raw).hexdigest(),
            "sources":sources,"provenance_note":"Synthetic APEDP/SCIENTIA source envelopes; actual SCIENTIA independently executes quotient cross-multiplication. APEDP is fixture provenance, not rational proof checker."}
    canonical_bytes(result)
    return result

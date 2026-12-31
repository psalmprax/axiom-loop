"""R3 exact partial rational functions.

A rational AST denotes a partial function. Every division and negative power
adds a nonzero guard *before* reduction. Guard zero loci are combined via a
monic squarefree product; cancellation never widens the domain. Unequal guard
polynomials need not imply unequal rational-point domains, so a distinguishing
literal witness is mandatory for a mathematical difference verdict.
"""
from __future__ import annotations

import hashlib
import itertools
from fractions import Fraction
from pathlib import Path
from typing import Any

import sympy as sp

from . import semantic as r2
from .contract import ContractError, canonical_bytes, content_id, rational, validate_problem

SCHEMA = "axiom-nexus/partial-rational-3"
MAX_WITNESSES = 256

class RationalCompiler(r2._Polynomial):
    def __init__(self, names, roles, units):
        super().__init__(names, roles, units)
        self.one = {self.zero_monomial: Fraction(1)}
        # Symbols are internal and map only to ordered semantic roles.
        self.symbols = sp.symbols(f"v0:{len(names)}")

    def as_sympy(self, p):
        return sp.Poly.from_dict(dict(p), self.symbols, domain=sp.QQ)

    def sparse(self, p):
        return self._check({m: Fraction(int(q.p), int(q.q)) for m,q in p.terms() if q})

    def normalize(self, n, d):
        if not d:
            raise r2.SemanticError("identically zero denominator")
        if not n:
            return {}, self.one
        N,D = self.as_sympy(n),self.as_sympy(d)
        g = N.gcd(D)
        N,D=N.exquo(g),D.exquo(g)
        lc=D.LC()
        return self.sparse(N.mul_ground(1/lc)),self.sparse(D.mul_ground(1/lc))

    def guard(self, a, b):
        if not a or not b:
            raise r2.SemanticError("empty syntactic domain")
        A,B=self.as_sympy(a),self.as_sympy(b)
        # Squarefree part represents exactly the same nonzero guard over Q.
        # LCM removes repeated factors without changing the domain.
        sa,sb=A.sqf_part().monic(),B.sqf_part().monic()
        return self.sparse(sa.lcm(sb).monic())

    def compile(self, node: object, depth: int=0):
        self.nodes += 1
        if self.nodes > r2.MAX_AST_NODES or depth > r2.MAX_AST_DEPTH:
            raise r2.SemanticError("expression structural budget exceeded")
        if type(node) is not dict:
            raise r2.SemanticError("expression must be a strict AST object")
        op=node.get("op")
        if op=="const":
            v=r2._exact_keys(node,{"op","value","unit"},"constant")
            return self._check({self.zero_monomial:r2._fraction(v["value"])}),self.one,self.one,r2._unit(v["unit"])
        if op=="var":
            v=r2._exact_keys(node,{"op","name"},"variable")
            name=r2._name(v["name"],"variable")
            if name not in self.index: raise r2.SemanticError("undeclared variable")
            exp=[0]*len(self.index);exp[self.index[name]]=1
            return {tuple(exp):Fraction(1)},self.one,self.one,self.units[name]
        if op=="neg":
            v=r2._exact_keys(node,{"op","arg"},"negation")
            n,d,g,u=self.compile(v["arg"],depth+1)
            return self.scale(n,Fraction(-1)),d,g,u
        if op=="pow":
            v=r2._exact_keys(node,{"op","base","exponent"},"power")
            e=v["exponent"]
            if type(e) is not int or abs(e)>r2.MAX_DEGREE:
                raise r2.SemanticError("bounded integer exponent required")
            n,d,g,u=self.compile(v["base"],depth+1)
            if not n and e<=0: raise r2.SemanticError("identically zero base to nonpositive power")
            if e<0:
                g=self.guard(g,n);n,d=d,n
            N,D=self.one,self.one
            for _ in range(abs(e)):
                N,D=self.mul(N,n),self.mul(D,d)
            N,D=self.normalize(N,D)
            return N,D,g,r2._unit_add(r2.ZERO_UNIT,u,e)
        if op not in ("add","sub","mul","div"):
            raise r2.SemanticError("unsupported rational operator")
        v=r2._exact_keys(node,{"op","left","right"},"binary")
        a,b,g,ua=self.compile(v["left"],depth+1)
        c,d,h,ub=self.compile(v["right"],depth+1)
        guard=self.guard(g,h)
        if op in ("add","sub"):
            if ua!=ub: raise r2.SemanticError("addition/subtraction of unequal dimensions")
            n,den=self.add(self.mul(a,d),self.mul(c,b),-1 if op=="sub" else 1),self.mul(b,d)
            unit=ua
        elif op=="mul":
            n,den=self.mul(a,c),self.mul(b,d)
            unit=r2._unit_add(ua,ub)
        else:
            guard=self.guard(guard,c)
            n,den=self.mul(a,d),self.mul(b,c)
            unit=r2._unit_add(ua,ub,-1)
        n,den=self.normalize(n,den)
        return n,den,guard,unit

def _terms(p):
    return [{"powers":list(m),"coefficient":rational(q.numerator,q.denominator)}for m,q in sorted(p.items())]

def _bindings(p):
    if p["domain"] not in {"rational","symbolic"}:
        raise r2.SemanticError("rational AST requires rational or symbolic domain")
    data=r2._exact_keys(p["inputs"],{"representation","variables","expression","output_unit"},"partial rational IR")
    raw=data["variables"]
    if type(raw) is not list or not 1<=len(raw)<=r2.MAX_VARIABLES:
        raise r2.SemanticError("bounded nonempty variable list required")
    vs=[r2._exact_keys(v,{"name","role"},"variable binding")for v in raw]
    names=[r2._name(v["name"],"local name")for v in vs]
    roles=[r2._name(v["role"],"semantic role")for v in vs]
    if len(set(names))!=len(names) or len(set(roles))!=len(roles):
        raise r2.SemanticError("bijective role map required")
    if set(p["units"])!=set(names):raise r2.SemanticError("explicit units required")
    units={n:r2._unit(p["units"][n])for n in names}
    return data,names,roles,units

def semantic_form(obj):
    p=validate_problem(obj)
    data=p["inputs"]
    if not isinstance(data,dict) or data.get("representation") not in {"rational_polynomial","rational_function"}:
        return r2.semantic_form(p)
    data,names,roles,units=_bindings(p)
    comp=RationalCompiler(names,roles,units)
    n,d,g,u=comp.compile(data["expression"])
    if u!=r2._unit(data["output_unit"]):
        raise r2.SemanticError("declared output dimension disagrees with expression")
    return {"schema":SCHEMA,"representation":"partial_rational_function",
            "context":r2._context(p,{role:list(units[name])for name,role in zip(names,roles,strict=True)}),
            "roles":comp.roles,"output_unit":list(u),
            "numerator":_terms(n),"denominator":_terms(d),"nonzero_guard":_terms(g)}

def semantic_id(obj):
    return content_id(semantic_form(obj))

def _literal(p,coordinates):
    names={x["name"]:coordinates[x["role"]]for x in p["inputs"]["variables"]}
    try:
        # The convention agrees with R2: x^0=1 where its base is defined.
        return r2._evaluate_literal(p["inputs"]["expression"],names)
    except ZeroDivisionError:
        return None

def _tag(q):
    return None if q is None else rational(q.numerator,q.denominator)

def _witness(a,b,roles):
    # Deterministic bounded exact search, not an equivalence oracle.
    vals=[0,1,-1,2,-2,3,-3,4,-4,5,-5,Fraction(1,2),Fraction(-1,2)]
    count=0
    for tup in itertools.product(vals,repeat=len(roles)):
        coords=dict(zip(roles,map(Fraction,tup),strict=True))
        x,y=_literal(a,coords),_literal(b,coords)
        count+=1
        if x!=y:return {"coordinates":{k:_tag(v)for k,v in coords.items()},"left":_tag(x),"right":_tag(y)},count
        if count>=MAX_WITNESSES:break
    return None,count

def compare(left,right):
    try:
        a,b=validate_problem(left),validate_problem(right)
    except ContractError as exc:
        return {"status":"UNRESOLVED","syntactic_ids":[None,None],"semantic_ids":None,"same_syntax":False,"reason":str(exc)}
    aid,bid=content_id(a),content_id(b)
    result={"syntactic_ids":[aid,bid],"same_syntax":aid==bid,"semantic_ids":None}
    try:
        af,bf=semantic_form(a),semantic_form(b)
    except (ContractError,r2.SemanticError,sp.PolynomialError) as exc:
        return {**result,"status":"UNRESOLVED","reason":str(exc)}
    result.update(semantic_ids=[content_id(af),content_id(bf)],context_equal=af["context"]==bf["context"])
    if af==bf:
        return {**result,"status":"EXACT_EQUIVALENT","reason":"identical guarded exact normal forms"}
    if af["representation"]!=bf["representation"] or af["context"]!=bf["context"]:
        return {**result,"status":"NOT_EQUIVALENT_IN_CONTRACT","reason":"distinct typed contexts"}
    if af["schema"]!=SCHEMA or bf["schema"]!=SCHEMA:
        return r2.compare(a,b)
    if af["roles"]!=bf["roles"] or af["output_unit"]!=bf["output_unit"]:
        return {**result,"status":"NOT_EQUIVALENT_IN_CONTRACT","reason":"distinct role/dimension contracts"}
    if a["assumptions"] or a["constraints"]:
        return {**result,"status":"UNRESOLVED","reason":"opaque assumptions/constraints prevent proof of witness admissibility"}
    witness,count=_witness(a,b,af["roles"])
    if witness is not None:
        return {**result,"status":"NOT_EQUIVALENT_IN_CONTRACT","reason":"exact literal witness","witness":witness,"witness_points":count}
    return {**result,"status":"UNRESOLVED","reason":"different guarded forms without a witnessed rational-point difference",
            "witness_points":count}

# Independent replay: raw symbolic numerator/denominator arithmetic with no
# cancellation, plus irreducible-factor sets of every pre-cancellation guard.
# This intentionally does NOT call RationalCompiler/semantic_form.
def verify_rational_form(problem, form, *, scientia_checker=None):
    p=validate_problem(problem)
    if form.get("schema")!=SCHEMA:
        raise r2.SemanticError("not a guarded rational certificate")
    data,names,roles,units=_bindings(p)
    ordered=sorted(roles)
    symbols=sp.symbols(f"q0:{len(roles)}")
    variables={n:symbols[ordered.index(role)]for n,role in zip(names,roles,strict=True)}
    def poly(e):
        v=sp.Poly(e,*symbols,domain=sp.QQ)
        if v.total_degree()>48 or len(v.terms())>2048:
            raise r2.SemanticError("independent raw expansion exceeds scoped replay budget")
        return v
    nodes=0
    def raw(e,depth=0):
        nonlocal nodes
        nodes+=1
        if type(e) is not dict or nodes>r2.MAX_AST_NODES or depth>r2.MAX_AST_DEPTH:
            raise r2.SemanticError("invalid or excessive replay AST")
        op=e.get("op")
        if op=="const":
            r2._exact_keys(e,{"op","value","unit"},"constant")
            q=r2._fraction(e["value"])
            if max(q.numerator.bit_length(),q.denominator.bit_length())>r2.MAX_COEFF_BITS:
                raise r2.SemanticError("coefficient budget")
            return poly(sp.Rational(q.numerator,q.denominator)),poly(1),[],r2._unit(e["unit"])
        if op=="var":
            r2._exact_keys(e,{"op","name"},"variable")
            if e["name"]not in variables:raise r2.SemanticError("undeclared variable")
            return poly(variables[e["name"]]),poly(1),[],units[e["name"]]
        if op=="neg":
            r2._exact_keys(e,{"op","arg"},"negation")
            n,d,g,u=raw(e["arg"],depth+1);return -n,d,g,u
        if op=="pow":
            r2._exact_keys(e,{"op","base","exponent"},"power")
            a,b,g,u=raw(e["base"],depth+1);k=e["exponent"]
            if type(k)is not int or abs(k)>r2.MAX_DEGREE or (a.is_zero and k<=0):
                raise r2.SemanticError("invalid power")
            if k<0:g=g+[a];a,b=b,a
            return poly((a**abs(k)).as_expr()),poly((b**abs(k)).as_expr()),g,r2._unit_add(r2.ZERO_UNIT,u,k)
        r2._exact_keys(e,{"op","left","right"},"binary")
        a,b,g,u=raw(e["left"],depth+1);c,d,h,v=raw(e["right"],depth+1);g=g+h
        if op in ("add","sub"):
            if u!=v:raise r2.SemanticError("dimension mismatch")
            n,den=(a*d+c*b if op=="add" else a*d-c*b),b*d
            o=u
        elif op=="mul":n,den,o=a*c,b*d,r2._unit_add(u,v)
        elif op=="div":n,den,o=a*d,b*c,r2._unit_add(u,v,-1);g=g+[c]
        else:raise r2.SemanticError("unknown AST op")
        return poly(n.as_expr()),poly(den.as_expr()),g,o
    def parse(ts):
        # Strictly canonical sparse terms, no duplicate monomials or zero coefficients.
        if type(ts) is not list or len(ts)>r2.MAX_TERMS:raise r2.SemanticError("invalid certificate terms")
        d={}
        for t in ts:
            row=r2._exact_keys(t,{"powers","coefficient"},"term")
            powers=row["powers"]
            if type(powers) is not list or len(powers)!=len(roles) or any(type(v)is not int or v<0 for v in powers) or sum(powers)>r2.MAX_DEGREE:
                raise r2.SemanticError("invalid monomial exponents")
            key=tuple(powers);coef=r2._fraction(row["coefficient"])
            if not coef or key in d or max(coef.numerator.bit_length(),coef.denominator.bit_length())>r2.MAX_COEFF_BITS:raise r2.SemanticError("noncanonical sparse terms")
            d[key]=sp.Rational(coef.numerator,coef.denominator)
        if list(d)!=sorted(d):raise r2.SemanticError("noncanonical monomial ordering")
        return sp.Poly.from_dict(d,symbols,domain=sp.QQ)
    def factors(polys):
        out=set()
        for v in polys:
            if v.is_zero:raise r2.SemanticError("empty guard")
            for f,_ in v.factor_list()[1]:
                out.add(tuple(f.monic().terms()))
        return out
    n,d,guards,u=raw(data["expression"])
    N,D,G=(parse(form[k])for k in ("numerator","denominator","nonzero_guard"))
    expected_context=r2._context(p,{role:list(units[name])for name,role in zip(names,roles,strict=True)})
    expected_keys={"schema","representation","context","roles","output_unit","numerator","denominator","nonzero_guard"}
    if set(form)!=expected_keys or form["representation"]!="partial_rational_function" or form["roles"]!=ordered or form["context"]!=expected_context or form["output_unit"]!=list(u) or u!=r2._unit(data["output_unit"]):
        return False
    if D.is_zero or G.is_zero or d.is_zero:return False
    if D.LC()!=1 or G.LC()!=1 or N.gcd(D).total_degree()!=0:return False
    if any(power!=1 for _,power in G.factor_list()[1]):return False
    if not (n*D-N*d).is_zero:return False
    if scientia_checker is not None:
        # Distinct sparse Fraction engine checks the cross-multiplication identity.
        def ast(v):
            out=("const",0)
            for powers,coef in v.terms():
                term=("div",("const",int(coef.p)),("const",int(coef.q)))
                for role,k in zip(ordered,powers,strict=True):
                    for _ in range(k):term=("mul",term,("var",role))
                out=("add",out,term)
            return out
        result=scientia_checker(("mul",ast(n),ast(D)),("mul",ast(N),ast(d)),variables=ordered)
        if result.status!="VERIFIED_EQUIVALENT":return False
    # Raw guards may contain denominator factors from previous divisions; they
    # already belong to the inherited guards, so the union is unaffected.
    if factors(guards)!=factors([G]):return False
    # Literal domain condition must also cover denominator of emitted quotient.
    if not factors([D])<=factors([G]):return False
    return True


def _study(repos):
    """Frozen three-way panel: exact scope extensions, adversarial controls,
    and explicit unresolved rational-point domain equality (no unsafe merge).
    """
    import random
    import copy
    rng=random.Random(20261231110703)
    # Source provenance is the pinned real SCIENTIA/APEDP implementations,
    # even though this rational oracle is separate from their finite-field API.
    scientia=r2._repo(repos,"non-neural-program-search")
    source=r2._source(scientia,"non-neural-program-search","src/scientia_x/verification.py")
    checker=r2._scientia(scientia)
    science=r2._repo(repos,"science")
    source2=r2._source(science,"science","apedp_dyn/omega_field_isotopy_certificate.py")
    rows=[];forms_checked=0;direct_checks=0;tamper_rejected=0
    C,V,B,P=r2._const,r2._var,r2._bin,r2._pow
    def problem(e,src=source,bindings=None,**kw):
        return r2._poly_problem(bindings or [("x","a")],e,src,**kw)
    def verify_literal_form(p,f,coords):
        def terms(ts):
            v=Fraction(0)
            for t in ts:
                v+=r2._fraction(t["coefficient"])*__import__("math").prod(coords[k]**n for k,n in zip(f["roles"],t["powers"],strict=True))
            return v
        raw=_literal(p,coords)
        got=None if not terms(f["nonzero_guard"]) else terms(f["numerator"])/terms(f["denominator"])
        return got==raw
    def case(name,a,b,expected,*,check=True):
        nonlocal forms_checked,direct_checks,tamper_rejected
        result=compare(a,b);baseline=r2.compare(a,b)
        assert result["status"]==expected,(name,result)
        form_ids=[];checks=0
        if check:
            for p in (a,b):
                f=semantic_form(p)
                assert verify_rational_form(p,f,scientia_checker=checker),name
                forms_checked+=1;form_ids.append(content_id(f))
                for coords in itertools.product([Fraction(-3),Fraction(-1),Fraction(0),Fraction(1,2),Fraction(1),Fraction(2),Fraction(3)],repeat=len(f["roles"])):
                    assert verify_literal_form(p,f,dict(zip(f["roles"],coords,strict=True))),name
                    checks+=1
                bad=copy.deepcopy(f)
                # Change the coefficient of first numerator term, or inject a
                # nonzero numerator into a zero-valued certified form.
                if bad["numerator"]:
                    t=bad["numerator"][0];q=r2._fraction(t["coefficient"])
                    new=q+1 if q!=-1 else q+2
                    t["coefficient"]=rational(new.numerator,new.denominator)
                else:bad["numerator"]=[{"powers":[0]*len(f["roles"]),"coefficient":rational(1)}]
                assert not verify_rational_form(p,bad),name
                tamper_rejected+=1
                if f["nonzero_guard"]!=[{"powers":[0]*len(f["roles"]),"coefficient":rational(1)}]:
                    bad=copy.deepcopy(f);bad["nonzero_guard"]=[{"powers":[0]*len(f["roles"]),"coefficient":rational(1)}]
                    assert not verify_rational_form(p,bad),name
                    tamper_rejected+=1
        direct_checks+=checks
        rows.append({"case":name,"expected":expected,"r2":baseline,"r3":result,"independent_form_ids":form_ids,"literal_checks":checks})
    x=V("x");y=V("y")
    for i in range(32):
        root=rng.randrange(-4,5);scale=rng.choice([2,3,5,-2,-3]);a=rng.randrange(1,8)
        f=B("sub",x,C(root));g=B("add",x,C(a))
        # Same partial function and same holes despite repeated cancellations.
        e=B("div",B("mul",g,f),f)
        e2=B("div",B("mul",B("mul",C(scale),g),P(f,2)),B("mul",C(scale),P(f,2)))
        case(f"cancelled-factor-{i}",problem(e),problem(e2,source2),"EXACT_EQUIVALENT")
        case(f"hole-not-total-{i}",problem(e),problem(g,source2),"NOT_EQUIVALENT_IN_CONTRACT")
        # Same role geometry, different local symbols, inverse vs division.
        u=V("u");h=B("sub",u,C(root))
        case(f"negative-power-{i}",problem(P(f,-1)),problem(B("div",C(1),h),source2,[("u","a")]),"EXACT_EQUIVALENT")
    for i in range(16):
        # Union of two distinct hyperplane guards, both even multiplicities and
        # syntactic association differ. Different internal factor order only.
        a=rng.randrange(1,5);b=rng.randrange(1,5)
        f=B("sub",x,C(a));g=B("sub",y,C(b))
        e=B("mul",B("div",f,f),B("div",g,g))
        e2=B("div",P(B("mul",g,f),2),P(B("mul",f,g),2))
        bind=[("x","a"),("y","b")]
        case(f"union-poles-{i}",problem(e,bindings=bind),problem(e2,source2,bind),"EXACT_EQUIVALENT")
        case(f"nested-hole-{i}",problem(B("div",B("div",f,g),B("div",f,g)),bindings=bind),
             problem(B("div",f,f),source2,bind),"NOT_EQUIVALENT_IN_CONTRACT")
    # x^2+1 has no rational zero; unequal guard algebra alone cannot prove
    # unequal rational point domain. Our sound but incomplete matcher refuses.
    p=B("add",P(x,2),C(1))
    case("positive-polynomial-guard",problem(B("div",p,p)),problem(C(1),source2),"UNRESOLVED")
    case("explicit-constraint-witness-unknown",problem(B("div",x,x),constraints=["x nonzero"]),problem(C(1),source2,constraints=["x nonzero"]),"UNRESOLVED")
    case("nested-division-hole",problem(B("div",C(1),B("div",C(1),x))),problem(x,source2),"NOT_EQUIVALENT_IN_CONTRACT")
    case("zero-numerator-with-hole",problem(B("div",C(0),x)),problem(C(0),source2),"NOT_EQUIVALENT_IN_CONTRACT")
    case("zero-power-retains-hole",problem(P(B("div",C(1),x),0)),problem(B("div",x,x),source2),"EXACT_EQUIVALENT")
    # Scope: fail closed on invalid contracts and unsupported operators.
    for name,e in [("zero-denominator",B("div",C(1),C(0))),("zero-negative-power",P(C(0),-1)),("zero-zero",P(C(0),0)),("unknown-op",{"op":"sin","arg":x}),("degree-bound",P(x,13)),("undeclared",V("z")),("dimension",B("add",x,C(1,(1,0,0,0,0,0,0))))]:
        case(name,problem(C(1)),problem(e,source2),"UNRESOLVED",check=False)
    # Exact replay of the nine original R2 rational refusal fixtures (same
    # constructors, labels and expressions). The finite-field refusal path is
    # delegated unchanged to R2 and covered by the R2 regression.
    oldbase=problem(x)
    prior=[]
    originals=[
        ("cancelled-pole",B("div",x,x),"NOT_EQUIVALENT_IN_CONTRACT"),
        ("zero-denominator",B("div",x,C(0)),"UNRESOLVED"),
        ("negative-power",P(x,-1),"NOT_EQUIVALENT_IN_CONTRACT"),
        ("zero-zero",P(C(0),0),"UNRESOLVED"),
        ("unknown-op",{"op":"sin","arg":x},"UNRESOLVED"),
        ("degree-budget",P(x,r2.MAX_DEGREE+1),"UNRESOLVED"),
        ("undeclared-role",V("y"),"UNRESOLVED"),
        ("mismatched-dimension",B("add",x,C(1,(1,0,0,0,0,0,0))),"UNRESOLVED")]
    for name,e,expected in originals:
        q=problem(e)
        before=r2.compare(oldbase,q);after=compare(oldbase,q)
        assert before["status"]=="UNRESOLVED" and after["status"]==expected,name
        prior.append({"case":name,"r2":before,"r3":after})
    duplicate=problem(x,bindings=[("x","a"),("y","a")])
    before=r2.compare(oldbase,duplicate);after=compare(oldbase,duplicate)
    assert before["status"]==after["status"]=="UNRESOLVED"
    prior.append({"case":"ambiguous-role","r2":before,"r3":after})
    summary={"cases":len(rows),"passed":len(rows),"exact_equivalent":sum(r["expected"]=="EXACT_EQUIVALENT"for r in rows),
             "different":sum(r["expected"]=="NOT_EQUIVALENT_IN_CONTRACT"for r in rows),
             "unresolved":sum(r["expected"]=="UNRESOLVED"for r in rows),
             "r2_unresolved_now_resolved":sum(r["r2"]["status"]=="UNRESOLVED"and r["r3"]["status"]!="UNRESOLVED"for r in rows),
             "r2_unresolved_now_equivalent":sum(r["r2"]["status"]=="UNRESOLVED"and r["r3"]["status"]=="EXACT_EQUIVALENT"for r in rows),
             "original_r2_rational_refusals_replayed":len(prior),"original_r2_rational_refusals_now_resolved":sum(r["r3"]["status"]!="UNRESOLVED"for r in prior),"independent_exact_form_replays":forms_checked,"scientia_cross_multiplication_checks":forms_checked,"literal_checks":direct_checks,"tamper_rejected":tamper_rejected}
    return {"schema":"axiom-nexus/r3-semantic-study-1","passed":True,
            "scope":"bounded Q rational partial functions with preserved syntactic denominator guards; exact token context, no inference of rational-point nonvanishing or opaque assumptions",
            "source_commitments":[source,source2],"sources":[source,source2,
                 {"path":"axiom_loop/nexus/semantic_r3.py","sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}],
            "provenance_note":"Synthetic fixture envelopes use APEDP and SCIENTIA pinned provenance identifiers; SCIENTIA is actually executed for cross-multiplication; APEDP is not an independent rational oracle.",
            "module_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"summary":summary,"rows":rows,"prior_r2_rational_refusals":prior}

def run_study(repos):
    result=_study(repos)
    canonical_bytes(result)
    return result

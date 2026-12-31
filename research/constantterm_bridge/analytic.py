"""Bounded exact arithmetic/analytic diagnostics for seven constantterm/gln declarations.

This module does NOT prove the seven Results.* declarations. Their actual Lean
statements contain sorry, and several imply major unresolved global conjectures.
We implement conditional/local certification and independently check concrete
known examples; unsupported global claims remain explicit.
"""
from __future__ import annotations
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import combinations,product
from pathlib import Path
import hashlib,importlib,json,math,re,subprocess,sys
import sympy as sp

CHALLENGE_SHA="7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d"
NAMES=("ramanujan_selberg","ramanujan","riemann_hypothesis_standard_and_pairs",
       "riemann_hypothesis_automorphic_and_sato_tate","grandRiemann",
       "eigenvalue_one_quarter_implies_artin","eigenvalueOneQuarter")
BRIDGE_FILES=("modular_realization","artin_gl2","functorial_transfer","quadratic_correspondence","extension_fields","finite_hecke_general")
X=sp.symbols("X")

def sha(raw):return hashlib.sha256(raw).hexdigest()
def typed(v):
    if v is None or type(v)in (bool,int,str):return v
    if isinstance(v,(sp.Rational,Fraction)):
        if v.denominator==1:return int(v)
        return str(v)
    if isinstance(v,(tuple,list)):return [typed(x)for x in v]
    if isinstance(v,dict):return {str(k):typed(x)for k,x in v.items()}
    raise TypeError(type(v))

def write(out,name,x):
    data=json.dumps(typed(x),sort_keys=True,separators=(",",":"),allow_nan=False).encode()+b"\n"
    (Path(out)/name).write_bytes(data);return sha(data)

def patharg(repos,key):
    p=repos[key]
    return Path(p["path"]if isinstance(p,dict)else p).resolve()

def declaration_map(challenge):
    raw=Path(challenge).read_bytes()
    if sha(raw)!=CHALLENGE_SHA:raise ValueError("Challenge.lean SHA mismatch")
    text=raw.decode()
    target={}
    for name in NAMES:
        matches=list(re.finditer(r"(?m)^theorem "+re.escape(name)+r"\s*:",text))
        if len(matches)!=1:raise ValueError("ambiguous theorem "+name)
        a=matches[0].start();b=text.index(":= sorry",a)+len(":= sorry")
        statement=text[a:b]
        if "\n\ntheorem "in statement or not statement.endswith(":= sorry"):raise ValueError("declaration boundary")
        target["Results."+name]={"source_declaration_sha256":sha(statement.encode()),"source_start_line":text[:a].count("\n")+1,
            "source_end_line":text[:b].count("\n")+1,"source_has_sorry":True,"full_theorem_proved":False,
            "source_statement":statement}
    return target

def bridge_modules(loop):
    head=subprocess.check_output(["git","-C",str(loop),"rev-parse","HEAD"],text=True).strip()
    path=loop/"research/partial-shtuka-bridge";sys.path.insert(0,str(path))
    modules={};sources=[]
    for name in BRIDGE_FILES:
        p=path/(name+".py");rel=str(p.relative_to(loop));raw=p.read_bytes()
        committed=subprocess.check_output(["git","-C",str(loop),"show",head+":"+rel])
        if committed!=raw:raise ValueError("uncommitted source "+rel)
        m=importlib.import_module(name)
        if Path(m.__file__).resolve()!=p.resolve():raise ValueError("wrong imported source")
        modules[name]=m;sources.append({"repository":"psalmprax/axiom-loop","revision":head,"path":rel,"sha256":sha(raw)})
    return modules,sources

def exact_rational(value):
    if type(value)is int or isinstance(value,(Fraction,sp.Rational)):
        return sp.Rational(value)
    raise ValueError("exact rational required")

def hermite_bound(coefficients,B):
    """Certify roots of a square-free real trace polynomial in [-sqrt(B),sqrt(B)].

    For trace pairing H_ij=Tr(C^(i+j)) of the square-free coordinate algebra,
    H positive definite iff all roots are real. With all roots real, weighted
    form W_ij=Tr((B-C^2)C^(i+j)) is PSD iff their squares are at most B.
    All principal minors are exact rationals; the second check uses independent
    exact real-root counting of the polynomial and C^2's characteristic polynomial.
    """
    B=exact_rational(B)
    if B<0 or len(coefficients)<2 or len(coefficients)>9:raise ValueError("bounded degree or B")
    P=sp.Poly.from_list([exact_rational(c)for c in coefficients],X,domain=sp.QQ)
    if P.degree()<1 or P.degree()!=len(coefficients)-1:raise ValueError("leading coefficient")
    P=P.monic().sqf_part();d=P.degree()
    C=sp.zeros(d)
    for i in range(d-1):C[i+1,i]=1
    for i,c in enumerate(reversed(P.all_coeffs()[1:])):C[i,d-1]=-c
    A=sp.eye(d);tr=[]
    for j in range(2*d+1):tr.append(sp.trace(A));A=A*C
    H=sp.Matrix(d,d,lambda i,j:tr[i+j])
    W=sp.Matrix(d,d,lambda i,j:B*tr[i+j]-tr[i+j+2])
    leads=[H[:k,:k].det()for k in range(1,d+1)]
    principals=[W.extract(I,I).det()for n in range(1,d+1)for I in combinations(range(d),n)]
    real=bool(all(x>0 for x in leads));bounded=bool(real and all(x>=0 for x in principals))
    real_count=int(P.count_roots(-sp.oo,sp.oo))
    Q=sp.Poly((C*C).charpoly(X).as_expr(),X,domain=sp.QQ).sqf_part()
    square_count=int(Q.count_roots(0,B))
    independent=bool(real_count==d and square_count==Q.degree())
    if bounded!=independent or real!=(real_count==d):raise RuntimeError("Hermite/Sturm discrepancy")
    return {"passed":bounded,"all_trace_roots_real":real,"degree":d,"bound_squared":B,"squarefree_trace_polynomial":P.all_coeffs(),
        "trace_form_leading_minors":leads,"weighted_form_principal_minor_count":len(principals),
        "weighted_form_negative_minors":sum(bool(x<0) for x in principals),
        "weighted_form_zero_minors":sum(bool(x==0) for x in principals),
        "sturm_real_root_count":real_count,"square_polynomial_degree":Q.degree(),"sturm_square_roots_in_closed_interval":square_count,
        "independent_agreement":True}

def primes(limit):
    flag=bytearray(b"\1")*(limit+1);flag[:2]=b"\0\0"
    for p in range(2,math.isqrt(limit)+1):
        if flag[p]:flag[p*p:limit+1:p]=b"\0"*len(flag[p*p:limit+1:p])
    return [p for p in range(2,limit+1)if flag[p]]

def delta_product(limit):
    """Coefficient tau(n) from the exact truncated eta product."""
    if type(limit)is not int or not 1<=limit<=2048:raise ValueError("coefficient budget")
    arr=[1]+[0]*(limit-1)
    for n in range(1,limit):
        old=arr;arr=old.copy()
        for j in range(1,min(24,(limit-1)//n)+1):
            c=(-1)**j*math.comb(24,j);step=n*j
            for i in range(step,limit):arr[i]+=c*old[i-step]
    return [0]+arr

def delta_differential(limit):
    """Independent coefficient recurrence q D'/D = -24 sum sigma_1(n) q^n for D=Delta/q."""
    if type(limit)is not int or not 1<=limit<=2048:raise ValueError("coefficient budget")
    sig=[0]*limit
    for i in range(1,limit):
        for j in range(i,limit,i):sig[j]+=i
    arr=[1]+[0]*(limit-1)
    for n in range(1,limit):
        v=-24*sum(sig[j]*arr[n-j]for j in range(1,n+1));arr[n],r=divmod(v,n)
        if r:raise RuntimeError("nonintegral differential recurrence")
    return [0]+arr

def local2(a,d):
    a=exact_rational(a);d=exact_rational(d)
    if d<=0:raise ValueError("positive real determinant case only")
    return (sp.Integer(1),-a,d)

def pure2(a,d):
    a=exact_rational(a);d=exact_rational(d)
    if d<=0:raise ValueError("positive real determinant case only")
    return bool(a*a<=4*d)

def companion(a,d):
    return sp.Matrix([[exact_rational(a),-exact_rational(d)],[1,0]])

def det_factor(A):
    return tuple(A.charpoly(X).all_coeffs())

def poly_mul(a,b):
    o=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):o[i+j]+=x*y
    return tuple(o)

def tensor_factor(a,d,b,e):
    a,d,b,e=map(exact_rational,(a,d,b,e))
    if d<=0 or e<=0:raise ValueError("positive determinant toy case")
    return (sp.Integer(1),-a*b,e*a*a+d*b*b-2*d*e,-d*e*a*b,d*d*e*e)

def tensor_newton(a,d,b,e):
    a,d,b,e=map(exact_rational,(a,d,b,e))
    u=[sp.Integer(2),a];v=[sp.Integer(2),b]
    for j in range(2,5):u.append(a*u[-1]-d*u[-2]);v.append(b*v[-1]-e*v[-2])
    c=[sp.Integer(1)]
    for j in range(1,5):c.append(-sum(c[j-i]*u[i]*v[i]for i in range(1,j+1))/j)
    return tuple(c)

def shift_factor(c,p,x):
    # Source central exponent x is L(s+x); the Euler eigenvalues scale by p^-x.
    if type(x)is not int or not -8<=x<=8:raise ValueError("integral exponent budget")
    q=sp.Rational(p)**(-x)
    return tuple(z*q**i for i,z in enumerate(c))

def factor_orders(num,den):
    """Formal exact order per complex root in an irreducible characteristic-zero factor."""
    a=sp.Poly.from_list(list(reversed(num)),X,domain=sp.QQ)
    b=sp.Poly.from_list(list(reversed(den)),X,domain=sp.QQ)
    if a.is_zero or b.is_zero:raise ValueError("zero polynomial")
    o=Counter()
    for sign,p in ((1,a),(-1,b)):
        for f,m in p.factor_list()[1]:
            o[tuple(f.monic().all_coeffs())]+=sign*m
    return dict((k,v)for k,v in o.items()if v)

def qpoly(a,q):return (sp.Integer(1),-sp.Integer(a),sp.Integer(q))

def zeta_elliptic(a,q):
    """Genus-one finite-field zeta certificate; no number-field RH implication."""
    if type(a)is not int or type(q)is not int or q<2:raise ValueError("integer finite field tuple")
    P=qpoly(a,q);D=poly_mul((1,-1),(1,-q))
    # qT² P(1/qT)=P(T), also for D; hence quotient functional equation.
    reciprocal=(P[2]/q,P[1],q*P[0]);rd=(sp.Rational(D[2],q),sp.Integer(D[1]),sp.Integer(q*D[0]))
    fun=bool(tuple(reciprocal)==P and tuple(rd)==D)
    pure=pure2(a,q)
    no_cancel=(sum(P)!=0 and sum(P[i]*sp.Rational(1,q)**i for i in range(3))!=0)
    return {"critical_radius_certified":bool(pure),"functional_equation":fun,"uncancelled_poles":bool(no_cancel),"numerator":P,"denominator":D}

def point_count_prime(p,A,B):
    if (4*A**3+27*B**2)%p==0 or p<5:raise ValueError("nonsingular short Weierstrass only")
    roots=Counter(y*y%p for y in range(p))
    count=1+sum(roots[(x*x*x+A*x+B)%p]for x in range(p))
    # Independent Euler's criterion character count.
    c=0
    for x in range(p):
        z=(x*x*x+A*x+B)%p
        c+=0 if z==0 else 1 if pow(z,(p-1)//2,p)==1 else -1
    oracle=p+1+c
    if oracle!=count:raise RuntimeError("point count discrepancy")
    return count

def points_extension(Field,p,m,A,B):
    """Count in the pinned extension-field implementation with explicit square histogram."""
    if p**m>343 or m not in (2,3):raise ValueError("small extension only")
    if (4*A**3+27*B**2)%p==0 or p<5:raise ValueError("singular")
    for coeff in product(range(p),repeat=m):
        try:F=Field(p,coeff+(1,));break
        except ValueError:continue
    else:raise RuntimeError("no field representation")
    vals=list(product(range(p),repeat=m));roots=Counter(F.mul(y,y)for y in vals)
    scalar=lambda x:(x%p,)+(0,)*(m-1)
    z=[F.add(F.add(F.power(x,3),F.mul(scalar(A),x)),scalar(B))for x in vals]
    count=1+sum(roots[v]for v in z)
    cyc=0
    for v in z:
        if v==F.zero:continue
        cyc+=1 if F.power(v,(p**m-1)//2)==scalar(1)else -1
    if count!=p**m+1+cyc:raise RuntimeError("extension count disagreement")
    return count

def trace_power(a,q,m):
    x,y=2,a
    for j in range(2,m+1):x,y=y,a*y-q*x
    return y if m else x

def catalan(r):return math.comb(2*r,r)//(r+1)
def st_constant_term(r):
    # Weyl-integration constant term of (z+z^-1)^(2r)(2-z²-z^-2)/2.
    return math.comb(2*r,r)-(math.comb(2*r,r-1)if r else 0)

def log_euler_tail(rank,P,sigma):
    """Exact majorant for omitted normalized Euler logarithms.

    For any local eigenvalues of modulus <=1 and fixed rank bound, sum over
    omitted primes p>P and m>=1 of rank*p^(-m*sigma)/m is bounded by the
    all-integers integral tail. This is conditional on the global local bound
    for arbitrary L-data. For zeta rank=1 it is unconditional on Re(s)>=sigma.
    """
    if any(type(x)is not int for x in (rank,P,sigma))or not 1<=rank<=64 or not 2<=P<=1024 or not 2<=sigma<=8:
        raise ValueError("integer half-plane tail budget")
    return Fraction(rank,1)*Fraction(1,(sigma-1)*P**(sigma-1))/(1-Fraction(1,(P+1)**sigma))

def zeta_real_interval(P,sigma,N=512):
    """Rational real-point upper/lower bounds by two independent expansions."""
    if type(N)is not int or not P<=N<=4096:raise ValueError("Dirichlet series budget")
    t=log_euler_tail(1,P,sigma)
    if t>=1:raise ValueError("tail bound too large")
    partial=Fraction(1)
    for p in primes(P):partial/=1-Fraction(1,p**sigma)
    # e^t <= (1-t)^(-1) for 0<=t<1, from positive power-series coefficients.
    elo=partial;ehi=partial/(1-t)
    d=sum((Fraction(1,n**sigma)for n in range(1,N+1)),Fraction(0))
    dlo=d+Fraction(1,(sigma-1)*(N+1)**(sigma-1))
    dhi=d+Fraction(1,(sigma-1)*N**(sigma-1))
    if max(elo,dlo)>min(ehi,dhi):raise RuntimeError("Euler/Dirichlet intervals disagree")
    return {"prime_cutoff":P,"sigma":sigma,"n_cutoff":N,"omitted_log_upper_bound":t,"Euler_lower":elo,"Euler_upper":ehi,
            "Dirichlet_lower":dlo,"Dirichlet_upper":dhi,"intervals_intersect":True,
            "scope":"zeta real integer points in absolute convergence half-plane; no critical strip theorem"}

def selberg_parameter(a,b):
    """lambda=1/4 - nu² for nu=a+ib in weight-zero rank two diagnostic."""
    a,b=Fraction(a),Fraction(b)
    re=Fraction(1,4)-a*a+b*b;im=-2*a*b
    return {"nu_real":a,"nu_imag":b,"lambda_real":re,"lambda_imag":im,
        "tempered_spherical_parameter":a==0,"quarter_boundary":a==b==0,
        "real_laplacian_at_least_quarter":im==0 and re>=Fraction(1,4)}

def run_study(repos):
    out=patharg(repos,"study_output");out.mkdir(parents=True,exist_ok=True)
    loop=patharg(repos,"loop");challenge=patharg(repos,"challenge")
    target=declaration_map(challenge);mods,sources=bridge_modules(loop)
    MR=mods["modular_realization"];AR=mods["artin_gl2"];FT=mods["functorial_transfer"];F=mods["extension_fields"].Field
    allps=primes(1021)
    # Exact new higher rank Hecke trace certificates on actual implementation,
    # including nontrivial charpolys degree 2–6 and independent Sturm checks.
    weights=(12,16,18,20,22,24,28,30,36,48,60,72);places=(5,7,11,13,17,19,23,29,31)
    hecke=[]
    tau0=delta_product(512);tau1=delta_differential(512)
    if tau0!=tau1:raise RuntimeError("independent Delta implementations disagree")
    for k in weights:
        for p in places:
            T=MR.hecke_matrix(k,p)
            if not T.rows:continue
            c=tuple(T.charpoly(X).all_coeffs());r=hermite_bound(c,4*p**(k-1))
            if not r["passed"]:raise RuntimeError("known holomorphic bound diagnostic failed")
            R=MR.realization(k,p)
            # Frobenius companion exact characteristic polynomial equals
            # t^d P(t+q/t), with P the trace polynomial.
            w=p**(k-1);m=T.rows
            expected=sp.Poly(sp.expand(sum(z*X**i*(X**2+w)**(m-i)for i,z in enumerate(c))),X)
            actual=sp.Poly(R.charpoly(X).as_expr(),X)
            if actual!=expected:raise RuntimeError("Frobenius characteristic identity")
            if k==12 and (T[0,0]!=tau0[p]):raise RuntimeError("Delta/Hecke cross-check")
            hecke.append({"weight":k,"prime":p,"trace_degree":m,"trace_polynomial":c,"certificate":r,
                          "frobenius_polynomial":actual.all_coeffs(),"independent_frobenius_identity":True})
    delta_bounds=0;prime_power_checks=0;coprime_checks=0
    dp=[p for p in allps if p<=512]
    for p in dp:
        if not pure2(tau0[p],p**11):raise RuntimeError("Delta coefficient bound")
        delta_bounds+=1
        n=p*p
        while n<=512:
            if tau0[n]!=tau0[p]*tau0[n//p]-p**11*tau0[n//(p*p)]:raise RuntimeError("prime power relation")
            prime_power_checks+=1;n*=p
    for a in range(1,33):
        for b in range(1,513//a):
            if a*b<=512 and math.gcd(a,b)==1:
                if tau0[a*b]!=tau0[a]*tau0[b]:raise RuntimeError("Hecke multiplicativity")
                coprime_checks+=1
    # Negative controls for spectrum criterion: complex trace root and outside bound.
    spectrum_controls=[]
    for c,B,wanted in [((1,-3),4,False),((1,0,1),4,False),((1,-2),4,True),((1,-4,4),4,True),((1,-5,6),4,False),((1,0,-4),4,True)]:
        got=hermite_bound(c,B);spectrum_controls.append({"input":c,"expected":wanted,"observed":got["passed"],"passed":got["passed"]==wanted})
    # Two actual independent point-count paths; elliptic Frobenius and moment tests.
    curves=(("nonCM_candidate",-1,1),("CM_j1728",-1,0))
    point_rows=[];trace_by={};moments=[];point_extensions=[]
    for name,A,B in curves:
        ts=[]
        for p in allps:
            if p<5 or (4*A**3+27*B**2)%p==0:continue
            n=point_count_prime(p,A,B);a=p+1-n
            if not pure2(a,p):raise RuntimeError("Hasse diagnostic")
            z=zeta_elliptic(a,p)
            if not(z["critical_radius_certified"]and z["functional_equation"]and z["uncancelled_poles"]):raise RuntimeError("genus-one zeta")
            point_rows.append({"curve":name,"prime":p,"count":n,"trace":a,"zeta":z});trace_by[name,p]=a;ts.append((p,a))
        for r in range(1,5):
            expectation=catalan(r)
            if st_constant_term(r)!=expectation or expectation!=math.comb(2*r,r)-math.comb(2*r,r-1):raise RuntimeError("SU2 moment identity")
            sample=sum((Fraction(a**(2*r),p**r)for p,a in ts),Fraction(0))/len(ts)
            moments.append({"curve":name,"even_power":2*r,"sample_moment":sample,"SU2_Haar_moment":expectation,"difference":sample-expectation,
                            "scope":"finite empirical comparison; not equidistribution proof"})
        if name=="CM_j1728":
            if any(a for p,a in ts if p%4==3):raise RuntimeError("CM inert trace")
        for p,m in ((5,2),(5,3),(7,2),(7,3),(11,2),(13,2),(17,2)):
            if (name,p)not in trace_by:continue
            q=p**m;n=points_extension(F,p,m,A,B);a=trace_by[name,p]
            predicted=q+1-trace_power(a,p,m)
            if n!=predicted or not pure2(q+1-n,q):raise RuntimeError("extension zeta trace")
            point_extensions.append({"curve":name,"p":p,"degree":m,"q":q,"count":n,"recurrence_count":predicted,"pass":True})
    # Function equation alone is not RH: reciprocal polynomial with real roots
    # 1 and 1/q preserves the functional equation but fails critical radius.
    bad_zeta=zeta_elliptic(6,5)
    zeta_control=bool(bad_zeta["functional_equation"]and not bad_zeta["critical_radius_certified"])
    # Local rank-two Rankin–Selberg/dual/twist tests on actual elliptic and Delta traces.
    pairs=[];tensor_controls=[];powers=[];isobaric=[]
    for p in places:
        if ("nonCM_candidate",p)not in trace_by or ("CM_j1728",p)not in trace_by:continue
        data=((trace_by["nonCM_candidate",p],p),(trace_by["CM_j1728",p],p),(tau0[p],p**11))
        for i,j in product(range(3),repeat=2):
            a,d0=data[i];b,e=data[j];z=tensor_factor(a,d0,b,e)
            K=sp.kronecker_product(companion(a,d0),companion(b,e))
            oracle=det_factor(K);newton=tensor_newton(a,d0,b,e)
            if z!=oracle or z!=newton:raise RuntimeError("pair factor discrepancy")
            dual=det_factor(K.inv());indual=tensor_factor(sp.Rational(a,d0),sp.Rational(1,d0),sp.Rational(b,e),sp.Rational(1,e))
            if dual!=indual:raise RuntimeError("pair dual discrepancy")
            for x,y in ((-2,1),(0,0),(1,2)):
                pscale=sp.Rational(p)**(-x);qscale=sp.Rational(p)**(-y)
                d1=tensor_factor(a*pscale,d0*pscale**2,b*qscale,e*qscale**2)
                if d1!=shift_factor(z,p,x+y):raise RuntimeError("source central exponent shift")
            pairs.append({"prime":p,"types":[i,j],"pair_factor":z,"dual_factor":dual,"three_exact_methods":True,"source_exponent_shift_checks":3})
            tam=list(z);tam[2]+=1;tensor_controls.append(tuple(tam)!=oracle and tuple(tam)!=newton)
        # Reuse actual pinned transfer engine: symmetric and exterior powers,
        # independently checked from original unramified factor power sums.
        for a,q in data:
            L=mods["quadratic_correspondence"].Local(p,companion(a,q),sp.eye(2),sp.zeros(2))
            direct=local2(a,q)
            for degree,kind in ((2,"symmetric"),(3,"symmetric"),(2,"exterior")):
                c=FT.transfer(L,degree,kind).polynomial();v=FT.unramified_polynomial(direct,degree,kind)
                if tuple(c)!=tuple(v):raise RuntimeError("functorial local factor")
                powers.append({"prime":p,"degree":degree,"kind":kind,"factor":tuple(c),"independent_newton":True})
        # Tensor product distributes over direct sums and local factor product.
        A0,A1=(companion(*data[i])for i in (0,1));B0=companion(*data[2])
        c=det_factor(sp.kronecker_product(sp.diag(A0,A1),B0))
        v=poly_mul(det_factor(sp.kronecker_product(A0,B0)),det_factor(sp.kronecker_product(A1,B0)))
        if c!=v:raise RuntimeError("isobaric formal product")
        isobaric.append({"prime":p,"degree":len(c)-1,"factor":c,"block_sum_tensor_identity":True})
    # Exact formal rational order algebra incl cancellation. NOT analytic continuation.
    n1=(1,-3,2);d1=(1,-1);n2=(1,-1);d2=(1,-2)
    a=factor_orders(n1,d1);b=factor_orders(n2,d2)
    combined=Counter(a);combined.update(b);combined={k:v for k,v in combined.items()if v}
    ord_check=combined==factor_orders(poly_mul(n1,n2),poly_mul(d1,d2))
    if not ord_check or factor_orders((1,-1),(1,-1)):raise RuntimeError("order arithmetic")
    # Unconditional exact zeta real-point interval checks and conditional local
    # logarithm tails in absolute convergence half-plane (not critical-line RH).
    zeta_intervals=[zeta_real_interval(P,sigma)for sigma in (2,3,4,5)for P in (13,31,97,257)]
    tails=[{"rank":rank,"P":P,"sigma":sigma,"log_tail_bound":log_euler_tail(rank,P,sigma),
            "conditional_on_all_unseen_normalized_local_roots_unit_bounded":rank!=1,
            "rank_one_example":"Riemann zeta only"if rank==1 else "hypothetical bounded-rank normalized factors",
            "scope":"absolute convergence majorant, not analytic continuation"}
           for rank in (1,2,4,8)for P in (13,31,97,257)for sigma in (2,3,4,5)]
    # Archimedean spectral relation with exact Gaussian rational parameter;
    # rank n lower constant is an algebraic identity, not a spectral proof.
    spectral=[]
    for a in (Fraction(-1,2),Fraction(-1,4),Fraction(0),Fraction(1,4),Fraction(1,2)):
        for b in (Fraction(0),Fraction(1,3),Fraction(2)):
            s=selberg_parameter(a,b)
            # Independent symbolic differential relation y^s: -y² d² y^s/dy² = s(1-s)y^s.
            z=sp.Rational(1,2)+sp.Rational(a)+sp.I*sp.Rational(b)
            if sp.expand(z*(1-z))!=sp.Rational(s["lambda_real"])+sp.I*sp.Rational(s["lambda_imag"]):raise RuntimeError("spectral convention")
            spectral.append(s)
    thresholds=[]
    for n in range(1,17):
        rho=[Fraction(n-1-2*i,2)for i in range(n)]
        lo=sum((x*x for x in rho),Fraction(0))/2
        if lo!=Fraction(n**3-n,24):raise RuntimeError("rho half norm")
        thresholds.append({"rank":n,"real_rho_half_norm_squared":lo,"complex_fourfold":4*lo})
    # Exact finite S3 image, local Frobenius cycle type, normalized Hecke and
    # tame conductor diagnostics on existing holomorphic weight-one Artin
    # examples. These do not assert occurrence of the required Maass cusp form.
    group=[AR.standard_action(p)for p in itertools_permutations3()]
    if len({tuple(g)for g in group})!=6 or any(a*b not in group for a in group for b in group):raise RuntimeError("finite image closure")
    G=sum((g.T*g for g in group),sp.zeros(2))
    if not all(g.T*G*g==G for g in group)or G[0,0]<=0 or G.det()<=0:raise RuntimeError("invariant positive form")
    # Exact commutant dimension over characteristic zero.
    vars=sp.symbols("u:4");M=sp.Matrix(2,2,vars)
    equations=[v for g in group for v in M*g-g*M]
    commutant=sp.linear_eq_to_matrix(equations,vars)[0]
    if 4-commutant.rank()!=1:raise RuntimeError("irreducibility diagnostic")
    artin=[]
    for discr,cubic in AR.CUBICS.items():
        coeff=AR.theta_coefficients(discr,4096)
        for p in primes(257)+([discr]if discr>257 else []):
            l=AR.artin_local(cubic,p);a,b,c=cubic
            roots=sum((((r+a)*r+b)*r+c)%p==0 for r in range(p))
            c0=tuple(l.polynomial())
            expected=(1,-1)if p==discr else {0:(1,1,1),1:(1,0,-1),3:(1,-2,1)}[roots]
            if c0!=expected:raise RuntimeError("Artin Euler factor discrepancy")
            ap=coeff[p-1]
            if ap!=-c0[1]:raise RuntimeError("independent theta coefficient")
            if p*p<=4096:
                ap2=coeff[p*p-1]
                if ap2!=ap*ap-(c0[2]if len(c0)>2 else 0):raise RuntimeError("Artin prime-power theta coefficient")
            dim=len(c0)-1;cond=2-dim
            if cond!=(1 if p==discr else 0):raise RuntimeError("tame conductor dimension")
            artin.append({"conductor":discr,"prime":p,"local_factor":c0,"theta_prime_coefficient":ap,"tame_conductor_exponent":cond,
                          "prime_square_checked":p*p<=4096,"finite_image_case":True})
    # Eigenfunction y^(1/2) satisfies the lambda=1/4 differential equation
    # but is not cusp/automorphic: period integral across width N is N sqrt(y)>0.
    y=4;N=7;noncusp_integral=N*math.isqrt(y)
    quarter_control={"lambda":Fraction(1,4),"test_height":y,"width":N,"period_integral":noncusp_integral,
                     "cuspidal":False,"eigenvalue_alone_insufficient":noncusp_integral>0}
    # Sato-Tate local unit-circle spectra alone do not ensure equidistribution:
    # identity conjugacy classes all trace 2; second moment 4 != SU2 Haar 1.
    st_control={"local_unitary":True,"constant_trace":2,"second_moment":4,"SU2_second_moment":st_constant_term(1),
                "equidistribution_not_implied":4!=st_constant_term(1)}
    passed=bool(all(x["passed"]for x in spectrum_controls)and all(tensor_controls)and zeta_control and ord_check and quarter_control["eigenvalue_alone_insufficient"]and st_control["equidistribution_not_implied"])
    # Explicit theorem coverage: aliases inherit bounded studies, never proof.
    bounded={
        "ramanujan_selberg":(["hecke","delta","elliptic","spectral"],["all number fields/ranks and local Langlands correspondence","all cuspidal unitary reps tempered","actual spherical hyperbolic cusp spectrum and Haar/analytic theory"]),
        "riemann_hypothesis_standard_and_pairs":(["elliptic_zeta","pairs","isobaric","formal_orders","zeta_real_intervals","Euler_log_tail"],["global automorphic analytic continuation, functional equations and pole orders","ramified epsilon factors and general Rankin–Selberg factors","classical RiemannHypothesis and general automorphic GRH"]),
        "riemann_hypothesis_automorphic_and_sato_tate":(["powers","pairs","isobaric","moments"],["arbitrary Weil/L-group lifts and automorphic correspondence","global analytic functional equations and zero orders","general Sato–Tate laws and all-field equidistribution"]),
        "eigenvalue_one_quarter_implies_artin":(["spectral","artin","quarter_control"],["algebraicity for arbitrary Maass eigenforms at 1/4","adelic/classical dictionary, all-place Artin existence/converse and conductors","finite-image implication for arbitrary representations"]),
    }
    for n,(b,u) in bounded.items():
        target["Results."+n].update(status="BOUNDED_DIAGNOSTICS_ONLY",implemented_diagnostics=b,missing_full_general_proof=u)
    alias={
        "ramanujan":("ramanujan_selberg",),
        "grandRiemann":("riemann_hypothesis_standard_and_pairs","riemann_hypothesis_automorphic_and_sato_tate"),
        "eigenvalueOneQuarter":("eigenvalue_one_quarter_implies_artin","artin_type_implies_artin")}
    for n,deps in alias.items():
        diag=[];missing=[]
        for dep in deps:
            if dep in bounded:diag+=bounded[dep][0];missing+=bounded[dep][1]
            else:missing.append("additional Results."+dep+" general theorem remains unresolved; not silently discharged by finite-image examples")
        target["Results."+n].update(status="BOUNDED_ALIAS_DIAGNOSTICS_ONLY",alias_dependencies=["Results."+x for x in deps],
                                     implemented_diagnostics=sorted(set(diag)),missing_full_general_proof=missing)
    artifacts={}
    for name,obj in [("theorem-statements",target),("hecke-certificates",hecke),("delta-coefficients",tau0),
                     ("elliptic-counts",point_rows),("extension-counts",point_extensions),("sato-tate-moments",moments),
                     ("rankin-selberg-factors",pairs),("functorial-local-powers",powers),("zeta-real-intervals",zeta_intervals),("Euler-log-tail",tails),("isobaric-products",isobaric),
                     ("spectral-parameters",spectral),("rho-thresholds",thresholds),("artin-local-checks",artin)]:
        artifacts[name+".json"]=write(out,name+".json",obj)
    summary={"passed":passed,"scope":"Exact bounded local/finite-field and known-form diagnostics mapped to seven Results declarations; no full-general theorem proved, no analytic-continuation or global RH claim",
             "challenge_sha256":CHALLENGE_SHA,"sources":sources,"theorems":{k:{a:b for a,b in v.items()if a!="source_statement"}for k,v in target.items()},
             "counts":{"hecke_spectrum_certificates":len(hecke),"delta_coefficients_independent":512,"delta_prime_bounds":delta_bounds,
                       "delta_prime_power_relations":prime_power_checks,"delta_coprime_relations":coprime_checks,
                       "elliptic_prime_counts":len(point_rows),"elliptic_extension_counts":len(point_extensions),"rankin_selberg_local_pairs":len(pairs),
                       "rankin_selberg_exponent_shift_checks":3*len(pairs),"functorial_power_checks":len(powers),"isobaric_product_checks":len(isobaric),
                       "sato_tate_finite_moment_rows":len(moments),"zeta_real_integer_interval_checks":len(zeta_intervals),"Euler_log_tail_majorants":len(tails),"exact_spectral_parameter_cases":len(spectral),"rho_threshold_identity_cases":len(thresholds),
                       "artin_local_theta_checks":len(artin),"artin_prime_square_checks":sum(r["prime_square_checked"]for r in artin),"finite_group_elements":len(group)},
             "controls":{"spectrum":spectrum_controls,"tampered_pair_factors_rejected":sum(tensor_controls),"functional_equation_only_counterexample":zeta_control,
                         "formal_order_arithmetic":ord_check,"spherical_quarter_non_cusp":quarter_control,"unitary_not_equidistributed":st_control},
             "full_general_theorems_proved":0,"artifacts":artifacts}
    summary=typed(summary);write(out,"analytic-study.json",summary);return summary

def verify_study_result(result,repos):
    """Independent artifact commitment and exact selected-certificate replay."""
    out=patharg(repos,"study_output")
    if result.get("challenge_sha256")!=CHALLENGE_SHA or result.get("full_general_theorems_proved")!=0:raise ValueError("theorem scope")
    declarations=declaration_map(patharg(repos,"challenge"))
    if set(result["theorems"])!=set(declarations):raise ValueError("theorem coverage")
    for name,r in result["theorems"].items():
        if r["source_declaration_sha256"]!=declarations[name]["source_declaration_sha256"]or r["full_theorem_proved"] is not False:
            raise ValueError("theorem identity or promotion")
    facts={}
    for name,expected in result["artifacts"].items():
        if Path(name).name!=name or not name.endswith(".json"):raise ValueError("artifact path")
        raw=(out/name).read_bytes()
        if sha(raw)!=expected:raise ValueError("artifact commitment "+name)
        facts[name]=json.loads(raw)
    hecke=facts["hecke-certificates.json"];n=0
    for row in hecke:
        c=hermite_bound(row["trace_polynomial"],4*row["prime"]**(row["weight"]-1))
        if typed(c)!=row["certificate"] or c["passed"]is not True:raise ValueError("spectral certificate replay")
        n+=1
    ts={(r["curve"],r["prime"]):r["trace"]for r in facts["elliptic-counts.json"]}
    tau=facts["delta-coefficients.json"]
    pair_count=0
    for row in facts["rankin-selberg-factors.json"]:
        p=row["prime"];i,j=row["types"]
        data=((ts["nonCM_candidate",p],p),(ts["CM_j1728",p],p),(tau[p],p**11))
        a,d=data[i];b,e=data[j]
        if typed(tensor_newton(a,d,b,e))!=row["pair_factor"]or typed(det_factor(sp.kronecker_product(companion(a,d),companion(b,e))))!=row["pair_factor"]:
            raise ValueError("pair factor replay")
        pair_count+=1
    zeta_count=0
    for row in facts["zeta-real-intervals.json"]:
        if typed(zeta_real_interval(row["prime_cutoff"],row["sigma"],row["n_cutoff"]))!=row:raise ValueError("analytic interval replay")
        zeta_count+=1
    return {"passed":True,"artifact_hashes_verified":len(facts),"theorem_identities_verified":len(declarations),
            "spectral_certificates_replayed":n,"pair_factors_replayed":pair_count,"zeta_intervals_replayed":zeta_count,
            "scope":"Exact stored-artifact replay only; no global theorem proof"}

def itertools_permutations3():
    from itertools import permutations
    return tuple(permutations(range(3)))

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--challenge",type=Path,required=True);p.add_argument("--loop",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    res=run_study({"challenge":str(a.challenge),"loop":str(a.loop),"study_output":str(a.out)})
    print(json.dumps({k:v for k,v in res.items()if k!="theorems"},indent=2))
    if not res["passed"]:raise SystemExit(1)

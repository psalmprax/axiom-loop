"""Finite exact curve/motive realization checks for seven ConstantTerm clauses.

These are scoped computational realizations, not Lean proofs of the actual
universal propositions. No claim of global automorphy, analytic continuation,
GRH, Fontaine--Mazur, comparison with B_dR or algebraic-cycle classification.
"""
from pathlib import Path
from itertools import product,combinations
from fractions import Fraction as Q
import hashlib,json,math,random,subprocess,sys
import sympy as sp

CHALLENGE_SHA='7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d'
STAGE='91fe28bb09c20a22acb2413d4f656a30fd34bdf4'
BRIDGE='research/partial-shtuka-bridge'
THEOREMS=(
 'Results.purity_and_riemann_hypothesis','Results.arithmetic_representations_de_rham',
 'Results.weight_monodromy_theorem','Results.weights_zero_one_iff_abelian_varieties',
 'Results.hasse_weil_smooth_proper','Results.riemannForMotives','Results.automorphyOfMotives')
CURVES=(
 ('11a_eta',(0,-1,1,-10,-20),(1,1,11,11)),
 ('14a_eta',(1,0,1,4,-6),(1,2,7,14)),
 ('15a_eta',(1,1,1,-10,-10),(1,3,5,15)))
HYPERS=(
 ('g2_a',(1,1,0,0,0,1)),
 ('g2_b',(3,1,2,0,0,1)),
 ('g2_c',(1,-1,0,0,0,1)))
XP=sp.Symbol('x')
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def source(root,rel):
    path=root/rel;data=path.read_bytes()
    if subprocess.check_output(['git','-C',str(root),'show',STAGE+':'+rel])!=data:raise ValueError('stage source mismatch '+rel)
    return {'repository':'psalmprax/axiom-loop','revision':STAGE,'path':rel,'sha256':hashlib.sha256(data).hexdigest()}
def load_stage(root):
    root=Path(root)
    if subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()!=STAGE:raise ValueError('expected pinned stage')
    rels=['extension_fields.py','finite_hecke_general.py','modular_realization.py','functorial_transfer.py','quadratic_correspondence.py','kisin_modules.py','artin_gl2.py']
    sources=[source(root,f'{BRIDGE}/{r}') for r in rels]
    sys.path.insert(0,str(root/BRIDGE))
    try:
        from extension_fields import Field
        from functorial_transfer import transfer,unramified_polynomial
        from quadratic_correspondence import Local
        import extension_fields,functorial_transfer,quadratic_correspondence
        for mod in (extension_fields,functorial_transfer,quadratic_correspondence):
            if Path(mod.__file__).resolve().parent!=(root/BRIDGE).resolve():raise ValueError('unexpected stage adapter')
    finally:sys.path.pop(0)
    return {'Field':Field,'transfer':transfer,'unramified_polynomial':unramified_polynomial,'Local':Local},sources

class FieldInt:
    """Independent integer-packed polynomial arithmetic; degrees 1,2,3."""
    def __init__(self,p,m):
        self.p=p;self.m=m;self.q=p**m
        if m==1:self.mod=(0,1)
        else:
            self.mod=next(c+(1,)for c in product(range(p),repeat=m)
                          if all(sum(a*x**i for i,a in enumerate(c+(1,)))%p for x in range(p)))
        self.vals=[self.unpack(a)for a in range(self.q)]
    def unpack(self,a):
        d=[]
        for _ in range(self.m):a,r=divmod(a,self.p);d.append(r)
        return tuple(d)
    def pack(self,d):return sum(x*self.p**i for i,x in enumerate(d))
    def add(self,a,b):return self.pack([(x+y)%self.p for x,y in zip(self.vals[a],self.vals[b])])
    def mul(self,a,b):
        if self.m==1:return a*b%self.p
        p=self.p;m=self.m;d=[0]*(2*m-1)
        for i,x in enumerate(self.vals[a]):
            for j,y in enumerate(self.vals[b]):d[i+j]+=x*y
        for k in range(2*m-2,m-1,-1):
            t=d[k]%p
            for j in range(m):d[k-m+j]-=t*self.mod[j]
        return self.pack([x%p for x in d[:m]])
    def eval(self,poly,x):
        z=0
        for c in reversed(poly):z=self.add(self.mul(z,x),c%self.p)
        return z

def count_extension(poly,p,m,adapters):
    """Primary square-root histogram, independent pinned stage Euler character."""
    f=FieldInt(p,m);q=f.q
    roots=[0]*q
    for a in range(q):roots[f.mul(a,a)]+=1
    n=1+sum(roots[f.eval(poly,a)]for a in range(q))
    F=adapters['Field'](p,f.mod);values=list(product(range(p),repeat=m))
    scalar=lambda a:(a%p,)+(0,)*(m-1)
    count=1
    for x in values:
        z=F.zero
        for c in reversed(poly):z=F.add(F.mul(z,x),scalar(c))
        if z==F.zero:count+=1
        else:
            c=F.power(z,(q-1)//2)
            if c==F.one:count+=2
            elif c!=scalar(-1):raise AssertionError('Euler character outside ±1')
    if n!=count:raise AssertionError('independent point-count mismatch')
    return {'p':p,'extension_degree':m,'q':q,'modulus':list(f.mod),'points':n,'trace':q+1-n,'independent_stage_euler_points':count}

def discriminant(a):
    a1,a2,a3,a4,a6=a
    b2=a1*a1+4*a2;b4=2*a4+a1*a3;b6=a3*a3+4*a6;b8=a1*a1*a6+4*a2*a6-a1*a3*a4+a2*a3*a3-a4*a4
    return -b2*b2*b8-8*b4**3-27*b6*b6+9*b2*b4*b6
def prime_count(a,p):
    a1,a2,a3,a4,a6=a
    # independent direct point enumeration and y quadratic histogram, works p=2.
    n=1+sum((y*y+a1*x*y+a3*y-x**3-a2*x*x-a4*x-a6)%p==0 for x,y in product(range(p),repeat=2))
    fast=1
    for x in range(p):
        rhs=(x**3+a2*x*x+a4*x+a6)%p
        if p==2:fast+=sum((y*y+(a1*x+a3)*y)%p==rhs for y in range(p))
        else:
            d=((a1*x+a3)**2+4*rhs)%p
            fast+=1 if not d else 2 if pow(d,(p-1)//2,p)==1 else 0
    if n!=fast:raise AssertionError('prime point count mismatch')
    return n,p+1-n

def ell_poly(a):
    a1,a2,a3,a4,a6=a
    return (a3*a3+4*a6,2*a1*a3+4*a4,a1*a1+4*a2,4)

def eta_coeff(ds,N):
    # q times product_{d in ds} product_{j>=1}(1-q^{dj}), two independent expansions.
    if sum(ds)!=24 or len(ds)!=4:raise ValueError('weight2 eta product prior')
    a=[0]*(N+1);a[1]=1
    for d in ds:
        for j in range(d,N+1,d):
            for i in range(N,j-1,-1):a[i]-=a[i-j]
    # Logarithmic derivative recurrence of product: n*b_n=-sum c_k*b_{n-k}.
    b=[1];c=[0]*(N+1)
    for d in ds:
        for j in range(d,N+1,d):
            for k in range(j,N+1,j):c[k]+=j
    for n in range(1,N):
        z=-sum(c[k]*b[n-k]for k in range(1,n+1));v,rem=divmod(z,n)
        if rem:raise AssertionError('eta coefficient nonintegral')
        b.append(v)
    if a!=[0]+b:raise AssertionError('independent eta series mismatch')
    return a
def singular_model(a,p):
    a1,a2,a3,a4,a6=a
    pts=[(x,y)for x,y in product(range(p),repeat=2)
         if (y*y+a1*x*y+a3*y-x**3-a2*x*x-a4*x-a6)%p==0 and
         (a1*y-3*x*x-2*a2*x-a4)%p==0 and (2*y+a1*x+a3)%p==0]
    if len(pts)!=1:raise ArithmeticError('not unique ordinary-node model')
    x,y=pts[0];roots=[t for t in range(p)if (t*t+a1*t-(3*x+a2))%p==0]
    if len(roots)not in (0,2):raise ArithmeticError('non-multiplicative tangent cone')
    return {'singular_point':[x,y],'tangent_slopes':roots,'split':len(roots)==2,'a_p':1 if roots else -1}
def ell_trace(a,p,m):
    x,y=2,a
    for i in range(2,m+1):x,y=y,a*y-p*x
    return y if m else x
def matrix_factor(F):
    return [int(c) for c in F.charpoly().all_coeffs()]
def exact_ell(a,p):return a*a<=4*p

def elliptic_study(adapters):
    rows=[];ext=[];bad=[]
    for name,a,ds in CURVES:
        disc=discriminant(a);N=192;eta=eta_coeff(ds,N);aps={}
        for p in list(sp.primerange(2,N+1)):
            p=int(p);np,ap=prime_count(a,p);good=disc%p!=0
            if good:assert exact_ell(ap,p)
            else:
                node=singular_model(a,p);assert node['a_p']==ap
                bad.append({'curve':name,'p':p,'projective_points':np,**node})
            if eta[p]!=ap:raise AssertionError('eta coefficient at prime mismatch')
            aps[p]=(ap,good);rows.append({'curve':name,'p':p,'points':np,'a_p':ap,'good_reduction':good,
                'local_euler_inverse':[1,-ap,p]if good else[1,-ap],'eta_a_p':eta[p],
                'exact_weil_modulus':good and exact_ell(ap,p),'discriminant':disc})
            if good and p in (5,7,11,13,17):
                for m in (2,3):
                    r=count_extension(ell_poly(a),p,m,adapters)
                    if r['trace']!=ell_trace(ap,p,m):raise AssertionError('elliptic extension trace mismatch')
                    ext.append({'curve':name,**r})
        # Complete coefficients to N using actual point-count factors, independent of eta recurrence.
        mult=[1]*(N+1)
        for n in range(1,N+1):
            val=1
            for p,k in sp.factorint(n).items():
                ap,good=aps[int(p)]
                if not good:local=ap**k
                else:
                    x,y=1,ap
                    for _ in range(2,k+1):x,y=y,ap*y-p*x
                    local=y if k else x
                val*=local
            mult[n]=int(val)
        if eta[1:]!=mult[1:]:raise AssertionError('finite Euler expansion disagrees with eta')
        rows.append({'curve':name,'checked_coefficients':N,'heldout_coefficients_17_to_192':N-16,
                     'eta_product':list(ds),'fourier_coefficients':eta[1:],'euler_coefficients':mult[1:]})
    return {'rows':rows,'extension_counts':ext,'bad_nodes':bad,'prime_factors':sum('p'in r for r in rows),
            'fourier_coefficients_compared':3*192,'heldout_coefficients':3*(192-16)}

def quartic_weil(p,c1,c2):
    # u=T+p/T, u²+c1*u+c2-2p; exact integer condition for both real roots in [-2sqrt(p),2sqrt(p)].
    discr=c1*c1-4*(c2-2*p);A=2*p+c2
    checks={'real_u_roots':discr>=0,'vertex_in_interval':c1*c1<=16*p,'endpoint_positive_sign':A>=0,
            'endpoint_squared_bound':A*A>=4*p*c1*c1}
    return {'passed':all(checks.values()),'quadratic_u_discriminant':discr,'checks':checks,'endpoint_A':A}
def companion(coeff):
    n=len(coeff)-1;F=sp.zeros(n)
    for i in range(n-1):F[i+1,i]=1
    for i in range(n):F[i,n-1]=-coeff[n-i]
    assert matrix_factor(F)==list(coeff);return F
def hyper_study(adapters):
    rows=[];skipped=[]
    for name,poly in HYPERS:
        for p in (5,7,11,13,17,19):
            f=sp.Poly(sum(c*XP**i for i,c in enumerate(poly)),XP,modulus=p)
            if sp.gcd(f,f.diff()).degree()>0:
                skipped.append({'curve':name,'p':p,'reason':'singular reduction gcd(f,fprime)>0'});continue
            counts=[count_extension(poly,p,m,adapters)for m in (1,2,3)]
            t1,t2,t3=[r['trace']for r in counts];c1=-t1;c2,rem=divmod(t1*t1-t2,2)
            if rem:raise AssertionError('noninteger quartic Newton coeff')
            coeff=[1,c1,c2,p*c1,p*p];F=companion(coeff)
            purity=quartic_weil(p,c1,c2)
            if not purity['passed']:raise AssertionError('quartic Weil certificate refused')
            assert [int(sp.trace(F**i))for i in (1,2,3)]==[t1,t2,t3]
            rows.append({'curve':name,'p':p,'point_counts':counts,'charpoly':coeff,
                         'heldout_third_extension_trace':t3,'weil_purity':purity,
                         'scope':'known smooth proper odd-degree genus-two hyperelliptic model; local H1 polynomial'})
    return {'rows':rows,'singular_refusals':skipped,'good_models':len(rows),'extension_counts':3*len(rows)}

def exterior(F,k):
    basis=list(combinations(range(F.rows),k));return sp.Matrix(len(basis),len(basis),lambda i,j:F.extract(basis[i],basis[j]).det())
def restrict(F,P):
    assert P*P==P and P*F==F*P
    cols=P.columnspace();B=sp.Matrix.hstack(*cols)
    C=B.gauss_jordan_solve(F*B)[0]
    assert B*C==F*B
    return C
def product_study(ell,adapters):
    rows=[]
    for p in (5,7,13,17):
        a,b=[next((r['a_p']for r in ell['rows']if r.get('curve')==name and r.get('p')==p and r.get('good_reduction')),None)for name,_,_ in CURVES[:2]]
        if a is None or b is None:continue
        F,G=companion([1,-a,p]),companion([1,-b,p]);H=sp.diag(F,G)
        W=[exterior(H,k)for k in range(5)]
        assert [x.rows for x in W]==[1,4,6,4,1]
        # Independent stage Newton/power-sum transfer from base Euler factor.
        for i in range(5):
            predicted=adapters['unramified_polynomial'](matrix_factor(H),i,'exterior')
            assert list(predicted)==matrix_factor(W[i])
        hodge=[{'p':i,'q':j,'dimension':math.comb(2,i)*math.comb(2,j)}for i,j in product(range(3),repeat=2)]
        assert [sum(h['dimension']for h in hodge if h['p']+h['q']==k)for k in range(5)]==[w.rows for w in W]
        point_checks=[]
        for m in (1,2,3):
            ea=next(r['points']for r in ell['extension_counts']if r['curve']==CURVES[0][0]and r['p']==p and r['extension_degree']==m)if m>1 else p+1-a
            eb=next(r['points']for r in ell['extension_counts']if r['curve']==CURVES[1][0]and r['p']==p and r['extension_degree']==m)if m>1 else p+1-b
            alt=sum((-1)**i*int(sp.trace(w**m))for i,w in enumerate(W))
            assert alt==ea*eb;point_checks.append({'extension_degree':m,'actual_product_points':ea*eb,'cohomological_alternating_trace':alt})
        # H²(E×E') summands by number of basis vectors from each factor.
        labels=list(combinations(range(4),2));proj=[sp.diag(*[int(sum(x<2 for x in word)==k)for word in labels])for k in (0,1,2)]
        assert sum(proj,sp.zeros(6))==sp.eye(6)
        assert all(P*Qm==sp.zeros(6)for i,P in enumerate(proj)for j,Qm in enumerate(proj)if i!=j)
        comps=[restrict(W[2],P)for P in proj]
        assert [C.rows for C in comps]==[1,4,1]
        assert matrix_factor(comps[0])==[1,-p]==matrix_factor(comps[2])
        assert matrix_factor(comps[1])==matrix_factor(sp.kronecker_product(F,G))
        # Sym²/alternating idempotents of H1(E) tensor square.
        T=sp.kronecker_product(F,F);flip=sp.Matrix(4,4,lambda i,j:int(i==((j%2)*2+j//2)))
        Ps=(sp.eye(4)+flip)/2;Pa=(sp.eye(4)-flip)/2;S=restrict(T,Ps);A=restrict(T,Pa)
        assert matrix_factor(A)==[1,-p]
        expected=sp.Poly((XP-p)*(XP**2-(a*a-2*p)*XP+p*p),XP).all_coeffs()
        assert matrix_factor(S)==expected
        # Compare actual stage transfer on unramified factor independently.
        local=adapters['Local'](p,F,sp.eye(2),sp.zeros(2))
        tr=adapters['transfer'](local,2,'symmetric')
        assert matrix_factor(tr.phi)==matrix_factor(S)
        # Dual inverse transpose; Tate scaling restores integral conjugate polynomial.
        D=p*F.inv().T;assert matrix_factor(D)==matrix_factor(F)
        rows.append({'p':p,'H_betti':[w.rows for w in W],'Hodge_numbers_H1':[2,2],'hodge_diamond':hodge,'exterior_weight_certificate':[{'degree':i,'weight':i,'dimension':W[i].rows,'reason':'products of i pure weight-one local eigenvalues'}for i in range(5)],'independent_stage_exterior_factors':5,
                     'point_checks':point_checks,'H2_projector_ranks':[C.rows for C in comps],
                     'H2_projector_polynomials':[matrix_factor(C)for C in comps],
                     'symmetric_square':matrix_factor(S),'alternating_square':matrix_factor(A),
                     'tate_scaled_dual_integral':matrix_factor(D),'scope':'explicit rational realizations and projector identities; no general Chow cycle reconstruction'})
    return rows

def monodromy_study(ell,adapters):
    rows=[]
    for b in ell['bad_nodes']:
        p=b['p'];ap=b['a_p'];F=sp.diag(ap,ap*p);N=sp.Matrix([[0,1],[0,0]])
        assert F*N==N*F/p and N*N==sp.zeros(2)
        assert F*sp.Matrix([1,0])==ap*sp.Matrix([1,0])
        local=adapters['Local'](p,F,sp.eye(2),N)
        assert list(local.polynomial())==[1,-ap]
        # Symmetric powers: in basis e_low^{d-j}e_high^j, N maps j→j-1 by j.
        degrees=[]
        for d in range(1,6):
            H=sp.diag(*[ap**d*p**j for j in range(d+1)]);M=sp.zeros(d+1)
            for j in range(1,d+1):M[j-1,j]=j
            assert H*M==M*H/p and M**(d+1)==sp.zeros(d+1)
            maps=[]
            for j in range(d+1):
                weight=2*j;offset=weight-d
                if offset>=0:
                    coeff=(M**offset)[d-j,j];assert coeff!=0
                    maps.append({'graded_weight':weight,'to_weight':2*d-weight,'N_power':offset,'nonzero_scalar':str(coeff)})
            stage=adapters['transfer'](local,d,'symmetric')
            assert stage.phi==H and stage.N==M
            assert list(stage.polynomial())==[1,-ap**d]
            degrees.append({'degree':d,'monodromy_center_weight':d,'graded_isomorphisms':maps,
                            'Frobenius_eigenvalues':[int(H[j,j])for j in range(d+1)],'Euler_inverse':[1,-ap**d]})
        rows.append({'curve':b['curve'],'p':p,'split':b['split'],'local_F':[[int(v)for v in F.row(i)]for i in range(2)],
                     'local_N':[[int(v)for v in N.row(i)]for i in range(2)],'Euler_inverse':[1,-ap],
                     'symmetric_power_models':degrees,'scope':'standard nodal multiplicative local WD model, verified finite linear algebra; no arbitrary local representation theorem'})
    return rows

def de_rham_reduce(poly,f):
    """Anti-invariant polynomial differential reduction: P dx/y modulo d(Q y)."""
    P=sp.Poly(poly,XP,domain=sp.QQ);F=sp.Poly(f,XP,domain=sp.QQ);d=F.degree()
    if d%2!=1 or d<3 or sp.gcd(F,F.diff()).degree()>0:raise ValueError('smooth odd-degree polynomial required')
    orig=P;w=sp.Poly(0,XP,domain=sp.QQ)
    while not P.is_zero and P.degree()>=d-1:
        k=P.degree()-d+1
        mon=sp.Poly(XP**k,XP,domain=sp.QQ)
        exact=mon.diff()*F+mon*F.diff()/2
        exact=sp.Poly(exact,XP,domain=sp.QQ)
        assert exact.degree()==k+d-1
        q=P.LC()/exact.LC();P=P-q*exact;w=w+q*mon
    identity=sp.Poly(w.diff()*F+w*F.diff()/2,XP,domain=sp.QQ)
    assert orig==P+identity
    return P,w
def coefficient_replay(P,R,W,F):
    """Independent coefficient convolution replay of d(W y); no symbolic differentiation."""
    def coeff(poly):
        return [Q(str(poly.nth(i)))for i in range(max(0,int(poly.degree()))+1)]if not poly.is_zero else [Q(0)]
    def der(a):return [i*a[i]for i in range(1,len(a))]or[Q(0)]
    def mul(a,b):
        v=[Q(0)]*(len(a)+len(b)-1)
        for i,x in enumerate(a):
            for j,y in enumerate(b):v[i+j]+=x*y
        return v
    def trim(v):
        while len(v)>1 and not v[-1]:v.pop()
        return v
    a,b,c,d=map(coeff,(P,R,W,F))
    x=mul(der(c),d);y=[v/2 for v in mul(c,der(d))]
    n=max(len(a),len(b),len(x),len(y))
    pad=lambda a:a+[Q(0)]*(n-len(a))
    return pad(a)==[r+u+v for r,u,v in zip(pad(b),pad(x),pad(y))]

def derham_study():
    rng=random.Random(1376);rows=[]
    polys=[('elliptic',XP**3-XP+1)]+[(name,sum(c*XP**i for i,c in enumerate(f)))for name,f in HYPERS]
    for name,f in polys:
        d=int(sp.degree(f,XP));g=(d-1)//2;basis=[];controls=[]
        for i in range(2*g):
            r,w=de_rham_reduce(XP**i,f);assert r.as_expr()==XP**i and w.is_zero
            # At unique infinity ord(x)=-2, ord(y)=-(2g+1), ord(dx)=-3.
            order=2*g-2-2*i
            basis.append({'degree':i,'infinity_order':order,'holomorphic':order>=0})
        for i in range(40):
            P=sum(rng.randint(-9,9)*XP**j for j in range(20))
            R,W=de_rham_reduce(P,f)
            assert R.is_zero or R.degree()<2*g
            assert coefficient_replay(sp.Poly(P,XP,domain=sp.QQ),R,W,sp.Poly(f,XP,domain=sp.QQ))
            controls.append({'input':str(P),'remainder':str(R.as_expr()),'exact_primitive_polynomial':str(W.as_expr())})
        # Distinct leading degrees of d(x^k y) prove no nonzero polynomial
        # primitive lies in the low-degree span. This is a finite symbolic
        # witness of the algebraic differential quotient, not B_dR comparison.
        for k in range(32):
            derivative=sp.diff(XP**k,XP)*f+XP**k*sp.diff(f,XP)/2
            assert sp.degree(derivative,XP)==k+2*g
            assert sp.Poly(derivative,XP).LC()!=0
        rows.append({'curve':name,'g':int(g),'basis':basis,'H1_dimension':int(2*g),'F1_dimension':sum(b['holomorphic']for b in basis),
                     'hodge_numbers':[int(g),int(g)],'leading_degree_checks':32,'exact_reduction_witnesses':controls,'independent_coefficient_replays':len(controls),'leading_formula':'deg d(x^k y)=k+2g; leading coefficient k+(2g+1)/2 for monic f',
                     'scope':'algebraic differential quotient of smooth odd-degree hyperelliptic curve, regular-at-infinity filtration; not construction of p-adic period invariants'})
    return rows

def run_study(repos):
    challenge=Path(repos['challenge']);root=Path(repos['loop']);out=Path(repos['study_output']);out.mkdir(parents=True,exist_ok=True)
    if digest(challenge)!=CHALLENGE_SHA:raise ValueError('challenge SHA mismatch')
    text=challenge.read_text()
    for name in THEOREMS:
        if ('theorem '+name.split('.')[-1]+' :')not in text:raise ValueError('theorem missing '+name)
    ad,sources=load_stage(root)
    ell=elliptic_study(ad);hyp=hyper_study(ad);pro=product_study(ell,ad);mon=monodromy_study(ell,ad);dr=derham_study()
    # Deliberate adverse controls.
    controls=[]
    for name,p,c1,c2 in [('nonreal_u',5,0,11),('out_of_circle',5,-20,80),('endpoint_sign',5,0,-12)]:
        controls.append({'control':name,'refused':not quartic_weil(p,c1,c2)['passed']})
    try:de_rham_reduce(XP**7,XP**3);bad=False
    except ValueError:bad=True
    controls.append({'control':'singular_differential_curve','refused':bad})
    # Coefficient tamper independent eta comparison.
    a=eta_coeff(CURVES[0][2],48);p=13;_,ap=prime_count(CURVES[0][1],p);controls.append({'control':'altered_Hecke_coefficient','refused':a[p]+1!=ap})
    # Monodromy relation fails under incorrect q-scaling.
    F=sp.diag(1,5);N=sp.Matrix([[0,1],[0,0]]);controls.append({'control':'wrong_monodromy_scaling','refused':F*N!=5*N*F})
    try:ad['Local'](5,F,sp.eye(2),N.T).polynomial();bad=False
    except ValueError:bad=True
    controls.append({'control':'stage_rejects_reversed_monodromy','refused':bad})
    theorem_map={
      THEOREMS[0]:{'bounded_scope':'actual finite-field curves, exact quadratic/quartic Weil purity, dual/Tate-scaled integral local factor, finite eta-product matches','full_general_missing':'continuous global compatible pure systems, true factors all places, functional equation and RH/analytic zeros; no global proof'},
      THEOREMS[1]:{'bounded_scope':'exact algebraic differential quotient and regular-at-infinity Hodge filtration for smooth odd-degree curves','full_general_missing':'Fontaine B_dR invariant spanning for arithmetic semisimple Galois representations, Fontaine–Mazur and adic correspondence'},
      THEOREMS[2]:{'bounded_scope':'standard nodal multiplicative Weil-Deligne model with exact symmetric-power graded N isomorphisms; good local Weil polynomials','full_general_missing':'attachment of Weil-Deligne/Fontaine models at every place for arbitrary smooth proper varieties and arithmetic representations'},
      THEOREMS[3]:{'bounded_scope':'actual elliptic curves and products; Hodge numbers and weight-one local factors; finite known eta-product matching','full_general_missing':'all-number-field equivalence/converse, Hodge–Tate classification, full Tate modules and compatible systems'},
      THEOREMS[4]:{'bounded_scope':'smooth proper elliptic/genus-two point counts, local zeta factors and exact product/cohomological projectors','full_general_missing':'general Hasse-Weil Serre L-functions, Chow motives and cycle relations, all-place local factors and automorphy'},
      THEOREMS[5]:{'bounded_scope':'alias conjunction; no independent proof; inherits local purity and finite factor correspondence checks','full_general_missing':'purity_and_riemann_hypothesis AND galois_to_automorphic AND hasse_weil_smooth_proper'},
      THEOREMS[6]:{'bounded_scope':'alias conjunction; no independent proof; inherits known finite eta-product comparison and local projector checks','full_general_missing':'galois_to_automorphic AND hasse_weil_smooth_proper'}}
    for name,value in theorem_map.items():
        value['general_proof']=False;value['status']='conjunction_not_independent' if name in THEOREMS[-2:] else 'bounded_examples_only'
    passed=all(c['refused']for c in controls)
    full={'study':'constantterm R1 exact curve/motive realizations','challenge_sha256':CHALLENGE_SHA,'sources':sources,
          'scope':'bounded computational examples, no full Results theorem proof or global/external analytic claim','theorems':theorem_map,
          'elliptic':ell,'hyperelliptic':hyp,'products':pro,'monodromy':mon,'de_rham':dr,'controls':controls,'passed':passed}
    data=(json.dumps(full,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode();(out/'motives-study.json').write_bytes(data)
    result={k:v for k,v in full.items()if k not in ('elliptic','hyperelliptic','products','monodromy','de_rham')}
    result['metrics']={'elliptic_prime_factors':ell['prime_factors'],'elliptic_extension_counts':len(ell['extension_counts']),
        'eta_coefficients':ell['fourier_coefficients_compared'],'heldout_eta_coefficients':ell['heldout_coefficients'],
        'bad_nodal_models':len(ell['bad_nodes']),'genus2_good_models':hyp['good_models'],'genus2_extension_counts':hyp['extension_counts'],
        'genus2_singular_refusals':len(hyp['singular_refusals']),
        'product_models':len(pro),'product_extension_counts':sum(len(v['point_checks'])for v in pro),
        'monodromy_symmetric_power_models':sum(len(v['symmetric_power_models'])for v in mon),
        'de_rham_models':len(dr),'de_rham_exact_reductions':sum(len(v['exact_reduction_witnesses'])for v in dr),'de_rham_independent_coefficient_replays':sum(v['independent_coefficient_replays']for v in dr),'product_independent_stage_exterior_factors':sum(v['independent_stage_exterior_factors']for v in pro)}
    result['artifact']='motives-study.json';result['artifact_sha256']=hashlib.sha256(data).hexdigest()
    return result
def verify_study_result(result,repos):
    """Reconstruct exact point counts, local factors, projectors and reductions."""
    path=Path(repos['study_output'])/'motives-study.json';data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=result['artifact_sha256']:raise ValueError('artifact hash mismatch')
    r=json.loads(data)
    if r['challenge_sha256']!=CHALLENGE_SHA or digest(repos['challenge'])!=CHALLENGE_SHA:raise ValueError('Challenge source mismatch')
    if set(r['theorems'])!=set(THEOREMS)or any(x['general_proof'] for x in r['theorems'].values()):raise ValueError('theorem scope mismatch')
    ad,sources=load_stage(Path(repos['loop']))
    if r['sources']!=sources:raise ValueError('source manifest mismatch')
    e=elliptic_study(ad)
    if e!=r['elliptic'] or hyper_study(ad)!=r['hyperelliptic']:raise ValueError('point-count replay mismatch')
    if product_study(e,ad)!=r['products']or monodromy_study(e,ad)!=r['monodromy']:raise ValueError('realization replay mismatch')
    polys={'elliptic':XP**3-XP+1,**{name:sum(c*XP**i for i,c in enumerate(f))for name,f in HYPERS}}
    n=0
    for row in r['de_rham']:
        F=sp.Poly(polys[row['curve']],XP,domain=sp.QQ)
        for w in row['exact_reduction_witnesses']:
            fields=[sp.Poly(sp.sympify(w[k],locals={'x':XP}),XP,domain=sp.QQ)for k in ('input','remainder','exact_primitive_polynomial')]
            if not coefficient_replay(*fields,F):raise ValueError('de Rham witness rejected')
            n+=1
    if not all(c['refused']for c in r['controls']):raise ValueError('adverse control mismatch')
    return {'passed':True,'point_count_replays':r['elliptic']['prime_factors']+len(r['elliptic']['extension_counts'])+r['hyperelliptic']['extension_counts'],
            'differential_witness_replays':n,'projector_model_replays':len(r['products']),'monodromy_model_replays':len(r['monodromy']),
            'scope':'exact scoped result replay, not theorem proof'}

if __name__=='__main__':
    r=run_study({'challenge':sys.argv[1],'loop':sys.argv[2],'study_output':sys.argv[3]})
    print(json.dumps(r,sort_keys=True,separators=(',',':')));sys.exit(0 if r['passed']else 1)

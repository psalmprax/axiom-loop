"""Independent exact certificate checker. Intentionally imports NO producer,
RREF solver, tensor optimizer, NumPy or SymPy. All checks use literal scalar
sums and matrix products over Fractions or modular integers."""
import hashlib,json
from fractions import Fraction
from itertools import product
from math import isqrt,prod

class Rejected(ValueError):pass

def require(cond,msg):
    if not cond:raise Rejected(msg)

def exact_keys(obj,keys):
    require(type(obj) is dict and set(obj)==set(keys),"unexpected schema fields")

def field(tag):
    if tag=={"kind":"Q"}:return 0
    exact_keys(tag,["kind","p"])
    p=tag["p"]
    require(tag["kind"]=="Fp" and type(p) is int and 2<=p<=2147483647,"unsupported prime field")
    require(all(p%i for i in range(2,isqrt(p)+1)),"characteristic must be prime")
    return p

def normalize(x,p):
    return x%p if p else x

def parse_scalar(x,p):
    if p:
        require(type(x) is int and 0<=x<p,"noncanonical finite-field coefficient")
        return x
    require(type(x) is str and len(x)<=10000,"noncanonical rational coefficient")
    try:v=Fraction(x)
    except (ValueError,ZeroDivisionError,OverflowError):raise Rejected("invalid rational")
    require(str(v)==x,"noncanonical rational encoding")
    return v

def idxs(shape):
    return product(*(range(v) for v in shape))

def order_valid(order,n):
    return type(order) is list and all(type(i) is int for i in order) and sorted(order)==list(range(n))

def parse_object(o):
    exact_keys(o,["field","kind","shape","order","data"])
    p=field(o["field"]);shape=o["shape"]
    require(type(shape) is list and len(shape) in (2,3) and all(type(v) is int and 0<=v<=128 for v in shape) and prod(shape)<=32768,"unsupported map shape")
    require(o["kind"]==("linear" if len(shape)==2 else "bilinear"),"map type mismatch")
    order=o["order"]
    require(order_valid(order,len(shape)),"invalid vectorization order")
    raw=o["data"]
    require(type(raw) is list and len(raw)==prod(shape),"data length mismatch")
    # Independent stride computation (not producer's product/order algorithm).
    d={}
    for i in idxs(shape):
        pos=0
        for axis in order:pos=pos*shape[axis]+i[axis]
        d[i]=parse_scalar(raw[pos],p)
    return p,tuple(shape),d

def mat(o,p,shape=None):
    q,s,d=parse_object(o)
    require(q==p and len(s)==2,"matrix field/type mismatch")
    require(shape is None or s==tuple(shape),"matrix shape mismatch")
    return s,d

def dot(xs,p):
    return normalize(sum(xs),p)

def mprod(A,B,p):
    (r,k),a=A;(kk,c),b=B
    require(k==kk,"matrix product shape mismatch")
    return (r,c),{(i,j):dot((a[i,t]*b[t,j] for t in range(k)),p) for i in range(r) for j in range(c)}

def identity(A):
    s,a=A;require(s[0]==s[1],"identity must be square")
    return all(a[i,j]==int(i==j) for i in range(s[0]) for j in range(s[1]))

def flatten_ref(s,d,axis):
    other=[i for i in range(len(s)) if i!=axis]
    n=prod(s[j] for j in other);m=s[axis];a={}
    for key,v in d.items():
        col=0
        for j in other:col=col*s[j]+key[j]
        a[key[axis],col]=v
    return (m,n),a

def rank_proof(M,w,p):
    exact_keys(w,["rank","rows","cols","minor_inverse"])
    (m,n),a=M;r=w["rank"];rows=w["rows"];cols=w["cols"]
    require(type(r) is int and 0<=r<=min(m,n),"invalid rank")
    def indices(x,N):return type(x) is list and len(x)==r and all(type(i) is int and 0<=i<N for i in x) and len(set(x))==r
    require(indices(rows,m) and indices(cols,n),"rank minor indices invalid")
    W=((r,r),{(i,j):a[rows[i],cols[j]] for i in range(r) for j in range(r)})
    inv=mat(w["minor_inverse"],p,(r,r))
    require(identity(mprod(W,inv,p)) and identity(mprod(inv,W,p)),"rank minor inverse invalid")
    left=((m,r),{(i,j):a[i,cols[j]] for i in range(m) for j in range(r)})
    right=((r,n),{(i,j):a[rows[i],j] for i in range(r) for j in range(n)})
    require(mprod(mprod(left,inv,p),right,p)==M,"rank upper factorization failed")
    return r

def cert_ranks(o,w):
    p,s,d=parse_object(o)
    require(type(w) is list and len(w)==len(s),"rank certificates missing")
    return [rank_proof(flatten_ref(s,d,i),w[i],p) for i in range(len(s))]

def bind(source,request):
    return hashlib.sha256(json.dumps({"source":source,"request":request},sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def basis_check(source,target,request,w,p):
    s,d=source;t,e=target
    require(s==t,"basis change changed dimensions")
    exact_keys(w,["output_inverse","input_inverses"])
    V=mat(request["output_basis"],p,(s[0],s[0]))
    Vi=mat(w["output_inverse"],p,(s[0],s[0]))
    require(identity(mprod(V,Vi,p)) and identity(mprod(Vi,V,p)),"output basis is singular or inverse false")
    require(type(request["input_bases"]) is list and len(request["input_bases"])==len(s)-1,"input basis count")
    require(type(w["input_inverses"]) is list and len(w["input_inverses"])==len(s)-1,"input inverse count")
    Bs=[]
    for i,k in enumerate(s[1:]):
        U=mat(request["input_bases"][i],p,(k,k));Ui=mat(w["input_inverses"][i],p,(k,k))
        require(identity(mprod(U,Ui,p)) and identity(mprod(Ui,U,p)),"input basis singular or inverse false")
        Bs.append(U[1])
    v=V[1]
    # Check V*T_new = T_old∘(U,W), with both sides literally evaluated
    # coefficientwise. The producer uses sequential mode contractions.
    for out_old in range(s[0]):
        for newin in idxs(s[1:]):
            lhs=dot((v[out_old,j]*e[(j,)+newin] for j in range(t[0])),p)
            rhs=dot((d[(out_old,)+oldin]*prod(Bs[i][oldin[i],newin[i]] for i in range(len(Bs))) for oldin in idxs(s[1:])),p)
            require(lhs==rhs,"basis coefficient equivariance failed")
    return {"semantics":"exact_isomorphism","full_coordinate_inverse":True,"axis_information_preserved":[True]*len(s)}

def quotient_check(source,target,request,w,p,sr,tr):
    s,d=source;t,e=target
    exact_keys(w,["output_embed","output_retract","input_project","input_section"])
    J=mat(w["output_embed"],p,(s[0],t[0]));H=mat(w["output_retract"],p,(t[0],s[0]))
    require(identity(mprod(H,J,p)),"noninjective output embedding")
    for k in ("input_project","input_section"):
        require(type(w[k]) is list and len(w[k])==len(s)-1,"input quotient witness count")
    Ps=[];Ss=[]
    for i,ss in enumerate(s[1:]):
        P=mat(w["input_project"][i],p,(t[i+1],ss));S=mat(w["input_section"][i],p,(ss,t[i+1]))
        require(identity(mprod(P,S,p)),"nonsurjective quotient projection")
        Ps.append(P);Ss.append(S)
    if "maps" in request:
        maps=request["maps"];exact_keys(maps,["output_embed","input_project"])
        require(mat(maps["output_embed"],p)==J,"output chart does not match request")
        require(type(maps["input_project"]) is list and len(maps["input_project"])==len(Ps),"input map count")
        for a,b in zip(maps["input_project"],Ps):require(mat(a,p)==b,"input chart does not match request")
    # Full literal reconstruction, no rank-only acceptance.
    for old in idxs(s):
        value=dot((J[1][old[0],new[0]]*e[new]*prod(Ps[i][1][new[i+1],old[i+1]] for i in range(len(Ps))) for new in idxs(t)),p)
        require(value==d[old],"quotient coefficient reconstruction failed")
    require(sr==tr,"mode-rank preservation failed")
    minimal=list(t)==sr
    require(not request["minimal"] or minimal,"requested minimal quotient not certified")
    return {"semantics":"exact_factorization","full_coordinate_inverse":s==t,"axis_information_preserved":[a==b for a,b in zip(s,t)],"minimal_dimensions":minimal}


def flatpos(idx,shape,order):
    j=0
    for axis in order:j=j*shape[axis]+idx[axis]
    return j

def vec_action_check(source_obj,target_obj,source,target,request,w,p):
    s,d=source;t,e=target
    require(len(s)==2,"vec action needs matrix")
    A=mat(request["left"],p,(t[0],s[0]));B=mat(request["right"],p,(t[1],s[1]))
    require(type(w) is dict,"invalid vec action witness")
    K=mat(w.get("action"),p,(prod(t),prod(s)))
    r=rank_proof(K,w.get("action_rank"),p)
    rA=rank_proof(A,w.get("left_rank"),p);rB=rank_proof(B,w.get("right_rank"),p)
    require(r==rA*rB,"Kronecker rank product mismatch")
    keys=["action","action_rank","left_rank","right_rank"]
    if prod(s)==prod(t)==r:
        keys.append("action_inverse")
        Ki=mat(w.get("action_inverse"),p,(prod(s),prod(t)))
        require(identity(mprod(K,Ki,p)) and identity(mprod(Ki,K,p)),"vec inverse invalid")
    exact_keys(w,keys)
    for i,j in idxs(t):
        R=flatpos((i,j),t,target_obj["order"])
        for u,v in idxs(s):
            C=flatpos((u,v),s,source_obj["order"])
            require(K[1][R,C]==normalize(A[1][i,u]*B[1][j,v],p),"Kronecker storage/index mismatch")
        z=dot((K[1][R,flatpos((u,v),s,source_obj["order"])]*d[u,v] for u,v in idxs(s)),p)
        require(z==e[i,j],"vectorized matrix action failed")
    return {"semantics":"exact_vectorized_matrix_action","full_coordinate_inverse":prod(s)==prod(t)==r,"state_injective":r==prod(s),"state_surjective":r==prod(t),"action_rank":r,"axis_map_ranks":[rA,rB]}

def verify(source,request,cert):
    """Raise Rejected on invalid proof. Caller supplies trusted source & request;
    digest is a binding, not signature/authentication. Returns verified facts."""
    exact_keys(cert,["protocol","binding","mode","target","witness","source_ranks","target_ranks"])
    require(cert["protocol"]=="exact-map-contract-v1","protocol mismatch")
    require(type(request) is dict and "mode" in request,"invalid request")
    mode=request["mode"]
    require(cert["mode"]==mode and cert["binding"]==bind(source,request),"source/request binding mismatch")
    p,s,d=parse_object(source);q,t,e=parse_object(cert["target"]);w=cert["witness"]
    require(len(s)==len(t),"target arity mismatch")
    require("target_order" in request and order_valid(request["target_order"],len(s)) and cert["target"]["order"]==request["target_order"],"wrong vectorization convention")
    sr=cert_ranks(source,cert["source_ranks"]);tr=cert_ranks(cert["target"],cert["target_ranks"])
    if mode=="specialize":
        exact_keys(request,["mode","target_order","target_field"])
        exact_keys(w,[])
        require(not p and q and field(request["target_field"])==q and t==s,"invalid field specialization")
        for i,v in d.items():
            require(v.denominator%q!=0,"denominator vanishes in target characteristic")
            require(e[i]==v.numerator*pow(v.denominator,-1,q)%q,"specialized coefficient mismatch")
        require(all(a>=b for a,b in zip(sr,tr)),"rank cannot rise in specialization")
        facts={"semantics":"localized_coefficient_specialization_not_isomorphism","full_coordinate_inverse":False,"axis_information_preserved":[False]*len(s),"rank_drops":[a-b for a,b in zip(sr,tr)]}
    else:
        require(p==q,"characteristic mismatch")
        if mode=="reindex":
            exact_keys(request,["mode","target_order"]);exact_keys(w,[])
            require(s==t and d==e and sr==tr,"reindex coefficient mismatch")
            facts={"semantics":"exact_storage_permutation","full_coordinate_inverse":True,"axis_information_preserved":[True]*len(s)}
        elif mode=="basis":
            exact_keys(request,["mode","target_order","output_basis","input_bases"])
            require(sr==tr,"basis mode-rank mismatch")
            facts=basis_check((s,d),(t,e),request,w,p)
        elif mode=="vec_action":
            exact_keys(request,["mode","target_order","left","right"])
            facts=vec_action_check(source,cert["target"],(s,d),(t,e),request,w,p)
        elif mode=="quotient":
            exact_keys(request,["mode","target_order","minimal"]+(["maps"] if "maps" in request else []))
            require(type(request["minimal"]) is bool,"invalid minimality flag")
            facts=quotient_check((s,d),(t,e),request,w,p,sr,tr)
        else:raise Rejected("unknown mode")
    return {"valid":True,"binding":cert["binding"],"source_shape":list(s),"target_shape":list(t),"source_ranks":sr,"target_ranks":tr,**facts}

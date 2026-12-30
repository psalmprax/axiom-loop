"""Proof producer for exact finite-dimensional linear/bilinear map contracts.
All data serialized in canonical row-axis order selected by object.order.
No floating point algebra. Checker is a separate implementation."""
from fractions import Fraction
from itertools import product
from math import isqrt,prod
import hashlib,json

def digest(a):
    return hashlib.sha256(json.dumps(a,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

class Field:
    def __init__(self,tag):
        if tag=={"kind":"Q"}:self.p=None
        elif set(tag)=={"kind","p"} and tag["kind"]=="Fp" and type(tag["p"]) is int and tag["p"]>=2 and all(tag["p"]%j for j in range(2,isqrt(tag["p"])+1)):self.p=tag["p"]
        else:raise ValueError("invalid field")
        self.tag=tag
    def n(self,a):
        if self.p is None:return Fraction(a)
        if isinstance(a,Fraction):return a.numerator*pow(a.denominator,-1,self.p)%self.p
        return int(a)%self.p
    def add(self,a,b):return self.n(a+b)
    def mul(self,a,b):return self.n(a*b)
    def inv(self,a):return Fraction(1,a) if self.p is None else pow(a,-1,self.p)
    def neg(self,a):return self.n(-a)
    def scalar(self,a):
        if self.p is None:return str(self.n(a))
        return self.n(a)

def coords(shape,order=None):
    if order is None:order=tuple(range(len(shape)))
    for c in product(*(range(shape[i]) for i in order)):
        idx=[0]*len(shape)
        for i,v in zip(order,c):idx[i]=v
        yield tuple(idx)

def object_(F,shape,data,order=None):
    if order is None:order=list(range(len(shape)))
    if len(shape) not in (2,3) or sorted(order)!=list(range(len(shape))):raise ValueError("invalid shape/order")
    return {"field":F.tag,"kind":"linear" if len(shape)==2 else "bilinear","shape":list(shape),"order":list(order),"data":[F.scalar(data.get(k,0)) for k in coords(shape,order)]}

def decode(o):
    F=Field(o["field"]);shape=tuple(o["shape"])
    if sorted(o["order"])!=list(range(len(shape))) or len(o["data"])!=prod(shape):raise ValueError("shape mismatch")
    return F,shape,{k:F.n(x) for k,x in zip(coords(shape,o["order"]),o["data"])}

class M:
    def __init__(self,F,r,c,a):
        self.F,self.r,self.c,self.a=F,r,c,[list(z) for z in a]
        if len(self.a)!=r or any(len(z)!=c for z in self.a):raise ValueError("matrix dimensions")
    @classmethod
    def zeros(cls,F,r,c):return cls(F,r,c,[[F.n(0) for _ in range(c)] for i in range(r)])
    @classmethod
    def identity(cls,F,n):return cls(F,n,n,[[F.n(i==j) for j in range(n)] for i in range(n)])
    @classmethod
    def fromobj(cls,o,field):
        F,shape,data=decode(o)
        if F.tag!=field.tag or len(shape)!=2:raise ValueError("field/type mismatch")
        return cls(F,*shape,[[data[i,j] for j in range(shape[1])] for i in range(shape[0])])
    def obj(self):return object_(self.F,[self.r,self.c],{(i,j):self.a[i][j] for i in range(self.r) for j in range(self.c)})
    def slice(self,rows,cols):return M(self.F,len(rows),len(cols),[[self.a[i][j] for j in cols] for i in rows])
    def trans(self):return M(self.F,self.c,self.r,[[self.a[i][j] for i in range(self.r)] for j in range(self.c)])
    def times(self,B):
        if self.c!=B.r or self.F.tag!=B.F.tag:raise ValueError("matrix product mismatch")
        F=self.F
        return M(F,self.r,B.c,[[F.n(sum(self.a[i][k]*B.a[k][j] for k in range(self.c))) for j in range(B.c)] for i in range(self.r)])
    def eq(self,B):return self.F.tag==B.F.tag and (self.r,self.c)==(B.r,B.c) and self.a==B.a
    def pivots(self):
        F=self.F;R=[z[:] for z in self.a];row=0;piv=[]
        for c in range(self.c):
            q=next((i for i in range(row,self.r) if R[i][c]),None)
            if q is None:continue
            R[row],R[q]=R[q],R[row]
            u=F.inv(R[row][c]);R[row]=[F.mul(u,x) for x in R[row]]
            for i in range(row+1,self.r):
                u=R[i][c]
                if u:R[i]=[F.add(x,F.neg(F.mul(u,y))) for x,y in zip(R[i],R[row])]
            piv.append(c);row+=1
            if row==self.r:break
        return piv
    def inverse(self):
        if self.r!=self.c:raise ValueError("not square")
        n=self.r;F=self.F;R=[self.a[i][:]+M.identity(F,n).a[i] for i in range(n)]
        for c in range(n):
            q=next((i for i in range(c,n) if R[i][c]),None)
            if q is None:raise ValueError("singular matrix")
            R[c],R[q]=R[q],R[c];u=F.inv(R[c][c]);R[c]=[F.mul(u,x) for x in R[c]]
            for i in range(n):
                if i==c:continue
                u=R[i][c]
                if u:R[i]=[F.add(x,F.neg(F.mul(u,y))) for x,y in zip(R[i],R[c])]
        return M(F,n,n,[z[n:] for z in R])
    def rank_witness(self):
        cols=self.pivots();rows=self.slice(range(self.r),cols).trans().pivots()
        inv=self.slice(rows,cols).inverse()
        return {"rank":len(cols),"rows":rows,"cols":cols,"minor_inverse":inv.obj()}
    def section(self):
        # Surjective P, right section via invertible columns.
        cols=self.pivots()
        if len(cols)!=self.r:raise ValueError("not surjective")
        inv=self.slice(range(self.r),cols).inverse();S=M.zeros(self.F,self.c,self.r)
        for i,col in enumerate(cols):S.a[col]=inv.a[i][:]
        return S
    def retraction(self):return self.trans().section().trans()

def flatten(F,shape,data,axis):
    other=[i for i in range(len(shape)) if i!=axis]
    indices=list(product(*(range(shape[i]) for i in other)))
    a=[]
    for i in range(shape[axis]):
        row=[]
        for c in indices:
            idx=[0]*len(shape);idx[axis]=i
            for j,v in zip(other,c):idx[j]=v
            row.append(data[tuple(idx)])
        a.append(row)
    return M(F,shape[axis],len(indices),a)

def all_ranks(o):
    F,s,d=decode(o)
    return [flatten(F,s,d,i).rank_witness() for i in range(len(s))]

def contract(F,s,d,out,inputs):
    # out: desired-output × original-output
    # inputs: original-input × desired-input. Contract one mode at a time.
    data=dict(d);shape=list(s)
    for axis,mat in enumerate([out]+[m.trans() for m in inputs]):
        if mat.c!=shape[axis]:raise ValueError("axis size mismatch")
        ns=shape[:];ns[axis]=mat.r;new={}
        for idx in coords(ns):
            old=list(idx)
            val=F.n(0)
            for k in range(shape[axis]):
                old[axis]=k
                val=F.add(val,F.mul(mat.a[idx[axis]][k],data[tuple(old)]))
            new[idx]=val
        data,shape=new,ns
    return shape,data

def direct_quotient(F,s,data):
    mats=[flatten(F,s,data,i) for i in range(len(s))]
    cols=mats[0].pivots()
    J=mats[0].slice(range(mats[0].r),cols)
    Ps=[]
    for mat in mats[1:]:
        trans=mat.trans();rows=mat.pivots()
        # independent columns of trans are independent *rows of mat*,
        # i.e. columns of trans span its column space, but need row space
        # of trans: pick independent rows of trans via pivot of mat.
        Ps.append(trans.slice(rows,range(trans.c)))
    return J,Ps

def make(source,request):
    F,s,d=decode(source);mode=request["mode"];w={}
    order=request["target_order"]
    if mode=="reindex":target=object_(F,s,d,order)
    elif mode=="basis":
        V=M.fromobj(request["output_basis"],F)
        inputs=[M.fromobj(o,F) for o in request["input_bases"]]
        if len(inputs)!=len(s)-1 or (V.r,V.c)!=(s[0],s[0]) or any((m.r,m.c)!=(s[i+1],s[i+1]) for i,m in enumerate(inputs)):raise ValueError("basis shape")
        Vin=V.inverse();inv=[m.inverse() for m in inputs]
        ns,nd=contract(F,s,d,Vin,inputs);target=object_(F,ns,nd,order)
        w={"output_inverse":Vin.obj(),"input_inverses":[m.obj() for m in inv]}
    elif mode=="quotient":
        if "maps" in request:
            J=M.fromobj(request["maps"]["output_embed"],F)
            Ps=[M.fromobj(o,F) for o in request["maps"]["input_project"]]
        else:J,Ps=direct_quotient(F,s,d)
        if J.r!=s[0] or len(Ps)!=len(s)-1 or any(P.c!=s[i+1] for i,P in enumerate(Ps)):raise ValueError("quotient shape")
        H=J.retraction();Ss=[P.section() for P in Ps]
        ns,nd=contract(F,s,d,H,Ss);target=object_(F,ns,nd,order)
        backshape,back=contract(F,ns,nd,J,Ps)
        if tuple(backshape)!=s or back!=d:raise ValueError("information loss in map semantics")
        w={"output_embed":J.obj(),"output_retract":H.obj(),"input_project":[P.obj() for P in Ps],"input_section":[S.obj() for S in Ss]}
    elif mode=="vec_action":
        if len(s)!=2:raise ValueError("vec_action expects a matrix")
        A=M.fromobj(request["left"],F);B=M.fromobj(request["right"],F)
        X=M.fromobj(source,F)
        if A.c!=X.r or B.c!=X.c:raise ValueError("matrix action shape mismatch")
        Y=A.times(X).times(B.trans())
        ns=(Y.r,Y.c);nd={(i,j):Y.a[i][j] for i in range(Y.r) for j in range(Y.c)}
        target=object_(F,ns,nd,order)
        srcidx=list(coords(s,source["order"]));dstidx=list(coords(ns,order))
        K=M(F,len(dstidx),len(srcidx),[[F.mul(A.a[i][u],B.a[j][v]) for u,v in srcidx] for i,j in dstidx])
        rk=K.rank_witness()
        w={"action":K.obj(),"action_rank":rk,"left_rank":A.rank_witness(),"right_rank":B.rank_witness()}
        if K.r==K.c==rk["rank"]:w["action_inverse"]=K.inverse().obj()
    elif mode=="specialize":
        if F.p is not None:raise ValueError("source must be rational")
        G=Field(request["target_field"])
        if G.p is None:raise ValueError("target must be finite prime")
        try:nd={k:G.n(v) for k,v in d.items()}
        except ValueError as ex:raise ValueError("non-specializable denominator") from ex
        target=object_(G,s,nd,order)
    else:raise ValueError("unknown mode")
    return {"protocol":"exact-map-contract-v1","binding":digest({"source":source,"request":request}),"mode":mode,"target":target,"witness":w,"source_ranks":all_ranks(source),"target_ranks":all_ranks(target)}

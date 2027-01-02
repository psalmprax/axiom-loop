"""Exact equivalence of two supplied GF(2) representations, not unknown devices."""
from structural import Linear,A,apply,parity,invert
from collections import deque

def validate(m):
    if not isinstance(m,Linear) or len(m.matrices)!=2:raise ValueError("representation")
    d=len(m.matrices[0])
    if len(m.matrices[1])!=d or d>128 or any(type(x) is not int or not 0<=x<1<<d for x in (m.initial,m.final,*m.matrices[0],*m.matrices[1])):raise ValueError("representation bounds")
    return d

def reduced(v,pivots):
    while v:
        k=v.bit_length()-1
        if k not in pivots:break
        v^=pivots[k]
    return v

def equivalent(left,right):
    d=validate(left);e=validate(right)
    def step(v,a):return apply(v&((1<<d)-1),left.matrices[a])|(apply(v>>d,right.matrices[a])<<d)
    f=left.final|(right.final<<d);pivots={};witnesses=[]
    todo=deque([(left.initial|(right.initial<<d),())])
    while todo:
        v,w=todo.popleft()
        if parity(v&f):return dict(status="DISTINCT",witness=w,rank=len(pivots),basis=tuple(witnesses))
        x=reduced(v,pivots)
        if not x:continue
        pivots[x.bit_length()-1]=x;witnesses.append((v,w))
        todo.extend((step(v,a),w+(a,)) for a in A)
    return dict(status="EQUIVALENT",rank=len(pivots),basis=tuple(witnesses),witness=None)

def verify_equivalence(left,right,receipt):
    """Independent closure verification using XOR combination and direct replay."""
    d=validate(left);e=validate(right)
    try:
        if receipt["status"]=="DISTINCT":
            w=receipt["witness"]
            return all(type(a) is int and a in A for a in w) and left.predict(w)!=right.predict(w)
        if receipt["status"]!="EQUIVALENT" or receipt["witness"] is not None:return False
        basis=receipt["basis"]
        if receipt["rank"]!=len(basis) or len(basis)>d+e:return False
        # Row reduction in ascending bit order independently from search.
        rows=[]
        for vector,word in basis:
            if type(vector) is not int or not 0<=vector<1<<(d+e) or not all(type(a) is int and a in A for a in word):return False
            x,y=left.initial,right.initial
            for a in word:x,y=apply(x,left.matrices[a]),apply(y,right.matrices[a])
            if vector!=x|(y<<d) or parity(x&left.final)!=parity(y&right.final):return False
            v=vector
            for bit,r in rows:
                if (v>>bit)&1:v^=r
            if not v:return False
            rows.append(((v&-v).bit_length()-1,v));rows.sort()
        def member(v):
            for bit,r in rows:
                if (v>>bit)&1:v^=r
            return v==0
        if not member(left.initial|(right.initial<<d)):return False
        for v,_ in basis:
            for a in A:
                x=apply(v&((1<<d)-1),left.matrices[a]);y=apply(v>>d,right.matrices[a])
                if not member(x|(y<<d)):return False
        return True
    except (KeyError,TypeError,ValueError):return False

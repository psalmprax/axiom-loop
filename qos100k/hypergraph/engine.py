"""Exact bounded coherent 100k-wire affine-cubic hypergraph simulator.
Supported states: prepare all qubits |+>, then Z/CZ/CCZ, X/CX/SWAP.
No arbitrary interleaved Hadamard, general T phase, or generic quantum state.
The state is uniform in a reversible affine coordinate frame with exact
Boolean phase polynomial of degree <= 3. No amplitude truncation.
"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from itertools import product
import heapq, hashlib, json, math

class Refused(ValueError): pass

def togg(s,k):
    if k in s:s.remove(k)
    else:s.add(k)

@dataclass(frozen=True)
class Limits:
    max_wires:int=100_000
    max_gates:int=2_000_000
    max_form:int=64
    max_phase_terms:int=2_000_000
    max_products:int=20_000_000
    max_quadratic_edges:int=2_000_000
    max_fill:int=20_000_000

@dataclass(frozen=True)
class State:
    n:int
    phase:frozenset[tuple[int,...]]
    # output wire i = xor source variables in frame[i] xor offset[i]
    frame:tuple[frozenset[int],...]
    offset:tuple[bool,...]
    # linear gate history needed for inverse transport of X mask
    ops:tuple[tuple,...]
    work:int
    gates:int
    def sha(self):
        h=hashlib.sha256();h.update(f'{self.n}|'.encode())
        for p in sorted(self.phase):h.update((','.join(map(str,p))+';').encode())
        for row,b in zip(self.frame,self.offset):h.update(((','.join(map(str,sorted(row))))+f':{int(b)};').encode())
        return h.hexdigest()

def compile_state(n,gates,limits=Limits(),*,require_h_prefix=True):
    if isinstance(n,bool) or not isinstance(n,int) or not 1<=n<=limits.max_wires:raise Refused('wire cap')
    if len(gates)>limits.max_gates:raise Refused('gate cap')
    F=[frozenset((i,))for i in range(n)];c=[False]*n;phase=set();ops=[];work=0;hset=set();past=False
    arity={'H':1,'X':1,'Z':1,'CX':2,'CZ':2,'SWAP':2,'CCZ':3}
    for gate in gates:
        if not isinstance(gate,(list,tuple)) or not gate or gate[0]not in arity:raise Refused('unsupported gate')
        name,*q=gate
        if len(q)!=arity[name]or any(isinstance(i,bool)or not isinstance(i,int)or not 0<=i<n for i in q)or len(set(q))!=len(q):raise Refused('invalid operands')
        if name=='H':
            if past or q[0]in hset:raise Refused('H must be unique initial preparation')
            hset.add(q[0]);continue
        if not past and require_h_prefix and len(hset)!=n:raise Refused('requires all-wire plus preparation')
        past=True
        if name=='X':c[q[0]]=not c[q[0]];ops.append(tuple(gate));continue
        if name=='SWAP':
            a,b=q;F[a],F[b]=F[b],F[a];c[a],c[b]=c[b],c[a];ops.append(tuple(gate));continue
        if name=='CX':
            a,b=q;F[b]=F[a]^F[b];c[b]^=c[a];ops.append(tuple(gate))
            if len(F[b])>limits.max_form:raise Refused('affine support cap')
            continue
        # Product of 1..3 affine forms, x_i^2=x_i; exact mod2
        forms=[([()]+[(i,)for i in F[j]])if c[j]else [(i,)for i in F[j]]for j in q]
        work+=math.prod(map(len,forms))
        if work>limits.max_products:raise Refused('phase expansion cap')
        for vals in product(*forms):togg(phase,tuple(sorted({i for v in vals for i in v})))
        if len(phase)>limits.max_phase_terms:raise Refused('phase term cap')
    if require_h_prefix and len(hset)!=n:raise Refused('requires all-wire plus preparation')
    return State(n,frozenset(phase),tuple(F),tuple(c),tuple(ops),work,len(gates))

def derivative(phase,shift):
    q=set()
    for term in phase:
        changed=[i for i in term if i in shift]
        # f(v+a)+f(v): choose any nonempty subset of shifted factors replaced by 1
        for m in range(1,1<<len(changed)):
            remove={i for j,i in enumerate(changed)if m>>j&1}
            togg(q,tuple(i for i in term if i not in remove))
    return q

def gauss(q,limits=Limits()):
    """Return exact mean of (-1)^q over independent uniform variables.
    Integer numerator in {-1,0,1}, denominator 2**pair_count; no floats.
    For xy+xL+yM+R the average over x,y is (-1)^(LM+R)/2.
    Low-degree exact elimination, cap fill rather than approximate.
    """
    lin=set();adj={};constant=False;edges=0;fill=0;pairs=0
    def edge(a,b):
        nonlocal edges
        A=adj.setdefault(a,set());B=adj.setdefault(b,set())
        if b in A:A.remove(b);B.remove(a);edges-=1
        else:A.add(b);B.add(a);edges+=1
    for t in q:
        if len(t)==0:constant=not constant
        elif len(t)==1:togg(lin,t[0])
        elif len(t)==2:edge(*t)
        else:raise Refused('not quadratic')
    if edges>limits.max_quadratic_edges:raise Refused('quadratic edge cap')
    heap=[(len(v),i)for i,v in adj.items()if v];heapq.heapify(heap)
    while edges:
        while heap:
            deg,a=heapq.heappop(heap)
            if a in adj and adj[a]and deg==len(adj[a]):break
        else:raise AssertionError('missing edge')
        b=min(adj[a],key=lambda i:(len(adj[i]),i));A=adj[a]-{b};B=adj[b]-{a}
        ca=a in lin;cb=b in lin;lin.discard(a);lin.discard(b)
        for z in list(adj[a]):edge(a,z)
        for z in list(adj[b]):edge(b,z)
        del adj[a];del adj[b]
        if ca and cb:constant=not constant
        if ca:
            for z in B:togg(lin,z)
        if cb:
            for z in A:togg(lin,z)
        fill+=len(A)*len(B)
        if fill>limits.max_fill:raise Refused('quadratic fill budget')
        for u in A:
            for v in B:
                if u==v:togg(lin,u)
                else:edge(u,v)
        if edges>limits.max_quadratic_edges:raise Refused('quadratic edge cap')
        for z in A|B:
            if adj[z]:heapq.heappush(heap,(len(adj[z]),z))
        pairs+=1
    if lin:return {'numerator':0,'denominator_exponent':0,'pairs_eliminated':pairs,'quadratic_products':fill}
    return {'numerator':-1 if constant else 1,'denominator_exponent':pairs,'pairs_eliminated':pairs,'quadratic_products':fill}

def pauli_mean(state,xs,zs,limits=Limits()):
    n=state.n;xs=set(xs);zs=set(zs)
    if any(isinstance(i,bool)or not isinstance(i,int)or i<0 or i>=n for i in xs|zs):raise Refused('pauli range')
    # P = i^(#Y) X^a Z^b in output coordinates. Shift in source = F^-1 a.
    shift=set(xs)
    for g in reversed(state.ops):
        name,*q=g
        if name=='CX':
            a,b=q
            if a in shift:togg(shift,b)
        elif name=='SWAP':
            a,b=q
            if (a in shift)!=(b in shift):togg(shift,a);togg(shift,b)
    zsrc=set();c=False
    for j in zs:
        zsrc^=state.frame[j];c^=state.offset[j]
    q=derivative(state.phase,shift)
    for j in zsrc:togg(q,(j,))
    if c:togg(q,())
    r=gauss(q,limits);k=len(xs&zs)%4
    if k%2:
        assert r['numerator']==0,'Hermitian odd-Y real state must be zero'
    elif k==2:r['numerator']=-r['numerator']
    return r

def typed_gate_counts(gates):return dict(Counter(g[0]for g in gates))

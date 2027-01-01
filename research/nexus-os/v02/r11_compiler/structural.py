"""Finite exact signed affine/monomial factorization; no unverified rewrites."""
from __future__ import annotations

import itertools
from functools import lru_cache

PHASE={'T':1,'S':2,'Z':4,'SDG':6,'TDG':7}
WORD={0:(),1:('T',),2:('S',),3:('S','T'),4:('Z',),5:('Z','T'),6:('SDG',),7:('TDG',)}


def table(n,gates):
    """Exact basis permutation + eighth-root phase, independent integer model."""
    perm=[];phase=[]
    for initial in range(1<<n):
        x=initial;e=0
        for op,*q in gates:
            bits=[(x>>i)&1 for i in q]
            if op=='X':x^=1<<q[0]
            elif op=='Y':
                e+=2+4*bits[0];x^=1<<q[0]
            elif op in PHASE:e+=PHASE[op]*bits[0]
            elif op=='CX':x^=bits[0]<<q[1]
            elif op=='CCX':x^=(bits[0]*bits[1])<<q[2]
            elif op=='SWAP':x^=(bits[0]^bits[1])*((1<<q[0])|(1<<q[1]))
            elif op=='CZ':e+=4*bits[0]*bits[1]
            elif op=='CCZ':e+=4*bits[0]*bits[1]*bits[2]
            else:raise ValueError('not a monomial block')
        perm.append(x);phase.append(e%8)
    if len(set(perm))!=len(perm):raise ArithmeticError('nonpermutation')
    return tuple(perm),tuple(phase)


def mobius(values,n,mod):
    """Subset finite differences: exact multilinear multilinear coefficients."""
    v=list(values)
    for i in range(n):
        bit=1<<i
        for s in range(1<<n):
            if s&bit:v[s]=(v[s]-v[s^bit])%mod
    return tuple(v)


def phase_gates(values,n):
    out=[]
    for mask,c in enumerate(mobius(values,n,8)):
        if not c:continue
        wires=[j for j in range(n) if mask>>j&1]
        if not wires:
            # X P X P = exp(i*pi*c/4) I, including global phase.
            p=[(g,0) for g in WORD[c]]
            out += [('X',0)]+p+[('X',0)]+p
        elif len(wires)==1:out.extend((g,wires[0]) for g in WORD[c])
        elif len(wires)==2:
            a,b=wires
            if c==4:out.append(('CZ',a,b))
            elif c in (2,6):
                # 2xy=x+y-(x xor y) as exact integer identity.
                k=1 if c==2 else 7
                out.extend((g,a) for g in WORD[k]);out.extend((g,b) for g in WORD[k])
                out.append(('CX',a,b));out.extend((g,b) for g in WORD[-k%8]);out.append(('CX',a,b))
            else:return None
        elif len(wires)==3 and c==4:out.append(('CCZ',*wires))
        else:return None
    return tuple(out)


def proxy(g):
    return (sum(x[0]=='CCX' for x in g),sum(x[0]=='CCZ' for x in g),
            sum(7 if x[0] in ('CCX','CCZ') else x[0] in ('T','TDG') for x in g),
            sum(6 if x[0] in ('CCX','CCZ') else 3 if x[0]=='SWAP' else x[0] in ('CX','CZ') for x in g),
            len(g))


def affine_words(perm,n):
    offset=perm[0];cols=[perm[1<<i]^offset for i in range(n)]
    for x,y in enumerate(perm):
        v=offset
        for i,col in enumerate(cols):
            if x>>i&1:v^=col
        if v!=y:return []
    initial=[sum(((c>>j)&1)<<i for i,c in enumerate(cols)) for j in range(n)]
    orders=itertools.permutations(range(n)) if n<=4 else (tuple(range(n)),tuple(reversed(range(n))))
    results=[]
    for order in orders:
        rows=initial.copy();g=[];done=set()
        for i in order:
            if not rows[i]>>i&1:
                k=next((k for k in order if k not in done and k!=i and rows[k]>>i&1),None)
                if k is None:raise ArithmeticError('singular affine permutation')
                rows[i],rows[k]=rows[k],rows[i];g.append(('SWAP',i,k))
            for j in range(n):
                if j!=i and rows[j]>>i&1:rows[j]^=rows[i];g.append(('CX',i,j))
            done.add(i)
        if rows!=[1<<i for i in range(n)]:raise ArithmeticError('affine elimination')
        g=list(reversed(g))+[('X',i) for i in range(n) if offset>>i&1]
        results.append(tuple(g))
    return sorted(set(results),key=lambda g:(proxy(g),g))[:4]


def triangular_word(perm,n):
    """F_i=x_i xor p_i; reverse topological order keeps controls original."""
    polys={}
    for i in range(n):
        v=mobius([((x^y)>>i)&1 for x,y in enumerate(perm)],n,2)
        masks=[s for s,c in enumerate(v) if c]
        if not masks:continue
        if any(s.bit_count()>2 or s>>i&1 for s in masks):return None
        polys[i]=masks
    dep={i:{j for s in masks for j in polys if s>>j&1} for i,masks in polys.items()}
    todo=set(polys);out=[]
    while todo:
        ready=sorted(i for i in todo if not any(i in dep[j] for j in todo))
        if not ready:return None
        for i in ready:
            for s in polys[i]:
                q=[j for j in range(n) if s>>j&1]
                out.append(('X',i) if not q else ('CX',q[0],i) if len(q)==1 else ('CCX',q[0],q[1],i))
            todo.remove(i)
    return tuple(out)


@lru_cache(maxsize=4096)
def local_forms(n,gates):
    """Factor P(x), F(x), then synthesize phase on input or output chart."""
    perm,phase=table(n,gates)
    # Original non-diagonal skeleton remains a valid alternative.
    seq=[]
    for op,*q in gates:
        if op in ('CX','CCX','SWAP','X'):seq.append((op,*q))
        elif op=='Y':seq.append(('X',q[0]))
    classical=[tuple(seq),*affine_words(perm,n)]
    t=triangular_word(perm,n)
    if t is not None:classical.append(t)
    post=[0]*(1<<n)
    for x,y in enumerate(perm):post[y]=phase[x]
    pre_word=phase_gates(phase,n);post_word=phase_gates(post,n)
    result=[]
    for c in set(classical):
        if table(n,c)[0]!=perm:raise ArithmeticError('classical factor mismatch')
        if pre_word is not None:result.append(pre_word+c)
        if post_word is not None:result.append(c+post_word)
    # Independently compare full signed table, not a phase-up-to-global test.
    return tuple(sorted({g for g in result if g!=gates and table(n,g)==(perm,phase)},key=lambda g:(proxy(g),g))[:8])


def forms(g):
    # Local active-wire coordinates, unaffected wires remain identity.
    wires=sorted({w for _,*q in g for w in q});mp={w:i for i,w in enumerate(wires)}
    if not wires:return ()
    local=tuple((op,*(mp[w] for w in q)) for op,*q in g)
    return tuple(tuple((op,*(wires[i] for i in q)) for op,*q in v) for v in local_forms(len(wires),local))


def dominates_proxy(a,b):
    ca,cb=proxy(a),proxy(b)
    return all(x<=y for x,y in zip(ca,cb)) and ca!=cb


def block_candidates(p):
    g=p.gates;windows=[]
    i=0
    while i<len(g):
        if g[i][0]=='H':i+=1;continue
        j=i+1
        while j<len(g) and g[j][0]!='H':j+=1
        if j-i>=3:
            windows.append((i,j))
            if j-i>=8:
                for size in (8,12,16):
                    for k in range(i,j-size+1,4):windows.append((k,k+size))
        i=j
    windows=sorted(set(windows),key=lambda x:(-(x[1]-x[0]),x[0]))[:28]
    for i,j in windows:
        original=g[i:j]
        for c in forms(original):
            if dominates_proxy(c,original) or proxy(c)==proxy(original):
                yield 'signed-phase-affine-monomial-factor',g[:i]+c+g[j:]


def conjugate_candidates(p):
    g=p.gates
    for i,a in enumerate(g):
        if a[0] not in ('CCX','CCZ','CX','CZ'):continue
        for j in range(i+2,min(len(g),i+13)):
            b=g[j]
            same=(a[0]==b[0] and (set(a[1:])==set(b[1:]) if a[0] in ('CCZ','CZ') else a[-1]==b[-1] and set(a[1:-1])==set(b[1:-1])))
            if not same:continue
            body=[];valid=True
            for x in g[i+1:j]:
                if x[0]=='H':
                    if set(a[1:])&set(x[1:]):valid=False;break
                    body.append(x);continue
                triplet=(a,x,b)
                wires=sorted({w for _,*q in triplet for w in q});mp={w:k for k,w in enumerate(wires)}
                tx=lambda z:tuple((op,*(mp[w] for w in q)) for op,*q in z)
                if table(len(wires),tx(triplet))==table(len(wires),tx((x,))):body.append(x);continue
                opts=forms(triplet)
                if not opts:valid=False;break
                body.extend(opts[0])
            c=tuple(body)
            if valid and dominates_proxy(c,g[i:j+1]):
                yield 'signed-repeated-control-conjugation',g[:i]+c+g[j+1:]

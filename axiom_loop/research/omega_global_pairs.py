"""Nonlocal exact cancellation/factoring across KMX dependency barriers.
Costed gates are rewritten only under identical, stable guard contexts.
Intervening gates may be guarded: commuting with the active gate and with
identity suffices, as proposed operations never write classical state.
HMR/R may be crossed only on disjoint quantum wires. No operation is moved
across a register declaration or unrecognized semantics.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json
from .omega_nonlinear_campaign import normalize,remap,commute,exact,cost,canonical_gate
from axiom_loop.quantum.model import ARITY

def parse_line(raw):
    t=raw.split()
    if not t:return '',(),False
    op=t[0];q=tuple(int(x[1:]) for x in t[1:] if x.startswith('q') and x[1:].isdigit())
    return op,q,'if' in t

def may_cross(g,raw):
    op,q,_=parse_line(raw)
    if op in ('PUSH_CONDITION','POP_CONDITION','BIT_INVERT','BIT_STORE0','BIT_STORE1',''):return True
    if op in ('HMR','R'):return not set(g[1:])&set(q)
    if op=='Z_POW':
        return g[0]=='CCZ' or g[-1] not in q
    if op=='CSWAP':
        # disjoint is conservative; don't interpret controlled-swap phase.
        return not set(g[1:])&set(q)
    if op in ARITY and len(q)==ARITY[op] and len(set(q))==len(q):return commute(g,canonical_gate((op,*q)))
    return False

def pair_replacement(a,b):
    if a==b:return ()
    if a[0]==b[0]=='CCX' and a[-1]==b[-1]:
        x=set(a[1:3]);y=set(b[1:3]);common=x&y
        if len(common)==1:
            k=next(iter(common));i=next(iter(x-common));j=next(iter(y-common))
            return (('CX',i,j),('CCX',k,j,a[-1]),('CX',i,j))
    if a[0]==b[0]=='CCZ':
        x=set(a[1:]);y=set(b[1:]);common=x&y
        if len(common)==2:
            i=next(iter(x-common));j=next(iter(y-common))
            return (('CX',i,j),('CCZ',*sorted(common),j),('CX',i,j))
    return None

def optimize(source,destination,*,lookback=2048,passes=4):
    source,destination=Path(source),Path(destination)
    if destination.exists() or source.resolve()==destination.resolve():raise ValueError("new output required")
    if not 1<=lookback<=8192 or not 1<=passes<=8:raise ValueError("bounded search")
    lines=source.read_text().splitlines(keepends=True);stats=Counter();rules=set();trace=[]
    for p in range(passes):
        out=[];depth=0;edits=0;stack=[]
        for line in lines:
            op,q,guard=parse_line(line)
            if op=='PUSH_CONDITION':depth+=1;stack.append(line.split()[-1])
            if op=='POP_CONDITION':depth-=1;stack.pop()
            if depth<0:raise ValueError("condition underflow")
            if op not in ('CCX','CCZ'):
                out.append(line);continue
            g=canonical_gate((op,*q));chosen=None;suffix=line.split()[line.split().index('if'):] if guard else [];active=set(stack+suffix[1:])
            inner=0
            for i in range(len(out)-1,max(-1,len(out)-lookback-1),-1):
                prev=out[i];po,pq,pg=parse_line(prev)
                if active and po in ('POP_CONDITION','PUSH_CONDITION'):break
                if po=='POP_CONDITION':inner+=1
                if po=='PUSH_CONDITION':inner-=1
                if active and po in ('HMR','BIT_INVERT','BIT_STORE0','BIT_STORE1') and active.intersection(prev.split()[1:]):break
                if inner<0:break
                previous_suffix=prev.split()[prev.split().index('if'):] if pg else []
                if inner==0 and suffix==previous_suffix and po==op:
                    a=canonical_gate((po,*pq));r=pair_replacement(a,g)
                    if r is not None:
                        w,src=normalize((a,g));ren={v:j for j,v in enumerate(w)}
                        dst=tuple((tag,*(ren[x] for x in rr)) for tag,*rr in r)
                        if exact(len(w),src,dst).status!='EXACT' or cost(dst)[0]>=cost(src)[0]:raise RuntimeError("invalid pair rule")
                        rules.add((len(w),src,dst));chosen=(i,r);break
                if not may_cross(g,prev):break
            if chosen is None:out.append(line);continue
            i,r=chosen;stats['costed_saved']+=2-cost(r)[0];stats['pairs']+=1
            trace.append({'pass':p,'left_output_index':i,'right_input_gate':line,'left_gate':out[i],'crossed_lines':len(out)-i-1,'replacement':r})
            out[i:i+1]=[' '.join([tag,*['q'+str(x) for x in rr],*suffix])+'\n' for tag,*rr in r]
            edits+=1
        if depth:raise ValueError("unbalanced conditions")
        lines=out
        if not edits:break
    destination.write_text(''.join(lines))
    return dict(source_sha256=sha256(source.read_bytes()).hexdigest(),candidate_sha256=sha256(destination.read_bytes()).hexdigest(),stats=dict(stats),rules=sorted(rules),trace=trace,passes=p+1)

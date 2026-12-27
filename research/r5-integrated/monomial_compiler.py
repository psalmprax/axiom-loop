"""Proof-carrying modular monomial compiler for connected multi-register circuits.

A contiguous segment on <=8 active wires is exactly a permutation plus a Z8
phase table, regardless of interleaving. The phase and permutation designers
may synthesize it independently; exact basis verification and cost admission
are performed after lowering and recombination. Nonmonomial gates are barriers.
"""
from __future__ import annotations
from itertools import chain
import argparse, hashlib, json
from pathlib import Path
from scientia_x.quantum_phase_synthesis import synthesize_phase_table, SynthesisLimit
from axiom_loop.quantum.reversible_designer import synthesize

PHASE={'T':1,'S':2,'Z':4,'SDG':6,'TDG':7}
REV={'X':1,'CX':2,'CCX':3,'SWAP':2}
MONO={**REV, **dict.fromkeys(PHASE,1),'Y':1,'CZ':2,'CCZ':3}
ALL={**MONO,'H':1}
def validated(n,gates):
    if type(n)!=int or not 1<=n<=256:raise ValueError('width 1..256')
    result=[]
    for g in gates:
        op,*qs=g; op=op.upper()
        if op not in ALL or len(qs)!=ALL[op] or len(set(qs))!=len(qs) or any(type(q)!=int or not 0<=q<n for q in qs):raise ValueError('unsupported gate')
        result.append((op,*qs))
    if len(result)>100000: raise ValueError('gate budget')
    return tuple(result)

def action(n,gates,phase=0):
    """Exact monomial basis action; no simulator or synthesis import used."""
    out=[]
    for x in range(1<<n):
        y=x;e=phase
        for op,*q in gates:
            if op in PHASE:e+=PHASE[op]*(y>>q[0]&1)
            elif op=='Y':
                e+=2+4*(y>>q[0]&1);y^=1<<q[0]
            elif op in ('CZ','CCZ'):
                if all(y>>i&1 for i in q):e+=4
            elif op=='X':y^=1<<q[0]
            elif op in ('CX','CCX'):
                if all(y>>i&1 for i in q[:-1]):y^=1<<q[-1]
            elif op=='SWAP':
                if (y>>q[0]^y>>q[1])&1:y^=(1<<q[0])|(1<<q[1])
            else:raise ValueError('nonmonomial')
        out.append((y,e%8))
    return tuple(out)

def depth(n,g):
    r=[0]*n
    for _,*q in g:
        t=1+max(r[i] for i in q)
        for i in q:r[i]=t
    return max(r,default=0)

def cost(n,g):
    return {'native':len(g),'depth':depth(n,g),'cc':sum(op in ('CCX','CCZ') for op,*_ in g),'entangler_proxy':sum(6 if op in ('CCX','CCZ') else 3 if op=='SWAP' else 1 if op in ('CX','CZ') else 0 for op,*_ in g),'t_proxy':sum(7 if op in ('CCX','CCZ') else 1 if op in ('T','TDG') else 0 for op,*_ in g)}

def lower(g):
    replace={0:(),1:('T',),2:('S',),3:('T','S'),4:('Z',),5:('TDG','SDG'),6:('SDG',),7:('TDG',)}
    return tuple(chain.from_iterable(tuple((op,q[0]) for op in replace[q[1]]) if gate=='P8' else ((gate,*q),) for gate,*q in g))

def digest(x):return hashlib.sha256(json.dumps(x,separators=(',',':'),sort_keys=True).encode()).hexdigest()

def compile_block(n,g):
    truth=action(n,g)
    if n==0:raise ValueError('zero active')
    revers=[]
    for op,*q in g:
        if op in REV:revers.append((op,*q))
        elif op=='Y':revers.append(('X',*q))
    phases=[p for _,p in truth]
    # block itself can be arbitrarily interleaved; the exact table defines
    # U = permutation AFTER phase. No commutation of noncommuting gates assumed.
    try:
        p=synthesize_phase_table(n,phases,beam_width=8,max_depth=3,candidate_budget=512)
    except SynthesisLimit:
        return g,0,{'status':'phase-domain-fallback','checked':len(truth),'action_sha256':digest(truth)}
    r=synthesize(n,revers,candidate_budget=64)
    phase=lower(p['gates']);rsel=tuple(tuple(a) for a in r['selected'])
    cand=phase+rsel;glob=p['global_phase']
    exact=action(n,cand,glob)
    if exact!=truth:raise ArithmeticError('composed certificate mismatch')
    b=cost(n,g);c=cost(n,cand)
    # Strictly Pareto-safe local admission after real gate lowering.
    wins=any(c[k]<b[k] for k in ('native','entangler_proxy','t_proxy','depth'))
    safe=all(c[k]<=b[k] for k in ('native','entangler_proxy','t_proxy','depth','cc'))
    selected=cand if safe and wins else g
    cert={'status':'improved' if selected is cand else 'baseline-retained','checked':len(truth),'action_sha256':digest(truth),'phase_method':p['method'],'reversible_method':r['selected_kind'],'baseline':b,'candidate':c,'chosen':cost(n,selected)}
    return selected,glob if selected is cand else 0,cert

def compile_circuit(n,gates):
    gates=validated(n,gates);result=[];global_phase=0;receipts=[];cache={}
    block=[];support=set()
    def flush():
        nonlocal block,support,global_phase
        if not block:return
        wires=tuple(sorted(support));mapping={q:i for i,q in enumerate(wires)}
        local=tuple((op,*(mapping[q] for q in qs)) for op,*qs in block)
        key=(len(wires),local)
        hit=key in cache
        if not hit:cache[key]=compile_block(*key)
        current,p,cert=cache[key]
        if action(len(wires),local)!=action(len(wires),current,p):raise ArithmeticError('cached action mismatch')
        result.extend((op,*(wires[q] for q in qs)) for op,*qs in current)
        global_phase=(global_phase+p)%8
        receipts.append({**cert,'wires':wires,'source_gates':len(local),'chosen_gates':len(current),'source_sha256':digest(local),'cache_hit':hit})
        block=[];support=set()
    for op,*q in gates:
        if op not in MONO:flush();result.append((op,*q));continue
        if len(support|set(q))>8:flush()
        block.append((op,*q));support.update(q)
    flush()
    baseline=cost(n,gates);candidate=cost(n,result)
    admitted=all(candidate[k]<=baseline[k] for k in baseline)
    if not admitted:result=list(gates);global_phase=0
    return {'schema':'axiom.integrated-monomial/v1','n':n,'gates':result,'global_phase':global_phase,'source_sha256':digest(gates),'baseline':baseline,'candidate':candidate,'selected':cost(n,result),'admitted':admitted,'blocks':receipts,'unique_blocks':len(cache),'scope':'contains only exact local monomial unitary rewrites; nonmonomial barriers preserved; no additional ancilla'}

def compile_against_r4(n,gates):
    from axiom_loop.quantum import virtual_portfolio as vp
    from axiom_loop.quantum.reversible_designer import linear_gates
    from apedp_dyn.vqc_rewrite_verifier import verify_rewrite
    g=validated(n,gates)
    candidates=[('source',g,None)]
    for lookback in (1,64):
        if len(g)>20000:break
        receipt=vp.rewrite(n,g,lookback=lookback)
        verify_rewrite(receipt)
        inv=[0]*n
        for q,p in enumerate(receipt['output_permutation']):inv[p]=1<<q
        suffix=tuple(linear_gates(inv))
        for q in range(n):
            word=1<<q
            for op,a,b in suffix:
                if op=='CX':word^=((word>>a)&1)<<b
                elif op=='SWAP' and ((word>>a)^(word>>b))&1:word^=(1<<a)|(1<<b)
            if word!=inv[q]:raise ArithmeticError('output permutation certificate')
        r4=tuple(tuple(a) for a in receipt['selected'])+suffix
        # Verify rewrite's materialized output permutation on each basis vector.
        candidates.append((f'R4-lookback-{lookback}',r4,receipt))
    # Stronger baseline uses actual native depth/count, and physical output labels.
    key=lambda row:tuple(cost(n,row[1])[k] for k in ('native','entangler_proxy','t_proxy','depth','cc'))
    name,base,certificate=min(candidates,key=key)
    r=compile_circuit(n,base)
    r['source_original_sha256']=digest(g);r['source_original_metrics']=cost(n,g)
    r['baseline_name']=name;r['baseline_rewrite_sha256']=digest(certificate) if certificate else None
    r['baseline_gates']=base;r['baseline_rewrite']=certificate
    r['baseline_alternatives']={x[0]:cost(n,x[1]) for x in candidates}
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input');p.add_argument('output');a=p.parse_args()
    d=json.loads(Path(a.input).read_text());o=compile_against_r4(d['n'],d['gates']);Path(a.output).write_text(json.dumps(o,indent=2)+'\n')
if __name__=='__main__':main()

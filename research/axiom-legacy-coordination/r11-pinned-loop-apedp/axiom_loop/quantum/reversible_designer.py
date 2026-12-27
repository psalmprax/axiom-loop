"""Bounded blind reversible circuit synthesis from vector-valued Boolean ANF.

Only phase-free X/CX/CCX/SWAP. All-basis permutation equality implies coherent
unitary equality. No ancillary wires, no measurement, no hidden output relabel.
"""
from collections import Counter
from itertools import combinations
import random
from . import virtual_portfolio as vp
from .model import digest

ALPHABET={'X','CX','CCX','SWAP'}


def canonical(n,gates):
    g=vp.validate(n,gates)
    if n>8 or any(op not in ALPHABET for op,*_ in g):raise ValueError('phase-free reversible designer domain (1..8 wires)')
    return g


def evaluate(n,gates):
    """Independent proposer internal bit permutation; external verifier required."""
    out=[]
    for i in range(1<<n):
        x=i
        for op,*q in gates:
            if op=='X':x^=1<<q[0]
            elif op in ('CX','CCX'):
                if all(x>>j&1 for j in q[:-1]):x^=1<<q[-1]
            elif op=='SWAP':
                a,b=q
                if (x>>a^x>>b)&1:x^=(1<<a)|(1<<b)
            else:raise ValueError('phaseful gate')
        out.append(x)
    return tuple(out)


def anf(table):
    """Möbius transform over GF(2), vector-valued output coefficients."""
    a=list(table);n=len(a).bit_length()-1
    if len(a)!=1<<n:raise ValueError('truth table width')
    for i in range(n):
        for j in range(1<<n):
            if j>>i&1:a[j]^=a[j^(1<<i)]
    return a


def rank(words):
    p={}
    for x in words:
        while x:
            b=x.bit_length()-1
            if b in p:x^=p[b]
            else:p[b]=x;break
    return len(p)


def extend_basis(initial,candidates,size):
    b=list(initial)
    for x in candidates:
        if len(b)==size:break
        if rank(b+[x])>len(b):b.append(x)
    if len(b)!=size:raise ValueError('insufficient basis')
    return b


def linear_eval(cols,x):
    y=0
    for i,c in enumerate(cols):
        if x>>i&1:y^=c
    return y


def inverse_cols(cols):
    n=len(cols);a={linear_eval(cols,x):x for x in range(1<<n)}
    if len(a)!=1<<n:raise ValueError('singular affine map')
    return [a[1<<i] for i in range(n)]


def _linear_eliminate(cols,order,add_pivot):
    n=len(cols);rows=[sum(((cols[j]>>i)&1)<<j for j in range(n)) for i in range(n)];g=[];remaining=set(order)
    for j in order:
        if not rows[j]>>j&1:
            cand=[k for k in remaining if k!=j and rows[k]>>j&1]
            if not cand:raise ValueError('singular map')
            p=min(cand,key=lambda k:(rows[k].bit_count(),k))
            if add_pivot:rows[j]^=rows[p];g.append(('CX',p,j))
            else:rows[j],rows[p]=rows[p],rows[j];g.append(('SWAP',min(j,p),max(j,p)))
        for i in range(n):
            if i!=j and rows[i]>>j&1:rows[i]^=rows[j];g.append(('CX',j,i))
        remaining.remove(j)
    if rows!=[1<<i for i in range(n)]:raise AssertionError('linear elimination')
    return list(reversed(g))


def linear_gates(cols):
    """Derive linear circuit by dual row/column elimination and pivot options."""
    n=len(cols);transpose=[sum(((cols[j]>>i)&1)<<j for j in range(n)) for i in range(n)];choices=[]
    for orientation,mat in enumerate((cols,transpose)):
        for order in (list(range(n)),list(reversed(range(n)))):
            for add in (False,True):
                g=_linear_eliminate(mat,order,add)
                if orientation:g=[('CX',v,u) if op=='CX' else (op,u,v) for op,u,v in reversed(g)]
                choices.append(g)
    return min(choices,key=lambda g:score(n,g))


def common_radical(a,n):
    """Kernel of all output-component polarizations B(x,y)."""
    rows=[]
    for out in range(n):
        for i in range(n):
            v=sum(((a[(1<<i)|(1<<j)]>>out)&1)<<j for j in range(n) if j!=i)
            if v:rows.append(v)
    K=[x for x in range(1<<n) if all((x&m).bit_count()%2==0 for m in rows)]
    k=len(K).bit_length()-1
    if len(K)!=1<<k:raise AssertionError('radical subspace')
    return K,n-k


def metrics(n,g):
    count=Counter(x[0] for x in g);ready=[0]*n
    for op,*q in g:
        t=max(ready[i] for i in q)+1
        for i in q:ready[i]=t
    return {'gates':len(g),'ccx':count['CCX'],'cx':count['CX'],'x':count['X'],'swaps':count['SWAP'],'depth':max(ready,default=0),'weighted_cost':7*count['CCX']+count['CX']+count['X']+3*count['SWAP']}


def score(n,g):
    m=metrics(n,g);return m['weighted_cost'],m['ccx'],m['gates'],m['depth']


def translation_radical(table,n):
    """All translations with input-independent output increment, exact finite table."""
    K=[]
    for k in range(1<<n):
        d=table[k]^table[0]
        if all(table[x^k]^table[x]==d for x in range(1<<n)):K.append(k)
    if len(K)&(len(K)-1):raise AssertionError('translation radical is not linear')
    return K,n-(len(K).bit_length()-1)


def monomial_toggle(n,controls,target):
    """Dirty borrowed-wire commutator, all borrowed bits restored exactly.

    If A toggles b by the first d-1 controls, B toggles t by b*c,
    A B A B toggles t by their full product independent of initial b.
    Recursion uses only original wires, never extra clean ancillas.
    """
    controls=tuple(sorted(controls));d=len(controls)
    if d==2:return [('CCX',*controls,target)]
    if d<2:raise ValueError('monomial degree')
    b=next((x for x in range(n) if x not in controls and x!=target),None)
    if b is None:raise ValueError('insufficient borrowed wire for nonlinear degree')
    A=monomial_toggle(n,controls[:-1],b);B=[('CCX',*sorted((b,controls[-1])),target)]
    return A+B+A+B


def coordinate_candidate(n,table,cols,r):
    """Derive synthesis from selected coordinate columns, not input gates."""
    a=anf([table[linear_eval(cols,x)] for x in range(1<<n)])
    A=[a[1<<i] for i in range(n)];Ai=inverse_cols(A);updates=[];witness=[]
    for mask,q in enumerate(a):
        if not q or mask.bit_count()<2:continue
        if mask>>r:raise ValueError('nonlinear radical premise')
        w=linear_eval(Ai,q)
        if w&((1<<r)-1):raise ValueError('non-invariant control update')
        controls=[i for i in range(r) if mask>>i&1]
        targets=[t for t in range(r,n) if w>>t&1]
        for t in targets:updates.extend(monomial_toggle(n,controls,t))
        witness.append([mask,w])
    before=linear_gates(inverse_cols(cols));after=linear_gates(A)+[('X',i) for i in range(n) if a[0]>>i&1]
    return before+updates+after,{'input_basis_columns':cols,'affine_output_columns':A,'offset':a[0],'controls':r,'nonlinear_updates':witness,'linear_prefix_gates':len(before),'linear_suffix_gates':len(after)}


def baselines(n,g):
    from apedp_dyn.vqc_rewrite_verifier import verify_rewrite
    results=[('original',g)]
    for name,lookback in [('r4-local',1),('r3-local',64)]:
        r=vp.rewrite(n,g,lookback=lookback);verify_rewrite(r);perm=r['output_permutation'];inv=[0]*n
        for q,p in enumerate(perm):inv[p]=1<<q
        cand=list(r['selected'])+linear_gates(inv)
        if evaluate(n,cand)!=evaluate(n,g):raise ArithmeticError('baseline output permutation mismatch')
        results.append((name,cand))
    return results


def synthesize(n,source,*,candidate_budget=96):
    """Blind structural compiler with bounded basis search and independent proof.

    Candidate admission requires identical full permutation, strictly lower
    weighted gate cost (fixed 7 CCX, 3 SWAP, 1 CX/X), and no higher CCX count.
    Raw total gates and depth remain separately reported, not conflated with cost.
    """
    from apedp_dyn.vqc_batch_verifier import verify_reversible_synthesis
    if type(candidate_budget) is not int or not 1<=candidate_budget<=512:raise ValueError('candidate search cap')
    g=canonical(n,source);table=evaluate(n,g);a=anf(table);degree=max((j.bit_count() for j,v in enumerate(a) if v),default=0)
    options=baselines(n,g);base_name,base=min(options,key=lambda b:score(n,b[1]));best=base;best_witness=None;best_name=base_name
    attempts=[];seen=set();K=[];r=None
    K,r=translation_radical(table,n)
    if degree<=2 and (K,r)!=common_radical(a,n):raise ArithmeticError('quadratic/translation radical mismatch')
    k=n-r;kr=extend_basis([],K,k);unit=[1<<i for i in range(n)];rng=random.Random(int(digest([n,table])[:16],16));space=sorted(range(1,1<<n),key=lambda x:(x.bit_count(),x))
    # D maps radical translations to output translations (linear injective).
    translation={table[x]^table[0]:x for x in K}
    if len(translation)!=len(K):raise ArithmeticError('noninjective radical translation')
    if not r:
        patterns=[([],unit)]
    else:
        patterns=[]
        # Canonical sparse complement; subsequently randomized sparse
        # order, dense basis and output-aligned radicals. No source pattern
        # labels or validation times enter the search.
        for i in range(candidate_budget):
            pool=space[:]
            if i%3==1:rng.shuffle(pool)
            elif i%3==2:pool.sort(key=lambda x:(x.bit_count(),rng.random()))
            comp=extend_basis(kr,pool,n)[k:]
            # Nonlinear ANF coefficient directions that lie in D(K)
            # provide associated radical input vectors as target candidates.
            coeff=anf([table[linear_eval(comp,x)] for x in range(1<<r)]);qv=Counter(v for mask,v in enumerate(coeff) if mask.bit_count()>=2 and v)
            target=[translation[v] for v,f in sorted(qv.items(),key=lambda z:(-z[1],z[0])) if v in translation]
            if i%4==0:tail=kr
            elif i%4==1:tail=extend_basis([],target+K,k)
            elif i%4==2:
                rng.shuffle(target);tail=extend_basis([],target+K,k)
            else:
                poolk=K[:];rng.shuffle(poolk);tail=extend_basis([],target+poolk,k)
            patterns.append((comp,tail))
        # Always try natural input basis if K is a coordinate subspace,
        # including cases in which the source is already near optimal.
        standard_controls=[x for x in unit if x not in K];standard_targets=[x for x in unit if x in K]
        if len(standard_controls)==r:patterns.insert(0,(standard_controls,standard_targets))
    for comp,tail in patterns:
        cols=comp+tail;key=tuple(cols)
        if key in seen:continue
        if len(attempts)>=candidate_budget:break
        seen.add(key)
        try:
            cand,w=coordinate_candidate(n,table,cols,r)
            if evaluate(n,cand)!=table:raise ArithmeticError('candidate truth-table mismatch')
            m=metrics(n,cand);eligible=m['ccx']<=metrics(n,base)['ccx'] and m['weighted_cost']<metrics(n,base)['weighted_cost']
            attempts.append({'basis':cols,'status':'EXACT','metrics':m,'eligible':eligible})
            if eligible and score(n,cand)<score(n,best):best=cand;best_witness=w;best_name='radical-coordinate'
        except ValueError as e:attempts.append({'basis':cols,'status':'REJECTED','reason':str(e)})
    cert=verify_reversible_synthesis(n,g,best)
    return {'schema':'axiom.reversible-designer/v1','status':'IMPROVED' if best_name=='radical-coordinate' else 'BASELINE_RETAINED','n':n,'source':g,'selected':best,'baseline':base,'baseline_kind':base_name,'selected_kind':best_name,'source_metrics':metrics(n,g),'baseline_metrics':metrics(n,base),'selected_metrics':metrics(n,best),'baseline_alternatives':[{'name':name,'metrics':metrics(n,c)} for name,c in options],'degree':degree,'radical_dimension':len(K).bit_length()-1 if K else None,'control_rank':r,'truth_table_sha256':digest(table),'candidate_budget':candidate_budget,'attempts':attempts,'coordinate_witness':best_witness,'certificate':cert,'claim':'exact phase-free coherent permutation, no ancillas or free output relabel'}


def main(argv=None):
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--candidate-budget',type=int,default=96);a=p.parse_args(argv);s=json.loads(a.input.read_text())
    if set(s)!={'n','circuit'}:raise ValueError('input schema')
    result=synthesize(s['n'],s['circuit'],candidate_budget=a.candidate_budget);a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result['status'],result['baseline_metrics'],result['selected_metrics']);return 0

if __name__=='__main__':raise SystemExit(main())

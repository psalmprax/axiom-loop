"""Support-lattice direct phase synthesis with exact linear elimination.

Exponential in support budget; intended for low-weight standalone scaled
problems, never promoted as the full competition decoder. All operations
use X/CX/SWAP/CCX, classical-conditioned phases, and HMR cleanup.
"""
from itertools import combinations
from math import comb
from apedp_dyn.support_certificate import support_coefficients,verify_multiplicity,verify_elimination

def elimination(columns,width):
    # Rows encode coefficients of each coordinate of the error vector.
    d=len(columns);rows=[sum(((v>>q)&1)<<i for i,v in enumerate(columns)) for q in range(width)]
    ops=[]
    for i in range(d):
        pivot=next((k for k in range(i,width) if rows[k]>>i&1),None)
        if pivot is None:raise ValueError('rank-deficient support')
        if pivot!=i:rows[i],rows[pivot]=rows[pivot],rows[i];ops.append(('SWAP',i,pivot))
        for j in range(width):
            if j!=i and rows[j]>>i&1:rows[j]^=rows[i];ops.append(('CX',i,j))
    if rows!=[1<<i if i<d else 0 for i in range(width)]:raise ArithmeticError('elimination error')
    return ops

def compile_checkpoint(field,b,n,m,*,max_supports=10000,mode="pivot",scratch_budget=None):
    if n<2 or n%2 or m>field.order or b!=field.degree or mode not in ('chain','borrowed','pivot'):
        raise ValueError('invalid contract')
    width=b*n;bits=m*b;t=n//2
    if t>m:raise ValueError('support budget exceeds positions')
    coeff=support_coefficients(m,t);mult=verify_multiplicity(m,t,coeff)
    total=sum(comb(m,k) for k in range(1,t+1) if coeff[k])
    if total>max_supports:raise ValueError(f'bounded search refuses {total} support subspaces')
    if mode!='pivot':raise ValueError('only pivot supported')
    def plan(k):
        size=(n-k)*b-1 # prefix controls
        h=0
        if size-1>scratch_budget:
            hs=[i for i in range(2,size) if max(i-1,size-i+1)<=scratch_budget]
            if not hs:raise ValueError('scratch budget infeasible')
            h=min(hs)
        return h
    if scratch_budget is None:
        choices=[]
        for budget in range(1,width):
            scratch_budget=budget
            try:
                mean=sum(comb(m,k)*((n-k)*b-2+1-2**(-k*b)+max(0,plan(k)-2)) for k in range(1,t+1) if coeff[k])
            except ValueError:continue
            choices.append((mean*(width+budget)**2,budget))
        _,scratch_budget=min(choices)
    lines=[];certs=0;macros=[];magic_mean=0.0;peak=width;plans={}
    for i in range(n):
        lines.extend(f'APPEND_TO_REGISTER q{i*b+j} r{i}' for j in range(b));lines.append(f'REGISTER r{i} "S{i}"')
    for i in range(m):
        lines.extend(f'APPEND_TO_REGISTER b{i*b+j} r{n+i}' for j in range(b));lines.append(f'REGISTER r{n+i} "E{i}"')
    def gate(op,*q):lines.append(op+' '+' '.join(f'q{i}' for i in q))
    # Recursively borrowed MCX: AB then AB restores arbitrary borrowed bit.
    def mcx(c,a):
        if len(c)<=2:gate(('X','CX','CCX')[len(c)],*c,a);return
        d=next(i for i in range(width+1) if i not in c and i!=a)
        k=(len(c)+1)//2;A=c[:k];B=[d]+c[k:]
        for _ in range(2):mcx(A,d);mcx(B,a)
    for k in range(1,t+1):
        if not coeff[k]:continue
        for js in combinations(range(m),k):
            cols=[]
            for j in js:
                for p in range(b):
                    col=0
                    for i in range(n):
                        v=int(field.antilog[(int(field.log[1<<p])+j*(i+1))%field.order])
                        col|=v<<(b*i)
                    cols.append(col)
            ops=elimination(cols,width);verify_elimination(cols,width,ops);certs+=1
            for op,a,d in ops:gate(op,a,d)
            c=list(range(k*b,width))
            for q in c:gate('X',q)
            prefix=c[:-1];h=plan(k);plans[k]=h
            # Map live chain flags to physical qubits. First h-2 flags
            # are measured away, then reused for the tail. They are
            # regenerated only during the reverse pass.
            history=[];released=[];free=list(range(width,width+scratch_budget))
            def step(left,right):
                nonlocal peak
                out=free.pop(0);peak=max(peak,out+1)
                gate('CCX',left,right,out)
                return (left,right,out)
            def erase(g):
                left,right,out=g
                lines.extend((f'HMR q{out} b{bits+out-width}',f'CZ q{left} q{right} if b{bits+out-width}'))
                free.append(out);free.sort()
            a=prefix[0]
            for i,q in enumerate(prefix[1:],start=2):
                g=step(a,q);history.append(g);a=g[-1]
                if h and i==h:
                    released=history[:-1]
                    for old in reversed(released):erase(old)
                    history=history[-1:]
            if mode=='pivot':
                # Choose the first active classical mask bit as an in-place
                # parity pivot. All data wires restored, no final AND flag.
                data=list(range(k*b));mask=[j*b+p for j in js for p in range(b)]
                temp=bits+width;start=len(lines)
                for i,(dq,bi) in enumerate(zip(data,mask)):
                    lines.extend((f'BIT_STORE0 b{temp}',f'BIT_STORE1 b{temp} if b{bi}'))
                    for prev in mask[:i]:lines.append(f'BIT_STORE0 b{temp} if b{prev}')
                    lines.append(f'PUSH_CONDITION if b{temp}')
                    for j in range(i+1,len(data)):lines.append(f'CX q{data[j]} q{dq} if b{mask[j]}')
                    gate('CCZ',a,c[-1],dq)
                    for j in reversed(range(i+1,len(data))):lines.append(f'CX q{data[j]} q{dq} if b{mask[j]}')
                    lines.append('POP_CONDITION')
                macros.append(dict(start=start,end=len(lines),flags=[a,c[-1]],data=data,masks=mask,temp=temp))
                magic_mean+=len(c)-2+1-2**(-len(data))+len(released)
            else:
                for i,j in enumerate(js):
                    for p in range(b):lines.append(f'CZ q{a} q{i*b+p} if b{j*b+p}')
            for g in reversed(history[1:] if h else history):erase(g)
            if h:
                # The checkpoint output remains live. Recreate its
                # ancestors on the original wires (all now clean).
                for left,right,out in released:
                    assert out in free
                    free.remove(out);gate('CCX',left,right,out)
                erase(history[0])
                for g in reversed(released):erase(g)
            assert len(free)==scratch_budget
            for q in c:gate('X',q)
            for op,a,d in reversed(ops):gate(op,a,d)
    return lines,dict(supports=total,coefficients=coeff,multiplicities=mult,matrix_certificates=certs,mode=mode,
        toffoli_like=sum(s.startswith(('CCX ','CCZ ')) for s in lines),
        qubits=peak,scratch_budget=scratch_budget,checkpoint_by_support=plans,
        macros=macros,expected_toffoli=magic_mean if mode=='pivot' else sum(s.startswith(('CCX ','CCZ ')) for s in lines))

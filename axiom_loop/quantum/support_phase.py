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

def compile_support(field,b,n,m,*,max_supports=10000,mode='chain'):
    if n<2 or n%2 or m>field.order or b!=field.degree or mode not in ('chain','borrowed','pivot'):
        raise ValueError('invalid contract')
    width=b*n;bits=m*b;t=n//2
    if t>m:raise ValueError('support budget exceeds positions')
    coeff=support_coefficients(m,t);mult=verify_multiplicity(m,t,coeff)
    total=sum(comb(m,k) for k in range(1,t+1) if coeff[k])
    if total>max_supports:raise ValueError(f'bounded search refuses {total} support subspaces')
    lines=[];certs=0;macros=[];magic_mean=0.0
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
            if mode in ('chain','pivot'):
                prefix=c if mode=='chain' else c[:-1]
                if not prefix:raise ValueError('pivot requires two residual bits')
                a=prefix[0]
                for i,q in enumerate(prefix[1:]):
                    out=width+i;gate('CCX',a,q,out);a=out
            else:
                a=width;mcx(c,a)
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
                magic_mean+=len(c)-2+1-2**(-len(data))
            else:
                for i,j in enumerate(js):
                    for p in range(b):lines.append(f'CZ q{a} q{i*b+p} if b{j*b+p}')
            if mode in ('chain','pivot'):
                for i in reversed(range(len(prefix)-1)):
                    src=c[0] if i==0 else width+i-1;out=width+i
                    lines.extend((f'HMR q{out} b{bits+i}',f'CZ q{src} q{c[i+1]} if b{bits+i}'))
            else:mcx(c,a)
            for q in c:gate('X',q)
            for op,a,d in reversed(ops):gate(op,a,d)
    return lines,dict(supports=total,coefficients=coeff,multiplicities=mult,matrix_certificates=certs,mode=mode,
        toffoli_like=sum(s.startswith(('CCX ','CCZ ')) for s in lines),
        qubits=width+(1 if mode=='borrowed' else max((n-k)*b-(2 if mode=='pivot' else 1) for k in range(1,t+1) if coeff[k])),
        macros=macros,expected_toffoli=magic_mean if mode=='pivot' else sum(s.startswith(('CCX ','CCZ ')) for s in lines))

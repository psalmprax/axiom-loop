"""Coherent legal-domain Boolean phase synthesis with shared conjunctions.
Classical masks may be XOR-contracted before conditional phase gates.
"""
import itertools
from collections import defaultdict

def compile_terms(terms,width,mask_width,b,n,m,share=True):
    lines=[]
    for i in range(n):
        lines.extend(f'APPEND_TO_REGISTER q{i*b+j} r{i}' for j in range(b));lines.append(f'REGISTER r{i} "S{i}"')
    for i in range(m):
        lines.extend(f'APPEND_TO_REGISTER b{i*b+j} r{n+i}' for j in range(b));lines.append(f'REGISTER r{n+i} "E{i}"')
    tmp=mask_width+width
    def phase(q,mask):
        bs=[i for i in range(mask_width) if mask>>i&1]
        if len(bs)>1:
            lines.append(f'BIT_STORE0 b{tmp}')
            for i in bs:lines.append(f'BIT_INVERT b{tmp} if b{i}')
            i=tmp
        else:i=bs[0]
        lines.append(' '.join([('NEG','Z','CZ','CCZ')[len(q)]]+[f'q{k}' for k in q]+['if',f'b{i}']))
    def bits(v):return [i for i in range(width) if v>>i&1]
    pending={k:v for k,v in terms if k.bit_count()>=3}
    for k,v in terms:
        if k.bit_count()<3:phase(bits(k),v)
    peak=width;magic=0.;groups=0
    while pending:
        if share:
            # At any fixed prefix conjunction P, all degree |P|+1
            # terms cost only Clifford phases. Prefer largest savings.
            choices=defaultdict(list)
            for k in pending:
                for d in range(2,k.bit_count()):
                    for p in itertools.combinations(bits(k),d):
                        z=sum(1<<i for i in p)
                        if (k^z).bit_count()<=2:choices[z].append(k)
            def value(pair):
                z,ks=pair
                return sum(max(0,k.bit_count()-3)+.5-(.5 if (k^z).bit_count()==2 else 0) for k in ks)-(z.bit_count()-1)
            p,ks=max(choices.items(),key=value)
            if value((p,ks))<=0:p=0;ks=[next(iter(pending))]
        else:p=0;ks=[next(iter(pending))]
        if not p:
            k=ks[0];q=bits(k)
            p=sum(1<<i for i in q[:-2]) if len(q)>3 else 0
        prefix=bits(p);a=None
        if prefix:
            a=prefix[0]
            for j,q in enumerate(prefix[1:]):
                lines.append(f'CCX q{a} q{q} q{width+j}');a=width+j;magic+=1;peak=max(peak,a+1)
        for k in ks:
            q=([a] if a is not None else [])+bits(k^p)
            phase(q,pending.pop(k));magic+=.5*(len(q)==3)
        if prefix:
            for j in reversed(range(len(prefix)-1)):
                src=prefix[0] if j==0 else width+j-1
                lines.extend((f'HMR q{width+j} b{mask_width+j}',f'CZ q{src} q{prefix[j+1]} if b{mask_width+j}'))
        groups+=1
    return lines,dict(qubits=peak,expected_uniform_mask_toffoli=magic,groups=groups)

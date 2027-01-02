"""FLUX domain-aware audit. Pure-state overlap, with optional reference."""
from fractions import Fraction as F
from collections import defaultdict
from flux import LINE, catalog, parse

A = '3 | 1>0 0>1 1>2 0>1 2>1'
B = '3 | 1>2 0>1 1>2 0>1 1>0 2>1'


def span(n,generators):
    space = {0}
    for v in generators:
        if type(v) is not int or not 0<=v<1<<n:
            raise ValueError('generator')
        space |= {d^v for d in space}
        if len(space)>4096:
            raise ValueError('bounded domain')
    return sorted(space)


def fidelity(sig,generators,p=F(1,100)):
    if not isinstance(p,F) or not 0<p<F(1,2):
        raise ValueError('supply an exact rational probability between zero and one half')
    space = span(len(sig.rows),generators)
    return (1+sum((1-2*p)**sig.exposure(d) for d in space if d))/F(len(space))


def fault_order(sig,generators):
    # Independent probability computation by XOR convolution of restricted faults.
    mass = {0:1}
    for m in sig.marks:
        restricted = sum(((m&v).bit_count()%2)<<j for j,v in enumerate(generators))
        new = defaultdict(int)
        for mask,w in mass.items():
            new[mask]+=99*w
            new[mask^restricted]+=w
        mass = new
    return F(mass[0],100**len(sig.marks))


def audit():
    all_bits = (1,2,4)
    domains = [()] + [(d,) for d in range(1,8)]
    domains += [tuple(d for d in range(1,8) if (d&m).bit_count()%2==0) for m in range(1,8)]
    domains += [all_bits]
    assert len({tuple(span(3,g)) for g in domains})==16
    data = defaultdict(list)
    for k,layer in catalog(3,LINE,9,shortest_only=True):
        for sig in layer:
            for g in domains:
                assert fidelity(sig,g)==fault_order(sig,g)
            f = fidelity(sig,all_bits)
            assert f>(1+F(49,50)**(k+1))/2
            data[sig.rows].append((max(sig.spectrum()),f,k))
    conflicts = []
    for rows,vals in data.items():
        w = min(v[0] for v in vals)
        f = max(v[1] for v in vals)
        if not any((a,b)==(w,f) for a,b,k in vals):
            conflicts.append(rows)
    assert len(data)==168 and len(conflicts)==8
    print('maps / shortest signatures / disjoint objectives',len(data),sum(map(len,data.values())),conflicts)
    for code in (A,B):
        sig = parse(code)
        score = fidelity(sig,all_bits)
        if code==A:
            assert score==max(v[1] for v in data[sig.rows])
        print(code,'pair minimum',min(fidelity(sig,(d,)) for d in range(1,8)),
              'full minimum',score,float(score))
    print('diameter',max(v[2] for vals in data.values() for v in vals))


if __name__=='__main__':
    audit()

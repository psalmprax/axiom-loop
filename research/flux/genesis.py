"""Finite operation inference. Symbols are anonymous integers, rows run first."""
from collections import Counter
from functools import lru_cache


@lru_cache(maxsize=1)
def laws():
    """Enumerate all labelled associative binary tables of order four."""
    def complete(table):
        while True:
            changed = False
            for i in range(4):
                for j in range(4):
                    a = table[4*i+j]
                    if a<0:
                        continue
                    for k in range(4):
                        b = table[4*j+k]
                        if b<0:
                            continue
                        x,y = 4*a+k,4*i+b
                        if table[x]>=0 and table[y]>=0:
                            if table[x]!=table[y]:
                                return
                        elif table[x]!=table[y]:
                            table[x]=table[y]=max(table[x],table[y])
                            changed = True
            if not changed:
                break
        if -1 not in table:
            yield tuple(table)
            return
        hole = table.index(-1)
        for value in range(4):
            t = table.copy()
            t[hole] = value
            yield from complete(t)
    return tuple(complete([-1]*16))


def infer(observe,policy='active',models=None):
    pool = laws() if models is None else tuple(models)
    if not pool:
        raise ValueError('empty model class')
    log = []
    while len(pool)>1:
        counts = [Counter(t[i] for t in pool) for i in range(16)]
        choices = [i for i,c in enumerate(counts) if len(c)>1]
        if policy=='active':
            cell = min(choices,key=lambda i:(max(counts[i].values()),sum(v*v for v in counts[i].values()),i))
        elif policy=='ordered':
            cell = choices[0]
        else:
            raise ValueError('unknown selection policy')
        output = observe(*divmod(cell,4))
        pool = tuple(t for t in pool if t[cell]==output)
        log.append((cell,output,len(pool)))
        if not pool:
            raise ValueError('observations violate the proposed model')
    return pool[0],log


def refine(symbols,probes,read):
    """Choose minimax split of the largest remaining ambiguous class."""
    groups = [tuple(symbols)]
    chosen = []
    while max(map(len,groups))>1:
        def partition(p):
            out = []
            for group in groups:
                buckets = {}
                for s in group:
                    buckets.setdefault(read(s,p),[]).append(s)
                out.extend(map(tuple,buckets.values()))
            return out
        candidates = [(partition(p),p) for p in probes if p not in chosen]
        if not candidates:
            break
        parts,p = min(candidates,key=lambda pair:(max(map(len,pair[0])),sum(len(g)**2 for g in pair[0])))
        if len(parts)==len(groups):
            break
        chosen.append(p)
        groups = parts
    return chosen,groups


def lift_laws(base):
    """Assume a four-phase central extension and a positive identity representative."""
    from itertools import product
    e, = [a for a in range(4) if all(base[4*a+b]==base[4*b+a]==b for b in range(4))]
    holes = [i for i in range(16) if e not in divmod(i,4)]
    checks = [(4*a+b,4*base[4*a+b]+c,4*b+c,4*a+base[4*b+c])
              for a,b,c in product(range(4),repeat=3) if e not in (a,b,c)]
    for values in product(range(4),repeat=len(holes)):
        t = [0]*16
        for i,v in zip(holes,values):
            t[i]=v
        if all((t[i]+t[j]-t[k]-t[l])%4==0 for i,j,k,l in checks):
            yield tuple(t)


def tree_costs(pool,policy):
    if len(pool)==1:
        return [0]
    groups = []
    for i in range(16):
        bins = {}
        for t in pool:
            bins.setdefault(t[i],[]).append(t)
        if len(bins)>1:
            groups.append(list(bins.values()))
    split = groups[0] if policy=='ordered' else min(groups,key=lambda g:(max(map(len,g)),sum(len(v)**2 for v in g)))
    return [1+c for g in split for c in tree_costs(g,policy)]


def close_words(empty, alphabet, extend, observe, cap=64):
    """Infer a finite quotient by closing observations under word extension.
    The observer must respect composition. The caller must test that assumption.
    """
    words = [empty]
    names = {observe(empty):0}
    transitions = {}
    for i,word in enumerate(words):
        for letter in alphabet:
            child = extend(word,letter)
            key = observe(child)
            if key not in names:
                if len(names)>=cap:
                    raise ValueError('closure exceeded budget')
                names[key] = len(words)
                words.append(child)
            transitions[i,letter] = names[key]
    return words,transitions

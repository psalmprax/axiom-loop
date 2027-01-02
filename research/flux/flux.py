"""FLUX: a small calculus of linear maps and accumulated parity exposure."""
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Flux:
    rows: tuple
    # Sparse multiset of nonzero input parity masks, sorted with multiplicity.
    marks: tuple = ()

    def pull(self, mask):
        if type(mask) is not int or not 0<=mask<1<<len(self.rows):
            raise ValueError("mask")
        result = 0
        while mask:
            i = mask & -mask
            result ^= self.rows[i.bit_length()-1]
            mask ^= i
        return result

    def then(self, other):
        if len(self.rows)!=len(other.rows):
            raise ValueError('width mismatch')
        return Flux(tuple(map(self.pull,other.rows)),
                    tuple(sorted(self.marks+tuple(map(self.pull,other.marks)))))

    def exposure(self,d):
        if type(d) is not int or not 0<d<1<<len(self.rows):
            raise ValueError('nonzero in-range word difference required')
        return sum((m&d).bit_count()%2 for m in self.marks)

    def spectrum(self):
        if len(self.rows)>12:
            raise ValueError('enumeration capped at 12 wires')
        return tuple(self.exposure(d) for d in range(1,1<<len(self.rows)))


def recover(spectrum):
    """Integer inverse Walsh transform. Recover the multiset, not gate order."""
    size = len(spectrum)+1
    if not 4<=size<=4096 or size&(size-1) or any(type(v) is not int or v<0 for v in spectrum):
        raise ValueError("invalid exposure spectrum")
    data = [0,*spectrum]
    stride = 1
    while stride<size:
        for i in range(0,size,2*stride):
            for j in range(i,i+stride):
                a,b = data[j],data[j+stride]
                data[j],data[j+stride] = a+b,a-b
        stride *= 2
    counts = {}
    for mask in range(1,size):
        count,rem = divmod(-2*data[mask],size)
        if rem or count<0:
            raise ValueError("not a parity exposure spectrum")
        if count:
            counts[mask] = count
    return counts


def identity(n):
    if type(n) is not int or not 2<=n<=64:
        raise ValueError('width')
    return Flux(tuple(1<<i for i in range(n)))


@lru_cache(maxsize=4096)
def gate(n,a,b):
    if not (0<=a<n and 0<=b<n and a!=b):
        raise ValueError('invalid CX')
    v = list(identity(n).rows)
    v[b] ^= v[a]
    return Flux(tuple(v),(1<<b,))


def parse(program):
    # Example: 3 | 0>1 1>2
    width,terms = program.split('|')
    n = int(width)
    acc = identity(n)
    for term in terms.split():
        a,b = map(int,term.split('>'))
        acc = acc.then(gate(n,a,b))
    return acc


LINE = ((0,1),(1,0),(1,2),(2,1))


def catalog(n,edges,limit,shortest_only=False):
    # Equal signatures have identical extensions. Keep one witness per signature.
    layer = {identity(n):()}
    seen = set()
    steps = [(e,gate(n,*e)) for e in edges]
    for k in range(limit+1):
        yield k,layer
        if k==limit:
            break
        nxt = {}
        if shortest_only: seen.update(s.rows for s in layer)
        for sig,path in layer.items():
            for e,g in steps:
                new = sig.then(g)
                if new.rows not in seen:
                    nxt.setdefault(new,path+(e,))
        layer = nxt


def optimize(rows,limit=7):
    n = len(rows)
    if n!=3 or not 0<=limit<=9:
        raise ValueError('three-wire line, at most nine gates')
    best = None
    for k,layer in catalog(n,LINE,limit):
        lower = (k*4+6)//7
        if best and lower>=best[0]:
            return best,True
        for sig,path in layer.items():
            if sig.rows==rows:
                candidate = max(sig.spectrum()),k,path
                if best is None or candidate<best:
                    best = candidate
    return best,bool(best and (limit+1)*4>7*(best[0]-1))


if __name__=='__main__':
    print(optimize((3,7,5)))

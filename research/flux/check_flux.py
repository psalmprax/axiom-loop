"""Cross-check FLUX against direct evolution of word differences with no merging."""
from collections import Counter
from itertools import permutations
from flux import recover, LINE, catalog, identity, parse, optimize

def direct():
    answer = {}
    counts = Counter()
    def visit(images,errors,k):
        mapping = (images[0],images[1],images[3])
        w = max(errors)
        counts[k]+=1
        if mapping not in answer:
            answer[mapping] = {}
        answer[mapping].setdefault(k,set()).add(w)
        if k==9:
            return
        for a,b in [(0,1),(1,0),(2,1),(1,2)]:
            nxt = tuple(x ^ (((x>>a)&1)<<b) for x in images)
            # ZZ sign is different when the two output-wire difference bits disagree.
            cost = tuple(e+(((y>>a)^(y>>b))&1) for y,e in zip(nxt,errors))
            visit(nxt,cost,k+1)
    visit(tuple(range(1,8)),(0,)*7,0)
    assert sum(counts.values())==349525
    return answer


def columns(rows):
    return tuple(sum(((r>>j)&1)<<i for i,r in enumerate(rows)) for j in range(len(rows)))


def scan(n,edges,limit):
    found = {}
    for k,layer in catalog(n,edges,limit,shortest_only=n==4):
        for sig in layer:
            spec = sig.spectrum()
            if n==3:
                assert recover(spec)==Counter(sig.marks)
            assert sum(spec)==k*(1<<(n-1))
            found.setdefault(columns(sig.rows),{}).setdefault(k,set()).add(max(spec))
    return found


def summary(data):
    spread = longer = 0
    worst = 0
    for ds in data.values():
        shortest = ds[min(ds)]
        optimum = min(map(min,ds.values()))
        spread += len(shortest)>1
        longer += optimum<min(shortest)
        worst = max(worst,optimum)
    print(len(data),spread,longer,worst)
    return len(data),spread,longer,worst


if __name__=='__main__':
    a = parse('3 | 1>0 0>1 1>2 0>1 2>1')
    b = parse('3 | 1>2 0>1 1>2 0>1 1>0 2>1')
    assert a.rows==b.rows==(3,7,5)
    assert (max(a.spectrum()),max(b.spectrum()))==(5,4)
    assert parse('3 | 1>2 0>1').then(parse('3 | 1>2 0>1 1>0 2>1'))==b
    best,cert = optimize(a.rows)
    assert cert and best[:2]==(4,6)
    line = scan(3,LINE,9)
    assert line==direct()
    # Beyond 9 gates, ceil(4k/7) >= 6, so no optimum can improve.
    assert summary(line)==(168,16,6,6)
    for n,k,expected in [(3,6,(168,33)),(4,9,(20160,10065))]:
        assert summary(scan(n,tuple(permutations(range(n),2)),k))[:2]==expected

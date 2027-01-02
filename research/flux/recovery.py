"""Finite search over linear maps paired with reachable phase-fault spaces."""
from collections import Counter, defaultdict, deque


def census(n):
    if n not in (3,4):
        raise ValueError('verified search widths are three and four')
    edges = [(i,j) for i in range(n) for j in range(n) if abs(i-j)==1]
    start = tuple(1<<i for i in range(n)), (0,)
    seen = {start: ()}
    queue = deque([start])
    groups = defaultdict(list)
    while queue:
        rows,space = queue.popleft()
        path = seen[rows,space]
        groups[rows].append((len(path),len(space),path,space))
        for a,b in edges:
            mark = rows[b]
            extended = space
            if mark not in space:
                extended = tuple(sorted(space+tuple(x^mark for x in space)))
            nxt = list(rows)
            nxt[b] ^= rows[a]
            key = tuple(nxt),extended
            if key not in seen:
                seen[key] = path+((a,b),)
                queue.append(key)
    improved = {}
    for rows,paths in groups.items():
        shortest = min(paths)
        best = min(paths,key=lambda v:(v[1],v[0]))
        if shortest[1]>best[1]:
            improved[rows] = shortest,best
    return groups,improved


def output_search(n):
    # Independent state representation. Evolve images of basis vectors
    # and propagate physical output Z faults forward through each new CX.
    images = tuple(1<<i for i in range(n))
    todo = deque([(images,(0,),0)])
    found = {}
    while todo:
        images,errors,k = todo.popleft()
        if (images,errors) in found:
            continue
        found[images,errors] = k
        for a in range(n):
            for b in (a-1,a+1):
                if not 0<=b<n:
                    continue
                moved = {s^(((s>>b)&1)<<a) for s in errors}
                new = moved | {s^(1<<a)^(1<<b) for s in moved}
                cols = tuple(x^(((x>>a)&1)<<b) for x in images)
                todo.append((cols,tuple(sorted(new)),k+1))
    converted = {}
    for (images,errors),k in found.items():
        rows = tuple(sum(((v>>i)&1)<<j for j,v in enumerate(images)) for i in range(n))
        space = tuple(sorted(sum(((v&s).bit_count()%2)<<j for j,v in enumerate(images))
                             for s in errors))
        converted[rows,space] = k
    return converted


if __name__=='__main__':
    for n in (3,4):
        groups,improved = census(n)
        states = {(m,s):k for m,g in groups.items() for k,_,_,s in g}
        assert states==output_search(n)
        assert (len(groups),len(states),len(improved))=={3:(168,210,2),4:(20160,21624,80)}[n]
        print(n,len(groups),len(states),len(improved),
              Counter((a[1],b[1]) for a,b in improved.values()))

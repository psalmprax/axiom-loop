"""Fixed-layout linear synthesis on connected bidirectional CX graphs."""
from portfolio import matrix, verify


def graph(n, edges):
    if type(n) is not int or not 2 <= n <= 64:
        raise ValueError("width")
    adj = [set() for _ in range(n)]
    for a,b in edges:
        if type(a) is not int or type(b) is not int or not (0 <= a < n and 0 <= b < n and a != b):
            raise ValueError("edge")
        adj[a].add(b)
        adj[b].add(a)
    return adj


def tree(adj, live, root, reverse):
    order = [root]
    parent = {root: None}
    for v in order:
        for w in sorted(adj[v] & live, reverse=reverse):
            if w not in parent:
                parent[w] = v
                order.append(w)
    return [(v,parent[v]) for v in order[:0:-1]]


def clear(rows, pivot, branches, column):
    # Grow a connected support towards the pivot, then erase leaves.
    ops = []
    bit = 1 << pivot

    def occupied(i):
        return rows[pivot] & (1 << i) if column else rows[i] & bit

    def add(a,b):
        if column:
            for j,r in enumerate(rows):
                if r & (1 << a):
                    rows[j] ^= 1 << b
        else:
            rows[b] ^= rows[a]
        ops.append((a,b))

    for v,p in branches:
        if occupied(v) and not occupied(p):
            add(v,p)
    for v,p in branches:
        if occupied(v):
            add(p,v)
    return ops


def synthesize(n, gates, edges):
    adj = graph(n, edges)
    source = tuple(gates)
    target = matrix(n, source)
    live = set(range(n))
    if len(tree(adj, live, 0, False)) != n-1:
        raise ValueError("disconnected")
    rows = list(target)
    left, right = [], []
    while len(live)>1:
        best = None
        for i in sorted(live):
            rest = live-{i}
            if len(tree(adj, rest, min(rest), False)) != len(rest)-1:
                continue
            seen = set()
            for reverse in (False, True):
                branches = tree(adj, live, i, reverse)
                key = frozenset(branches)
                if key in seen:
                    continue
                seen.add(key)
                work = rows.copy()
                l = clear(work, i, branches, False)
                r = clear(work, i, branches, True)
                score = (len(l)+len(r),sum(x.bit_count() for x in work),i)
                if best is None or score < best[0]:
                    best = score,work,l,r
        (_,_,pivot),rows,l,r = best
        left.extend(l)
        right.extend((b,a) for a,b in r)
        live.remove(pivot)
    result = tuple(right + left[::-1])
    if all(b in adj[a] for a,b in source) and len(source)<len(result):
        result = source
    if any(b not in adj[a] for a,b in result) or verify(n,result)!=verify(n,source):
        raise ArithmeticError("routing or equivalence")
    return result


def depth(n, ops):
    layers = [0]*n
    for a,b in ops:
        layers[a] = layers[b] = max(layers[a],layers[b])+1
    return max(layers)


def compile_connected(n, gates, edges, objective="count"):
    """Search original, inverse, transpose and inverse transpose."""
    if objective not in ("count","depth"):
        raise ValueError("objective")
    source = tuple((a,b) for a,b in gates)
    links = tuple((a,b) for a,b in edges)
    candidates = []
    for swap in (False,True):
        for rev in (False,True):
            def transform(seq):
                seq = seq[::-1] if rev else seq
                return tuple((b,a) for a,b in seq) if swap else seq
            candidate = transform(synthesize(n,transform(source),links))
            if verify(n,candidate)!=verify(n,source):
                raise ArithmeticError("transform")
            candidates.append(candidate)
    def score(ops):
        pair = (len(ops),depth(n,ops))
        return pair if objective=="count" else pair[::-1]
    return min(candidates,key=score)

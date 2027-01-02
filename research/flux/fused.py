"""Find the shortest decoded output with nuisance wires b,c in either order."""
from collections import deque
from flux import identity, LINE


def search():
    initial = identity(3).rows
    todo = deque([(initial,0,())])
    seen = set()
    goals = {}
    while todo:
        rows,k,path = todo.popleft()
        if (rows,k) in seen:
            continue
        seen.add((rows,k))
        if rows in ((2,4,7),(4,2,7)):
            goals[rows,k] = path
        for a,b in LINE:
            count = k+(rows[b]&1)
            if count<=2:
                nxt = list(rows)
                nxt[b] ^= rows[a]
                todo.append((tuple(nxt),count,path+((a,b),)))
    assert set(goals)=={((2,4,7),2),((4,2,7),2)}
    assert len(goals[(2,4,7),2])==4 and len(goals[(4,2,7),2])==7
    return goals


if __name__=='__main__':
    print(search())

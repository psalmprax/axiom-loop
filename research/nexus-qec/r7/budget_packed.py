"""CPU-capped policy competition with setup/verification charged in every trial."""
import json
from time import process_time_ns as now
from collections import deque
from array import array
import statistics
import budget


def pack(rows):
    return sum(int(v)<<(4*i) for i,v in enumerate(rows))


def compact(tasks,policy,budget_ms):
    start=now()
    deadline=start+budget_ms*10**6
    root=pack(budget.IDENTITY)
    parents=array("i",[-1])*65536
    edge_id=bytearray(65536)
    parents[root]=root
    queue=deque([root])
    pairs=[(4*i,4*j) for i,j in budget.EDGES]
    completed=cost=states=0
    states=1
    for target in tasks:
        key=pack(target)
        while queue and (policy=="packed_eager" or parents[key]<0):
            if now()>=deadline:
                break
            u=queue.popleft()
            for e,(i,j) in enumerate(pairs):
                v=u^(((u>>i)&15)<<j)
                if parents[v]<0:
                    parents[v]=u
                    edge_id[v]=e
                    queue.append(v)
                    states+=1
        if now()>=deadline:
            break
        if parents[key]<0:
            raise RuntimeError("unreachable invertible map")
        word=[]
        while key!=root:
            word.append(budget.EDGES[edge_id[key]])
            key=parents[key]
        word.reverse()
        budget.verify(target,word)
        if now()>=deadline:
            break
        completed+=1
        cost+=len(word)
    return dict(policy=policy, verified=completed,total_cx=cost,states=states,cpu_ns=now()-start,
                deadline_ns=budget_ms*10**6)


def evaluate():
    methods=["eager","incremental","packed_eager","packed_incremental"]
    rows=[]
    for seed in range(9100,9112):
        tasks=budget.targets(seed)
        for policy in methods:
            result=(compact(tasks,policy,100) if policy.startswith("packed")
                    else budget.trial(tasks,policy,100))
            rows.append(dict(seed=seed,**result))
        methods=methods[1:]+methods[:1]
    totals={p:dict(median_verified=statistics.median(r["verified"] for r in rows if r["policy"]==p),
                  total_verified=sum(r["verified"] for r in rows if r["policy"]==p),
                  total_cpu_ns=sum(r["cpu_ns"] for r in rows if r["policy"]==p)) for p in methods}
    return dict(scope="fixed-policy competition including initialization, construction, independent truth-table verification; no general RSI claim",
                rows=rows,summary=totals)


if __name__=="__main__":
    print(json.dumps(evaluate(),indent=2))

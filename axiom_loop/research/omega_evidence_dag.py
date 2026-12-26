"""Small prerequisite-closed research ledger.

Evidence status and experiment outcome are separate. A blocked or rejected
experiment cannot authorize a stronger downstream admission decision.
"""
from collections import defaultdict,deque

def audit(nodes):
    ids=set(nodes);deg={};children=defaultdict(list)
    for k,node in nodes.items():
        p=node.get("requires",[])
        if len(p)!=len(set(p)) or any(x not in ids or x==k for x in p):raise ValueError("dependency")
        deg[k]=len(p)
        for x in p:children[x].append(k)
        if node["status"] not in ("verified","proxy","blocked","rejected","planned"):raise ValueError("status")
    ready=deque(sorted(k for k in nodes if deg[k]==0));order=[];admitted={}
    while ready:
        k=ready.popleft();order.append(k)
        admitted[k]=nodes[k]["status"]=="verified" and all(admitted[p] for p in nodes[k].get("requires",[]))
        for c in sorted(children[k]):
            deg[c]-=1
            if deg[c]==0:ready.append(c)
    if len(order)!=len(nodes):raise ValueError("cycle")
    return {"topological_order":order,"admitted":admitted}

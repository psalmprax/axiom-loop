"""Exact, bounded, incremental shortest paths for benign scientific graphs.

An independently checked Bellman/potential and rooted path witness proves each
answer. A conventional fresh Dijkstra is always evaluated for fair comparison.
The checkpoint is untrusted until its identity and entire proof are verified.
"""
from __future__ import annotations

import hashlib
import heapq
import json
from pathlib import Path

SCHEMA = "nexus.scientific.result.v1"
OPERATION = "optimization.shortest_paths"
CHECKPOINT_SCHEMA = "nexus.optimization.shortest_paths.checkpoint.v1"
SCOPE = "Finite directed graph, 1..512 vertices, at most 8192 unique edges, nonnegative integer weights <= 10^9; exact discrete shortest paths; no hardware claim."
MAX_V = 512
MAX_E = 8192
MAX_W = 10**9
SOURCE_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def canonical_sha256(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _integer(value: object, low: int, high: int, name: str) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low},{high}]")
    return value


def normalize_graph(graph: dict) -> dict:
    if not isinstance(graph, dict) or set(graph) != {"vertex_count", "source", "edges"}:
        raise ValueError("graph must contain exactly vertex_count,source,edges")
    n = _integer(graph["vertex_count"], 1, MAX_V, "vertex_count")
    source = _integer(graph["source"], 0, n-1, "source")
    edges = graph["edges"]
    if not isinstance(edges, list) or len(edges) > MAX_E:
        raise ValueError("edges must be a bounded JSON array")
    result = []
    seen = set()
    for entry in edges:
        if not isinstance(entry, list) or len(entry) != 3:
            raise ValueError("each edge must be [u,v,w]")
        u = _integer(entry[0], 0, n-1, "edge source")
        v = _integer(entry[1], 0, n-1, "edge destination")
        w = _integer(entry[2], 0, MAX_W, "edge weight")
        if (u,v) in seen:
            raise ValueError("duplicate directed edge")
        seen.add((u,v))
        result.append([u,v,w])
    result.sort()
    return {"vertex_count":n, "source":source, "edges":result}


def descriptor(graph: dict, checkpoint: dict | None = None) -> dict:
    g = normalize_graph(graph)
    params = dict(g)
    if checkpoint is not None:
        params["checkpoint"] = checkpoint
    return {"namespace": OPERATION, "params":params, "input_sha256":canonical_sha256(g)}


def _adj(g: dict) -> list[list[tuple[int,int]]]:
    adj = [[] for _ in range(g["vertex_count"])]
    for u,v,w in g["edges"]:
        adj[u].append((v,w))
    return adj


def _metrics() -> dict[str,int]:
    return dict(edge_relaxations=0, changed_edge_checks=0, heap_pushes=0, heap_pops=0, stale_pops=0,
                proof_edge_checks=0, proof_vertex_checks=0, checkpoint_identity_edge_checks=0)


def _relax(d: list, pred: list, heap: list, u: int, v: int, w: int, work: dict) -> None:
    if d[u] is None:
        return
    alt = d[u]+w
    if d[v] is None or alt<d[v]:
        d[v]=alt
        pred[v]=u
        heapq.heappush(heap,(alt,v))
        work["heap_pushes"]+=1


def _propagate(adj: list, d: list, pred: list, heap: list, work: dict) -> None:
    while heap:
        value,u=heapq.heappop(heap)
        work["heap_pops"]+=1
        if d[u]!=value:
            work["stale_pops"]+=1
            continue
        for v,w in adj[u]:
            work["edge_relaxations"]+=1
            _relax(d,pred,heap,u,v,w,work)


def _proof(g: dict,d: list,pred: list) -> dict:
    return {"kind":"exact-bellman-potential-and-rooted-witness.v1","input_sha256":canonical_sha256(g),"distances":d,"predecessors":pred}


def fresh(g: dict) -> tuple[dict,dict]:
    work=_metrics()
    d=[None]*g["vertex_count"]; pred=[None]*g["vertex_count"]
    d[g["source"]]=0
    heap=[(0,g["source"])]; work["heap_pushes"]=1
    _propagate(_adj(g),d,pred,heap,work)
    return _proof(g,d,pred),work


def verify_proof(graph: dict, proof: dict) -> tuple[bool,dict,str]:
    """Independent certificate checking; does not execute either search.

    Every finite label is a lower bound along all source-rooted paths by
    Bellman inequalities, and each predecessor chain realizes that label.
    An edge from a reachable to claimed-unreachable vertex is invalid.
    """
    work=_metrics()
    try:
        g=normalize_graph(graph)
        n=g["vertex_count"]; source=g["source"]
        if not isinstance(proof,dict) or set(proof)!={"kind","input_sha256","distances","predecessors"}:
            raise ValueError("invalid proof shape")
        if proof["kind"]!="exact-bellman-potential-and-rooted-witness.v1" or proof["input_sha256"]!=canonical_sha256(g):
            raise ValueError("wrong proof identity")
        d=proof["distances"]; parent=proof["predecessors"]
        if not isinstance(d,list) or not isinstance(parent,list) or len(d)!=n or len(parent)!=n:
            raise ValueError("wrong label lengths")
        if type(d[source]) is not int or d[source]!=0 or parent[source] is not None:
            raise ValueError("wrong source label")
        emap={(u,v):w for u,v,w in g["edges"]}
        # Check each predecessor equality, then independently check the rooted
        # forest with memoized marking. Zero-weight cycles are explicitly refused.
        for v in range(n):
            work["proof_vertex_checks"]+=1
            if d[v] is None:
                if parent[v] is not None:
                    raise ValueError("unreachable vertex with predecessor")
                continue
            _integer(d[v],0,(n-1)*MAX_W,"finite distance")
            if v==source:
                continue
            p=_integer(parent[v],0,n-1,"predecessor")
            w=emap.get((p,v))
            if w is None or d[p] is None or type(d[p]) is not int or d[p]+w!=d[v]:
                raise ValueError("unrealized distance")
        proven={source}
        for v in range(n):
            if d[v] is None or v in proven:
                continue
            path=set();u=v
            while u not in proven:
                work["proof_vertex_checks"]+=1
                if u in path or parent[u] is None:
                    raise ValueError("unrooted or cyclic witness")
                path.add(u);u=parent[u]
            proven.update(path)
        for u,v,w in g["edges"]:
            work["proof_edge_checks"]+=1
            if d[u] is not None and (d[v] is None or d[v]>d[u]+w):
                raise ValueError("Bellman inequality violated")
        return True,work,"verified"
    except (ValueError,TypeError,KeyError,IndexError) as exc:
        return False,work,str(exc)


def _add_work(work: dict, other: dict) -> None:
    for key,value in other.items():
        work[key]+=value


def _total(work: dict) -> int:
    # Each edge/proof/heap event is one deterministic accounting unit.
    # Stale pops are a subset of heap pops (do not double count).
    return sum(value for key,value in work.items() if key!="stale_pops")


def make_checkpoint(g: dict, proof: dict) -> dict:
    graph=normalize_graph(g)
    ok,_,why=verify_proof(graph,proof)
    if not ok:
        raise ValueError("invalid checkpoint proof: "+why)
    return {"schema":CHECKPOINT_SCHEMA,"source_sha256":SOURCE_SHA256,"input_sha256":canonical_sha256(graph),"graph":graph,"proof":proof}


def _incremental(g: dict, chk: dict) -> tuple[dict,dict]:
    work=_metrics()
    if not isinstance(chk,dict) or set(chk)!={"schema","source_sha256","input_sha256","graph","proof"}:
        raise ValueError("invalid checkpoint shape")
    if chk["schema"]!=CHECKPOINT_SCHEMA or chk["source_sha256"]!=SOURCE_SHA256:
        raise ValueError("checkpoint source/schema mismatch")
    old=normalize_graph(chk["graph"])
    if chk["input_sha256"]!=canonical_sha256(old):
        raise ValueError("checkpoint graph identity mismatch")
    if old["vertex_count"]!=g["vertex_count"] or old["source"]!=g["source"]:
        raise ValueError("unsupported vertex/source change")
    valid,validation,why=verify_proof(old,chk["proof"])
    _add_work(work,validation)
    if not valid:
        raise ValueError("old checkpoint proof rejected: "+why)
    d=chk["proof"]["distances"].copy()
    parent=chk["proof"]["predecessors"].copy()
    heap=[]
    # Both canonical edge lists are sorted, so one merge pass proves
    # monotonicity and finds the delta without building or scanning a second
    # old-edge hash table. A deletion/increase aborts the candidate.
    old_edges=old["edges"]
    index=0
    for u,v,w in g["edges"]:
        work["changed_edge_checks"]+=1
        edge=(u,v)
        old_edge=tuple(old_edges[index][:2]) if index<len(old_edges) else None
        if old_edge is not None and old_edge<edge:
            raise ValueError("unsupported edge deletion")
        if old_edge==edge:
            old_w=old_edges[index][2]
            index+=1
            if w>old_w:
                raise ValueError("unsupported edge weight increase")
            changed=w<old_w
        else:
            changed=True
        if changed:
            work["edge_relaxations"]+=1
            _relax(d,parent,heap,u,v,w,work)
    if index!=len(old_edges):
        raise ValueError("unsupported edge deletion")
    _propagate(_adj(g),d,parent,heap,work)
    return _proof(g,d,parent),work


def _result(graph: dict | None, proof: dict | None, backend: str, verified: bool, status: str, metrics: dict) -> dict:
    return {"schema":SCHEMA,"operation":OPERATION,"source_sha256":SOURCE_SHA256,"backend":backend,
            "scope":SCOPE,"verified":verified,"status":status,"metrics":metrics,
            "exact_result":None if proof is None else {"input_sha256":proof["input_sha256"],"distances":proof["distances"],"predecessors":proof["predecessors"]},
            "proof":proof}


def run_operation(request: dict) -> dict:
    try:
        if not isinstance(request,dict) or set(request)!={"namespace","params","input_sha256"} or request["namespace"]!=OPERATION:
            raise ValueError("invalid operation descriptor")
        params=request["params"]
        if not isinstance(params,dict) or set(params)-{"vertex_count","source","edges","checkpoint"}:
            raise ValueError("unsupported params")
        graph=normalize_graph({k:params[k] for k in ("vertex_count","source","edges")})
        if request["input_sha256"]!=canonical_sha256(graph):
            raise ValueError("input identity mismatch")
    except (ValueError,TypeError,KeyError) as exc:
        return _result(None,None,"none",False,"invalid_input",{"reason":str(exc)})
    baseline,basework=fresh(graph)
    baseok,baseverify,why=verify_proof(graph,baseline)
    _add_work(basework,baseverify)
    metrics={"work_unit_definition":"one edge/heap/proof/identity examination; stale pops included in heap_pops only; excludes JSON parse/serialization and wall time",
             "baseline":basework,"baseline_total_work":_total(basework),"baseline_verified":baseok}
    if not baseok:
        return _result(graph,None,"none",False,"verification_failure",{**metrics,"reason":why})
    if "checkpoint" not in params:
        return _result(graph,baseline,"fresh-dijkstra",True,"baseline",metrics)
    try:
        candidate,cwork=_incremental(graph,params["checkpoint"])
    except (ValueError,TypeError,KeyError,IndexError) as exc:
        return _result(graph,baseline,"fresh-dijkstra",True,"baseline_retained",
                       {**metrics,"checkpoint_status":"rejected_or_unsupported","reason":str(exc)})
    candok,cverify,cwhy=verify_proof(graph,candidate)
    _add_work(cwork,cverify)
    matches=candok and candidate["distances"]==baseline["distances"]
    metrics.update(candidate=cwork,candidate_total_work=_total(cwork),candidate_verified=candok,
                   exact_distance_match=matches,checkpoint_status="verified_monotone",
                   candidate_solver_work=sum(cwork[k] for k in ("edge_relaxations","heap_pushes","heap_pops")),
                   baseline_solver_work=sum(basework[k] for k in ("edge_relaxations","heap_pushes","heap_pops")))
    work_advantage=matches and _total(cwork)<_total(basework)
    metrics.update(candidate_work_advantage=work_advantage,
                   candidate_backend="incremental-dijkstra",
                   runtime_admission="not_established")
    # Deterministic work superiority is useful research evidence, but is not
    # a runtime or storage win. Full-overhead paired measurements currently
    # favor fresh Dijkstra, so keep its independently verified result as the
    # execution incumbent even when the candidate saves counted operations.
    reason=cwhy if not candok else ("lower counted work, no verified end-to-end runtime advantage" if work_advantage else "no strict total-work advantage")
    return _result(graph,baseline,"fresh-dijkstra",True,"baseline_retained",{**metrics,"reason":reason})


def main() -> None:
    import sys
    try:
        request=json.load(sys.stdin)
        result=run_operation(request)
    except (ValueError,TypeError) as exc:
        result=_result(None,None,"none",False,"invalid_input",{"reason":str(exc)})
    print(json.dumps(result,sort_keys=True,allow_nan=False))
    if not result["verified"]:
        raise SystemExit(2)


if __name__=="__main__":
    main()


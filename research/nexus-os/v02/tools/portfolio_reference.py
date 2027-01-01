"""Actual integrated host router replay, fresh unseen arithmetic/graph/QEC/tensor."""
import importlib.util,json,random,tempfile,copy,os,argparse
from pathlib import Path
from axiom_loop.nexusq import scientific_dispatch as router
from axiom_loop.nexusq import scientific_portfolio as m
parser=argparse.ArgumentParser();parser.add_argument("--native-dir",type=Path,required=True);parser.add_argument("--output-dir",type=Path,required=True);args=parser.parse_args();native=args.native_dir.resolve();args.output_dir.mkdir(parents=True,exist_ok=True)
rng=random.Random(9202701);xs=rng.sample(range(21,300),48)
rows=[[x,5*x*x+2] for x in xs]
problems=[
("equations","discovery.implicit_polynomial",{"degree":2,"max_scope":2,"observations":rows[:21],"adjudication":rows[21:30],"forward":rows[30:39],"replication":rows[39:]}),
("paths","optimization.shortest_paths",{"vertex_count":4,"source":0,"edges":[[0,2,11],[2,3,1],[0,1,3],[1,2,2]]}),
("tensor","gtc.matrix_exact",{"weights":[[1,2,-1],[2,4,-2],[1,0,3]],"inputs":[[2,1,-1],[1,2,3],[0,-1,4],[4,2,0],[2,0,2]]}),
("qec","qec.exact_span_map",{"detector_bits":6,"logical_bits":1,"locations":[[16,[[1,1],[65,1]]],[16,[[2,1],[66,1]]],[16,[[3,1],[64,1]]]],"seed":9202701,"shots":256}),
]
req={"schema":m.REQUEST,"operations":[{"id":key,"request":router.descriptor(op,params)} for key,op,params in problems]}
(args.output_dir/"portfolio-request.json").write_bytes(router.canonical(req)+b"\n")
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    r1=m.run(req,root,max_jobs=2,rounds=2,native_dir=native);assert r1["verified"] and r1["metrics"]["fresh_router_calls"]==2
    r2=m.run(req,root,max_jobs=2,rounds=2,native_dir=native);assert r2["verified"] and r2["metrics"]["fresh_router_calls"]==2
    # Match independent known results rather than merely trusting output shape.
    state=m.read_state(root/"portfolio.json")
    assert state["entries"]["paths"]["incumbent"]["exact_result"]["distances"]==[0,3,5,6]
    w=problems[2][2]["weights"];i=problems[2][2]["inputs"]
    assert state["entries"]["tensor"]["incumbent"]["exact_result"]==[[sum(a*b for a,b in zip(row,x)) for row in w] for x in i]
    assert state["entries"]["equations"]["incumbent"]["metrics"]["admitted"]>=1
    r3=m.run(req,root,max_jobs=4,rounds=2,native_dir=native);assert r3["verified"] and r3["metrics"]["replay_router_calls"]==4 and r3["metrics"]["promoted_reuse"]==1
    r4=m.run(req,root,max_jobs=4,rounds=2,native_dir=native);assert r4["status"]=="no_new_work" and r4["metrics"]["attempted"]==0
    before=m.read_state(root/"portfolio.json");child=root/"equations.child.json";saved=child.read_bytes()
    child.write_bytes(b'{}')
    r5=m.run(req,root,max_jobs=1,rounds=3,native_dir=native);assert not r5["verified"] and r5["metrics"]["refused"]==1
    after=m.read_state(root/"portfolio.json");assert before["entries"]["equations"]["incumbent"]==after["entries"]["equations"]["incumbent"] and after["entries"]["equations"]["history"][-1]["decision"]=="refused_retained_incumbent"
    child.write_bytes(saved)
    # A stale input cannot silently migrate or overwrite the old ledger.
    stale=copy.deepcopy(req);stale["operations"][1]["request"]["params"]["edges"][0][2]+=1;stale["operations"][1]["request"]=router.descriptor("optimization.shortest_paths",stale["operations"][1]["request"]["params"])
    stable=(root/"portfolio.json").read_bytes()
    try:m.run(stale,root,max_jobs=1,native_dir=native);raise AssertionError("stale accepted")
    except ValueError:pass
    assert (root/"portfolio.json").read_bytes()==stable
    wrong=json.loads(stable);wrong["entries"]["paths"]["incumbent"]["exact_result"]["distances"][1]+=1;router.atomic_json(root/"portfolio.json",wrong)
    try:m.run(req,root,max_jobs=1,native_dir=native);raise AssertionError("tamper accepted")
    except ValueError:pass
    (root/"portfolio.json").write_bytes(stable)
    for result in [r1,r2,r3,r4,r5]:print(result["metrics"])
    (args.output_dir/"portfolio-checkpoint.json").write_bytes(stable)
    (args.output_dir/"portfolio-child-checkpoint.json").write_bytes(saved)
    (args.output_dir/"portfolio-receipt.json").write_text(json.dumps({"schema":"nexus.portfolio-test.v1","fresh":r1["metrics"]["fresh_router_calls"]+r2["metrics"]["fresh_router_calls"],"replays":r3["metrics"]["replay_router_calls"],"promotions":r3["metrics"]["promoted_reuse"],"rollback":True,"stale_refused":True,"tamper_refused":True,"all_rounds":[r1,r2,r3,r4,r5]},indent=2)+"\n")
neg=0
for bad in [
    {"schema":m.REQUEST,"operations":[]},
    {"schema":m.REQUEST,"operations":[{"id":"../x","request":req["operations"][0]["request"]}]},
    {"schema":m.REQUEST,"operations":[req["operations"][0]]*2},
    {"schema":m.REQUEST,"operations":[{"id":"evil","request":router.descriptor("recursive.improvement",{"max_jobs":1})}]},
    {"schema":m.REQUEST,"operations":[{"id":"evil","request":router.descriptor("untrusted.path",{})}]},
    {"schema":m.REQUEST,"operations":[{"id":"evil","request":{**req["operations"][0]["request"],"input_sha256":"0"*64}}]},
]:
    try:m.validate(bad);raise AssertionError("hostile portfolio descriptor accepted")
    except ValueError:neg+=1
r=json.loads((args.output_dir/"portfolio-receipt.json").read_text());r["invalid_request_controls"]=neg;(args.output_dir/"portfolio-receipt.json").write_text(json.dumps(r,indent=2)+"\n")
print("invalid descriptor refusals",neg)

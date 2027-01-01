"""Actual R9 parent + copy-on-write R10 independent-process replay."""
import argparse,copy,hashlib,json,random,tempfile,subprocess,sys
from pathlib import Path
from axiom_loop.nexusq import scientific_dispatch as router
from axiom_loop.nexusq import scientific_portfolio as portfolio

p=argparse.ArgumentParser();p.add_argument("--native-dir",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--lineage-source",type=Path,default=Path(__file__).resolve().parents[4]/"axiom_loop/nexusq/scientific_lineage.py");a=p.parse_args()
rng=random.Random(102027013);xs=rng.sample(range(21,400),48);rows=[[x,8*x*x-3] for x in xs]
arms=[
("equations","discovery.implicit_polynomial",{"degree":2,"max_scope":2,"observations":rows[:21],"adjudication":rows[21:30],"forward":rows[30:39],"replication":rows[39:]}),
("paths","optimization.shortest_paths",{"vertex_count":4,"source":0,"edges":[[0,2,13],[2,3,2],[0,1,6],[1,2,1]]}),
("tensor","gtc.matrix_exact",{"weights":[[2,1,-1],[4,2,-2],[1,1,4]],"inputs":[[2,1,-1],[1,2,3],[0,-1,4],[4,2,0],[2,0,2]]}),
("qec","qec.exact_span_map",{"detector_bits":6,"logical_bits":1,"locations":[[16,[[1,2],[65,1]]],[16,[[2,1],[66,1]]],[16,[[3,1],[64,2]]]],"seed":102027013,"shots":256})]
q={"schema":portfolio.REQUEST,"operations":[{"id":key,"request":router.descriptor(op,params)} for key,op,params in arms]}
def hashes(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}
with tempfile.TemporaryDirectory() as td:
    t=Path(td);parent=t/"r9";dst=t/"r10";req=t/"request.json";req.write_bytes(router.canonical(q))
    first=portfolio.run(q,parent,max_jobs=4,rounds=1,native_dir=a.native_dir)
    assert first["verified"] and first["metrics"]["fresh_router_calls"]==4
    before=hashes(parent)
    old=portfolio.read_state(parent/"portfolio.json")
    assert old["entries"]["paths"]["incumbent"]["exact_result"]["distances"]==[0,6,7,9]
    w=arms[2][2]["weights"];i=arms[2][2]["inputs"]
    assert old["entries"]["tensor"]["incumbent"]["exact_result"]==[[sum(x*y for x,y in zip(row,inp)) for row in w] for inp in i]
    code=[sys.executable,str(a.lineage_source.resolve()),"--input",str(req),"--destination",str(dst),"--rounds","2","--max-jobs","2","--native-dir",str(a.native_dir.resolve())]
    one=t/"one.json";two=t/"two.json";three=t/"three.json"
    r1=subprocess.run(code+["--parent",str(parent),"--output",str(one)],capture_output=True,text=True)
    assert r1.returncode==2 and one.exists(),r1.stderr
    x=json.loads(one.read_text());assert not x["verified"] and x["portfolio_run"]["metrics"]["replay_router_calls"]==2
    r2=subprocess.run(code+["--output",str(two)],capture_output=True,text=True)
    assert r2.returncode==0,r2.stderr
    y=json.loads(two.read_text());assert y["verified"] and y["portfolio_run"]["metrics"]["replay_router_calls"]==2
    r3=subprocess.run(code+["--output",str(three)],capture_output=True,text=True)
    assert r3.returncode==0,r3.stderr
    z=json.loads(three.read_text());assert z["status"]=="already_verified_lineage" and not z["fresh_verification_this_invocation"] and z["portfolio_run"]["metrics"]["attempted"]==0
    assert hashes(parent)==before
    for name in before:
        if not name.endswith(".lock"):assert hashlib.sha256((dst/"origin"/name).read_bytes()).hexdigest()==before[name]
    controls={}
    def refuse(label):
        out=t/(label+".json");r=subprocess.run(code+["--output",str(out)],capture_output=True,text=True);assert r.returncode!=0 and not out.exists(),(label,r.stderr);controls[label]=True
    child=dst/"active/equations.child.json";saved=child.read_bytes();child.write_bytes(b'{}');refuse("child_tamper");assert child.read_bytes()==b'{}';child.write_bytes(saved)
    origin_file=dst/"origin/portfolio.json";saved=origin_file.read_bytes();origin_file.write_bytes(b'{}');refuse("origin_tamper");origin_file.write_bytes(saved)
    state=dst/"active/portfolio.json";saved=state.read_bytes();s=json.loads(saved);s["entries"]["equations"]["history"][0]["decision"]="retained_verified_incumbent";s["seal"]=router.digest({k:v for k,v in s.items() if k!="seal"});router.atomic_json(state,s);refuse("history_prefix_tamper");state.write_bytes(saved)
    q2=copy.deepcopy(q);q2["operations"][1]["request"]["params"]["edges"][0][2]+=1;q2["operations"][1]["request"]=router.descriptor("optimization.shortest_paths",q2["operations"][1]["request"]["params"]);req.write_bytes(router.canonical(q2));refuse("stale_plan");req.write_bytes(router.canonical(q))
    assert hashes(parent)==before
    a.output.write_text(json.dumps({"schema":"nexus.r10.lineage-reference.v1","fresh_parent_calls":first["metrics"]["fresh_router_calls"],"actual_new_processes":3,"real_child_replays":4,"promotion_count":x["portfolio_run"]["metrics"]["promoted_reuse"]+y["portfolio_run"]["metrics"]["promoted_reuse"],"parent_bytes_preserved":True,"controls":controls,"rounds":[x,y,z]},indent=2)+"\n")
print(a.output.read_text()[:1000])

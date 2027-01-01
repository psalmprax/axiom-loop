"""NEXUS-QOS exact shared problem contract using the frozen NEXUS ABI."""
from pathlib import Path
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
LOOP=ROOT/"qos-repo" if (ROOT/"qos-repo/axiom_loop/nexus/contract.py").is_file() else ROOT
sys.path.insert(0,str(LOOP))
from axiom_loop.nexus import contract as c
from axiom_loop.nexus.ledger import Ledger
PINS={"axiom-loop":"91fe28bb09c20a22acb2413d4f656a30fd34bdf4","axiom-gtc":"eed94a2069f0011530ac3030bf68c30ec777ab29","non-neural-program-search":"e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7","science":"c21bfb37d480104425bac447fd7571a894779f3b","mag-grav":"5db5b2cf60a8163d654f2ae66f63d21e70e7e4fc"}
R4="1fc0192c801409d2ca037194101512ddeb427792"
ROLES={"loop":"axiom-loop","gtc":"axiom-gtc","scientia":"non-neural-program-search","apedp":"science","mag":"mag-grav"}
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):return sha(Path(p).read_bytes())
def git_blob(repo,rev,path):
    return subprocess.check_output(["git","-C",str(repo),"show",f"{rev}:{path}"],stderr=subprocess.DEVNULL)
def git_source(slug,path,rev=None):
    if slug not in PINS and slug!="axiom-loop":raise ValueError("unapproved repository slug")
    revision=rev or PINS[slug]
    repo=LOOP if slug=="axiom-loop" else ROOT/"qos-nexus/repos"/slug
    raw=git_blob(repo,revision,path)
    actual=Path(repo)/path
    if actual.is_file()and actual.read_bytes()!=raw:raise ValueError("checked-out source differs from exact Git blob")
    return c.validate_source({"repository":"psalmprax/"+slug,"revision":revision,"path":path,"sha256":sha(raw)})
def baseline_sources():
    paths=["qos-r4/engine/results/10m-integrated.json","qos-r4/audit/offset-independent.json","qos-r2/phase/10m-chart.json","qos-r2/tensor/receipt-rank2.json","qos-r2/stabilizer/balanced10m-x.json","qos-r3/qec/receipt.json"]
    return [git_source("axiom-loop",p,R4) for p in paths]
def build():
    b=baseline_sources()
    arithmetic=json.loads(git_blob(LOOP,R4,b[0]["path"]))
    data={"schema":"nexus-qos-campaign/1","stage_pins":PINS,"loop_r4_revision":R4,"qubits":10000000,
          "workloads":{"arith":{"semantic_scope":"arbitrary dirty reversible Boolean arithmetic in disjoint offsets","templates":arithmetic["candidate_hashes"],"offset_tiles":100,"gate_count":arithmetic["gates"],"toffoli_like":arithmetic["toffoli_like"],"layout_sha256":arithmetic["layout_sha256"],"artifact_sha256":b[0]["sha256"]},
                       "phase":{"semantic_scope":"exact structured all-zero preparation; not generic unitary","cubic_tiles":50000,"baseline_source":b[2]["sha256"]},
                       "tensor":{"semantic_scope":"exact connected phase-state contiguous MPS chart","bond":2,"baseline_source":b[3]["sha256"]},
                       "ghz":{"semantic_scope":"ideal stabilizer preparation and basis measurement","pair_depth":24,"baseline_source":b[4]["sha256"]},
                       "qec":{"semantic_scope":"independent phenomenological memory noise p=1/1000, ideal gates/reset; no physical gate guarantee","union_target":c.rational(1,2000),"distance":13,"modeled_physical_qubits":3370000000,"baseline_source":b[5]["sha256"]}},
          "work_ownership":{"scientia":"candidate discovery","gtc":"arithmetic compilation","apedp":"independent exact semantics","mag":"generic uncertainty and metrology","geometry":"structured chart discovery","native":"literal candidate replay","loop":"coordination and admission"}}
    problem=c.make_problem(domain="mixed",inputs=data,objective="verified Pareto improvement of the frozen 10M QOS workload classes",assumptions=["fixed workload semantics and ordered interface","disjoint arithmetic offsets; structured preparations separately scoped","no general quantum hardware or arbitrary-state claim"],units={"qubits":[0]*7,"gate_count":[0]*7,"toffoli_like":[0]*7},constraints=["distinct source repositories and implementation bytes for independent receipts","raw evidence content IDs must match","all changes independently verified; no incumbent regression","do not conflate modeled memory error with physical gate error"],provenance=b)
    return problem
if __name__=="__main__":
    p=build()
    (ROOT/"qos-nexus/campaign.json").write_bytes(c.canonical_bytes({"problem":p,"problem_id":c.content_id(p)}))
    print(c.content_id(p))

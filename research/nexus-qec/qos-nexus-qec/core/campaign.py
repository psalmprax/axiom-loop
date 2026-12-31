"""Versioned exact NEXUS-QOS QEC campaign; separate proof and noise contracts."""
from pathlib import Path
import sys,json,hashlib,subprocess
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[2]
LOOP=ROOT/"qos-repo" if (ROOT/"qos-repo/axiom_loop/nexus/contract.py").is_file() else ROOT
sys.path.insert(0,str(LOOP))
from axiom_loop.nexus import contract as c
from axiom_loop.nexus.ledger import Ledger
PINS={"axiom-loop":"91fe28bb09c20a22acb2413d4f656a30fd34bdf4","axiom-gtc":"eed94a2069f0011530ac3030bf68c30ec777ab29","non-neural-program-search":"e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7","science":"c21bfb37d480104425bac447fd7571a894779f3b","mag-grav":"5db5b2cf60a8163d654f2ae66f63d21e70e7e4fc"}
BASE="f5d3ef57b34aee0eddc62b1383a4d70b3d7f1360"
D=ROOT/"qos-nexus-qec"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def source(slug,path,rev=None):
    ref=rev or PINS[slug];repo=LOOP if slug=="axiom-loop" else ROOT/"qos-nexus/repos"/slug
    raw=subprocess.check_output(["git","-C",str(repo),"show",ref+":"+path])
    if (repo/path).is_file() and (repo/path).read_bytes()!=raw:raise ValueError("checked out source mismatch")
    return c.validate_source({"repository":"psalmprax/"+slug,"revision":ref,"path":path,"sha256":hashlib.sha256(raw).hexdigest()})
def build():
    ps=["qos-r3/qec/receipt.json","qos-r3/qec/w10m.json","qos-nexus/results/incumbent.json","qos-nexus/results/integration-receipt.json"]
    prov=[source("axiom-loop",p,BASE)for p in ps]
    r=json.loads(subprocess.check_output(["git","-C",str(LOOP),"show",BASE+":"+ps[0]]))
    b=r["runs"]["w10m_resume"]["incumbent"];b100=r["runs"]["w100k_resume"]["incumbent"]
    frac=lambda x:c.rational(Fraction(x).numerator,Fraction(x).denominator)
    fields={"schema":"nexus-qos-qec/1","stage_pins":PINS,"loop_base_revision":BASE,"target_logical_width":10000000,
        "baseline":{"100000":{"distance":b100["args"]["distance"],"modeled_data_and_syndrome_qubits":b100["modeled_physical_qubits"],"joint_memory_upper":frac(b100["joint_upper"]),"per_logical":b100["physical_per_logical"]},
          "10000000":{"distance":b["args"]["distance"],"modeled_data_and_syndrome_qubits":b["modeled_physical_qubits"],"joint_memory_upper":frac(b["joint_upper"]),"per_logical":b["physical_per_logical"]}},
        "target_joint_upper":c.rational(1,2000),
        "phenomenological":{"data_X":c.rational(1,1000),"data_Z":c.rational(1,1000),"readout":c.rational(1,1000),"gates":c.rational(0),"reset":c.rational(0),"independent_faults":True,"rounds":"distance","metric":"separate X/Z memory union","decoder":"cardinality-first MWPM independent random secondary integer weights"},
        "separate_contracts":["circuit_level_depolarizing_with_readout_and_idle","ideal_syndrome_independent_data_only","distance_or_rate_certificate_without_noise","finite empirical decoder panel"],
        "owners":["bound","circuit","geometry","rate-bound","discovery","audit","loop"]}
    return c.make_problem(domain="mixed",inputs=fields,objective="Reduce logical memory error or full declared resource footprint without regressing the other under the same verified noise and recovery contract.",assumptions=["fixed width and joint error probability units","model is not hardware evidence","separate noise contracts not directly Pareto-comparable"],units={"probability":[0]*7,"qubits":[0]*7},constraints=["verified source matrix and independent proof","same metric and noise for promotion; new model is separate","empirical confidence intervals cannot be extrapolated to 10M guarantee without rigorous argument","actual agent/trial count distinct from analytical coverage"],provenance=prov)
def init():
    D.mkdir(exist_ok=True);p=build();pid=c.content_id(p)
    (D/"campaign.json").write_bytes(c.canonical_bytes({"problem_id":pid,"problem":p}))
    out=D/"results";out.mkdir(exist_ok=True)
    with Ledger(out/"campaign.sqlite",budget=7)as db:
        b=db.evidence("loop-frozen-qec",{"problem_id":pid,"baseline":p["inputs"]["baseline"]})
        claims={}
        for i,k in enumerate(p["inputs"]["owners"]):
            db.register_unit(i,{"problem_id":pid,"role":k,"unit":"one specialist receipt, not computational operations"},1,exclusion_key=pid+":"+k)
            r=db.get_unit(i)
            claims[k]=db.claim(i,k,3600000)if r["state"]=="pending"else {"unit_id":i,"worker":k,"fence":r["fence"],"complete":r["state"]=="done"}
        a={"problem_id":pid,"baseline_evidence_id":b,"claims":claims,"tip":db.tip()}
    (out/"claims.json").write_bytes(c.canonical_bytes(a));return pid
if __name__=="__main__":print(init())

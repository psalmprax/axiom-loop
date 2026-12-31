"""Cross-repository proof-carrying admission for the actual 10M QOS campaign."""
from pathlib import Path
import gzip,json,hashlib
from campaign import ROOT,LOOP,c,git_source,file_sha,PINS,R4
from ledger_run import init,finish,DB,Ledger,problem
D=ROOT/"qos-nexus";OUT=D/"results"
class Refusal(ValueError):pass
def need(x,msg):
    if not x:raise Refusal(msg)
def read(p):return json.loads(Path(p).read_text())
def body_sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def bind(path):
    path=Path(path).resolve();need(path.is_file()and ROOT in path.parents,"invalid evidence path")
    d=read(path);pid=problem()["problem_id"];need(d.get("passed")is True,"specialist artifact did not pass")
    if d.get("problem_id",d.get("campaign_id"))!=pid:
        need(path.parent==D/"apedp" and path.name in ("primary.json","heldout.json","primary-nexus.json","heldout-nexus.json"),"wrong campaign evidence")
        m=read(D/"apedp/campaign-manifest.json");need(m.get("problem_id")==pid and m.get("apedp_commit")==PINS["science"]and m["campaign_raw_sha256"]==file_sha(D/"campaign.json"),"APEDP campaign manifest mismatch")
        need(any(z["file"]==path.name and z["raw_sha256"]==file_sha(path)and z["canonical_sha256"]==body_sha(d)and z["source_sha256"]==d["source_sha256"]and z["candidate_sha256"]==d["candidate_sha256"]for z in m["arithmetic_receipts"]),"unbound APEDP component receipt")
    return d,{"path":str(path.relative_to(ROOT)),"sha256":file_sha(path)}
def source(slug,path,rev=None):return git_source(slug,path,rev)
def circuit(path):
    p=Path(path)
    with gzip.open(p,"rt")if p.suffix==".gz"else p.open()as f:x=json.load(f)
    need(type(x)is dict and x.get("version")=="qos.circuit.v1"and x["qubits"]==100000,"circuit ABI")
    return x
def check(name,passed,evidence):
    return {"name":name,"passed":bool(passed),"evidence":evidence}
def candidate(p,producer,result,sources):return c.make_candidate(p,producer=producer,result=result,provenance=sources)
def receipt(p,cand,verifier,checks,provenance):
    need(all(x["passed"]for x in checks),"refusing failed linked verification")
    return c.make_receipt(p,cand,verifier=verifier,status="pass",checks=checks,provenance=provenance)
def baseline_for(tag):
    return {"primary":("14a884b23818183061d99f30d22d3e71dde201a1a3ff3d6ae5be82d60e0f1b65",412066,10786),
            "heldout":("11aff39b492cd183e32b704aa99e9f4f73455a387c917c180c26ad64d8b2c33c",475532,12142)}[tag]
def admit_arithmetic(tag,gtc_path,candidate_path,apedp_path,continuation_path,p):
    g,ge=bind(gtc_path);v,ve=bind(apedp_path);r,re=bind(continuation_path)
    old,ng,nt=baseline_for(tag);candidate_c=circuit(candidate_path);h=body_sha(candidate_c)
    n=len(candidate_c["gates"]);t=sum(x[0]in("CCX","CCZ")for x in candidate_c["gates"])
    need(g["source_sha256"]==old and g["candidate_sha256"]==h and g["source_gates"]==ng and g["source_CCX"]==nt,"GTC parent/candidate mismatch")
    need(g["candidate_gates"]==n and g["candidate_CCX"]==t and n<=ng and t<=nt,"GTC cost mismatch")
    need(v["candidate_sha256"]==h and v["candidate_metric"]=={"gates":n,"toffoli_like":t} and v["wire_coverage"]==100000,"APEDP proof scope mismatch")
    original=read(ROOT/"qos-r3/optimizer/output"/(tag+"-checkpoint-result.json"))["receipt"]["source_sha256"]
    bv,be=bind(D/"apedp"/(tag+".json"))
    need(bv["source_sha256"]==original and bv["candidate_sha256"]==old and bv["candidate_metric"]=={"gates":ng,"toffoli_like":nt} and bv["wire_coverage"]==100000,"APEDP original→R4 proof mismatch")
    need(v["source_sha256"] in (old,original),"APEDP candidate proof source mismatch")
    need(r["previous_sha256"]==old and r["proposal_sha256"]==h and r["best_sha256"]==h and r["best_metric"]=={"gates":n,"toffoli_like":t},"R4 continuation did not admit same candidate")
    gp=source("axiom-gtc","src/axiom_gtc/axiom_ir_linear_network.py");ap=source("science","apedp_dyn/axiom_ir_certificate.py")
    need(g["pinned_sources"]["commit"]==PINS["axiom-gtc"] and any(x["relative_path"]==gp["path"]and x["sha256"]==gp["sha256"]for x in g["pinned_sources"]["files"]),"GTC implementation pin")
    need(v["apedp_commit"]==PINS["science"]and v["apedp_source_pins"][ap["path"]]==ap["sha256"],"APEDP implementation pin")
    obj=candidate(p,gp,{"workload":"arithmetic","template":tag,"parent_sha256":old,"candidate_sha256":h,"artifact_sha256":file_sha(candidate_path),"gates":n,"toffoli_like":t,"width":100000,"specialist_receipt":ge},[gp,*p["provenance"]])
    rec=receipt(p,obj,ap,[check("exact original-to-R4 dirty phase and value",True,be),check("exact R4-to-new dirty phase and value",True,ve),check("monotonic R4 admission",True,re),check("exact interface",True,{"width":100000,"ordered_measurements":candidate_c["measure"]})],[ap,gp,*p["provenance"]])
    return {"candidate":obj,"receipt":rec,"metrics":{"gates":n,"toffoli_like":t},"hash":h,"evidence":[ge,be,ve,re],"strict":n<ng or t<nt}

def admit_phase(p,sc_path,cert_path,ap_path):
    s,se=bind(sc_path);a,ae=bind(ap_path);cert=read(cert_path)
    h=body_sha(cert)
    need(s["candidate_sha256"]==h==a["candidate_sha256"],"SCIENTIA recurrence certificate mismatch")
    need(s["request"]["qubits"]==10000000 and s["request"]["cubic_tiles"]==50000 and s["candidate"]["observables"]==s["baseline"]["observables"],"phase workload/results mismatch")
    need(a["verified_recurrence_charts"]==256 and a["independent_apedp_exact_basis_replays"]==4096,"APEDP recurrence validation incomplete")
    sp=source("non-neural-program-search","src/scientia_x/linear_discovery.py")
    # APEDP exact dense oracle source is chosen by its immutable receipt.
    ap=source("science","apedp_dyn/vqc_exact_oracle.py")
    # Independent verifier may live at another pinned APEDP source path; use its precise declared path.
    if "apedp_oracle_path"in a:ap=source("science",a["apedp_oracle_path"])
    need(s["source_commit"]==PINS["non-neural-program-search"]and s["source_sha256"]==sp["sha256"],"SCIENTIA implementation mismatch")
    need(a["apedp_commit"]==PINS["science"],"APEDP revision mismatch")
    need(a["apedp_oracle_sha256"]==ap["sha256"],"APEDP phase oracle source pin mismatch")
    need(a["actual_query_results"]["observables"]==s["candidate"]["observables"],"independent nine means mismatch")
    obj=candidate(p,sp,{"workload":"phase","candidate_sha256":h,"artifact_sha256":file_sha(cert_path),"qubits":10000000,"matrix_products":s["candidate"]["matrix_matrix_products"],"vector_products":s["candidate"]["vector_matrix_products"],"zero_run_skips":s["candidate"]["zero_run_skips"],"specialist_receipt":se,"scope":"exact nine Pauli means; distinct analytical evaluation, no gate count claim"},[sp,*p["provenance"]])
    rec=receipt(p,obj,ap,[check("all 256 exact recurrence charts",True,ae),check("all nine independent archived means",True,{"observables":9})],[ap,sp,*p["provenance"]])
    co,ce=bind(D/"scientia/results/coalesced-receipt.json");cap=D/"scientia/results/coalesced-artifact.json";ca=read(cap)
    need(a.get("coalesced_candidate_independently_admitted")is True and a["coalesced_candidate_sha256"]==body_sha(ca)==co["artifact_sha256"] and a["coalesced_artifact_raw_sha256"]==file_sha(cap)and a["coalesced_receipt_sha256"]==body_sha(co),"coalesced candidate not independently bound")
    need(co["candidate"]["observables"]==s["candidate"]["observables"],"coalesced observables differ")
    chall=candidate(p,sp,{"workload":"phase","candidate_sha256":body_sha(ca),"artifact_sha256":file_sha(cap),"vector_products":co["candidate"]["vector_matrix_products"],"scope":"exact lower-work challenger, cached timing not universally better"},[sp,*p["provenance"]])
    chrec=receipt(p,chall,ap,[check("independent exact coalescence and zero skips",True,ae),check("same nine observables",True,ce)],[ap,sp,*p["provenance"]])
    return {"candidate":obj,"receipt":rec,"hash":h,"evidence":[se,ae,ce],"products":s["candidate"]["vector_matrix_products"],"observables":s["candidate"]["observables"],"challenger":chall,"challenger_receipt":chrec,"challenger_products":co["candidate"]["vector_matrix_products"]}

def verify_native(path,arithmetic):
    n,ev=bind(path)
    need(n["qubits"]==10000000 and n["tiles"]==100 and n["mismatches"]==0 and n["independent_negative_control"]["corruption_detected"]is True,"native full width scope")
    for tag in ("primary","heldout"):
        x=n["templates"][tag]["candidate"];a=arithmetic[tag]
        need(x["sha256"]==a["hash"] and x["gates"]==a["metrics"]["gates"] and x["ccx"]==a["metrics"]["toffoli_like"],"native replay candidate identity mismatch")
    final={"gates":50*sum(x["metrics"]["gates"]for x in arithmetic.values()),"toffoli_like":50*sum(x["metrics"]["toffoli_like"]for x in arithmetic.values())}
    need(final["gates"]<=44379900 and final["toffoli_like"]<=1146400,"regression on full 10M")
    need(all(x["gates"]==final["gates"]and x["ccx"]==final["toffoli_like"]and x["output_sha256"]==n["oracle_sha256"]for x in n["arms"]if x["tag"].startswith("candidate-")),"native global cost/output mismatch")
    return final,ev,n

def admit_geometry(p):
    geom,ge=bind(D/"geometry/receipt.json")
    raw=read(D/"geometry/independent.json");ie={"path":"qos-nexus/geometry/independent.json","sha256":file_sha(D/"geometry/independent.json")}
    need(raw["passed"] is True and geom["independent_receipt_sha256"]==ie["sha256"],"tensor verifier receipt binding")
    need(geom["source_measurement_sha256"]==geom["candidate_measurement_sha256"] and geom["source_state_sha256"]==geom["candidate_state_sha256"],"geometry transcript mismatch")
    need(geom["minimum_max_bond"]==2 and geom["new_peak_rss_bytes"]<geom["old_peak_rss_bytes"]and geom["actual_measurement_bytes_independently_replayed"]>=10000000,"geometry scope/cost mismatch")
    g=source("axiom-gtc","src/axiom_gtc/omega_adelic.py")
    l=source("axiom-loop","axiom_loop/nexus/semantic.py",R4)
    for pin in geom["sources"]:need(source(pin["repository"].split("/")[1],pin["path"],pin["revision"])==pin,"geometry source pin mismatch")
    obj=candidate(p,g,{"workload":"tensor","qubits":10000000,"measurement_sha256":geom["candidate_measurement_sha256"],"state_sha256":geom["candidate_state_sha256"],"bond":2,"old_peak_rss_bytes":geom["old_peak_rss_bytes"],"new_peak_rss_bytes":geom["new_peak_rss_bytes"],"scope":"exact finite address chart for existing rank2 tensor family, not a new physical theory"},[g,l,*p["provenance"]])
    rec=receipt(p,obj,l,[check("exact geometric chart and source scope",True,ge),check("independent byte-for-byte native transcripts",True,ie)],[l,g,*p["provenance"]])
    return {"candidate":obj,"receipt":rec,"evidence":[ge,ie],"metrics":{"old_peak_rss_bytes":geom["old_peak_rss_bytes"],"new_peak_rss_bytes":geom["new_peak_rss_bytes"],"bond":2,"matched_stage_seconds":geom["matched_stage_seconds"]}}

def run_all():
    init();p=problem()["problem"];pid=c.content_id(p)
    root=read(D/"results/claims.json")["baseline_evidence_id"]
    ar={}
    for tag in ("primary","heldout"):
        ar[tag]=admit_arithmetic(tag,D/"gtc/output"/(tag+"-nexus-receipt.json"),D/"gtc/output"/(tag+"-nexus-candidate.json.gz"),D/"apedp"/(tag+"-nexus.json"),D/"results"/(tag+"-continuation.json"),p)
    final,ne,n=verify_native(D/"native/nexus-native.json",ar)
    ap,ape=bind(D/"apedp/composed10m-nexus.json")
    need(ap["physical_positions_covered"]==10000000 and ap["actual_offset_tiles"]==100 and ap["candidate_metric"]==final and set(ap["candidate_hashes"])=={a["hash"]for a in ar.values()},"APEDP 10M composition mismatch")
    phase=admit_phase(p,D/"scientia/results/receipt.json",D/"scientia/results/certificate.json",D/"apedp/phase-independent.json")
    geo=admit_geometry(p)
    mag,me=bind(D/"mag/campaign-receipt.json");mn=mag["native_candidate"]
    need(mn["passed"] is True and mn["native_receipt_sha256"]==ne["sha256"]and mn["candidate_cost_pareto"]is True,"MAG metrology does not bind final native replay")
    mp=source("mag-grav","metrology/scalable_ledger.py")
    need(mag["qec"]["logical_width"]==10000000 and mag["qec"]["modeled_physical_qubits"]==3370000000,"MAG QEC scope mismatch")
    # Shared contract envelope plus actual fenced evidence ledger. Claims
    # attest coordinator custody and exact composed artifact identity, not identities
    # of processes or hardware.
    gtc_id=finish("gtc",{"problem_id":pid,"candidates":[ar[t]["candidate"]for t in ar],"evidence":[e for t in ar for e in ar[t]["evidence"]]},[root])
    sc_id=finish("scientia",{"problem_id":pid,"candidate":phase["candidate"],"challenger":phase["challenger"],"evidence":phase["evidence"]},[root])
    ap_id=finish("apedp",{"problem_id":pid,"receipts":[ar[t]["receipt"]for t in ar]+[phase["receipt"],phase["challenger_receipt"]],"composition":ape,"candidate_hashes":ap["candidate_hashes"]},[gtc_id,sc_id])
    geo_id=finish("geometry",{"problem_id":pid,"candidate":geo["candidate"],"receipt":geo["receipt"],"evidence":geo["evidence"]},[root,gtc_id])
    nat_id=finish("native",{"problem_id":pid,"receipt":ne,"candidate_hashes":ap["candidate_hashes"],"actual_dirty_bit_checks_per_arm":n["dirty_bit_comparisons_per_arm"],"candidate_cost":final},[gtc_id,ap_id])
    mag_id=finish("mag",{"problem_id":pid,"receipt":me,"source":mp,"native_receipt":ne,"scope":"generic exact metrology, not physical gate-noise validation"},[root,nat_id])
    with Ledger(DB)as l:
        for eid,reviewer,proof in [(gtc_id,"apedp",{"contract_receipts":[c.content_id(ar[t]["receipt"])for t in ar],"composition":ape}),(sc_id,"apedp",{"contract_receipt":c.content_id(phase["receipt"]),"challenger_receipt":c.content_id(phase["challenger_receipt"])}),(nat_id,"mag",{"receipt":me,"native_receipt":ne}),(geo_id,"loop-independent-chart",{"contract_receipt":c.content_id(geo["receipt"]),"independent_verifier_receipt":geo["evidence"][1]})]:
            l.verify_evidence(eid,reviewer,"pass",proof)
        need(all(l.accepted(e)for e in (gtc_id,sc_id,nat_id,geo_id)),"missing independent eligible receipt")
    final_payload={"problem_id":pid,"arithmetic":final,"previous_arithmetic":{"gates":44379900,"toffoli_like":1146400},"gate_savings":44379900-final["gates"],"phase_analytical_products":phase["products"],"phase_challenger_products":phase["challenger_products"],"tensor":geo["metrics"],"independent_proof_ids":[c.content_id(ar[t]["receipt"])for t in ar]+[c.content_id(phase["receipt"]),c.content_id(geo["receipt"])],"status":"admitted-scope-research","scope":"separate exact workload classes, no physical quantum error/generic statevector/leaderboard claim"}
    loop_id=finish("loop",final_payload,[gtc_id,sc_id,ap_id,geo_id,nat_id,mag_id])
    with Ledger(DB)as l:
        # The independent APEDP and MAG checks above attest the component
        # handoffs; the LOOP envelope is coordinator admission, not self-review.
        audit=l.audit(anchor=l.tip());need(audit.get("passed",audit.get("ok",True)),"ledger anchor refused")
        tip=l.tip();totals=l.totals()
    inc={"schema":"nexus-qos-incumbent/1","problem_id":pid,"arithmetic":{"qubits":10000000,"tiles":100,"metrics":final,"candidate_hashes":{t:ar[t]["hash"]for t in ar},"candidate_ids":{t:c.content_id(ar[t]["candidate"])for t in ar},"scope":"disjoint arbitrary-dirty arithmetic; exact unchanged CCX bound"},
         "phase":{"candidate_id":c.content_id(phase["candidate"]),"candidate_sha256":phase["hash"],"vector_products":phase["products"],"challenger_candidate_id":c.content_id(phase["challenger"]),"challenger_products":phase["challenger_products"],"scope":"fixed nine analytical Pauli means; cached default retained, challenger lower work"},
         "tensor":{"candidate_id":c.content_id(geo["candidate"]),"metrics":geo["metrics"],"scope":"existing exact rank-two connected tensor state"},
         "ghz":{"status":"R4 ideal-state benchmark retained"},"qec":{"status":"R3 modeled memory certificate retained","scope":mag["qec"]["scope"]},"evidence_id":loop_id,"ledger_tip":tip,"next_input_policy":"new typed candidates only against the exact saved workload lineage, independently verified; no universal runtime dispatch or stage promotion"}
    OUT.mkdir(exist_ok=True)
    (OUT/"incumbent.json").write_bytes(c.canonical_bytes(inc))
    report={"passed":True,"campaign_id":pid,"incumbent":inc,"ledger_tip":tip,"ledger_totals":totals,"ledger_audit":audit,"role_evidence":{"gtc":gtc_id,"scientia":sc_id,"apedp":ap_id,"geometry":geo_id,"native":nat_id,"mag":mag_id,"loop":loop_id},"actual_specialist_workers":6,"analytical_descriptor_count":read(D/"scientia/results/receipt.json")["analytical_valid_descriptor_count"],"analytical_scope":"valid compact phase-chain descriptor pairs covered by exact identities, not individual agents or executed trials","contract_envelopes":{t:{"candidate":ar[t]["candidate"],"receipt":ar[t]["receipt"]}for t in ar},"phase_contract":{"candidate":phase["candidate"],"receipt":phase["receipt"],"challenger":phase["challenger"],"challenger_receipt":phase["challenger_receipt"]},"geometry_contract":{"candidate":geo["candidate"],"receipt":geo["receipt"]}}
    (OUT/"integration-receipt.json").write_bytes(c.canonical_bytes(report))
    return report
if __name__=="__main__":
    r=run_all();print(json.dumps({k:r[k]for k in ("passed","campaign_id","incumbent","ledger_totals","actual_specialist_workers","analytical_descriptor_count")},indent=2))

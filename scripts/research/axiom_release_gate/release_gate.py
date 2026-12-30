#!/usr/bin/env python3
"""AXIOM release gate v1: exact scoped evidence and promotion policy."""
import argparse, hashlib, json, re, sys
from fractions import Fraction
from pathlib import Path

SCHEMA="axiom-release-gate/v1"
MANDATORY=("complete_decoder","hybrid_quantum_llm")
SCOPES=set(MANDATORY)|{"kernel","system"}
NEGATIVE={"blocked","no_candidate","nontransfer"}
EVIDENCE={"actual","synthetic","proxy"}
HEX=re.compile(r"^[0-9a-f]{64}$")
DEC_ERRORS=("value_errors","restoration_errors","phase_errors","other_errors")
DEC_FIELDS={"qubits","static_tlike","sampled_tlike_total","instructions"}
MODEL_FIELDS={"quantum_qubits","quantum_calls","nll_nano_sum","parameters"}
METRICS={
    "error_rate":("lower",lambda raw,run:Fraction(run["failed"],run["samples"])),
    "accuracy":("higher",lambda raw,run:Fraction(run["correct"],run["samples"])),
    "qubits":("lower",lambda raw,run:Fraction(raw["qubits"])),
    "static_tlike":("lower",lambda raw,run:Fraction(raw["static_tlike"])),
    "mean_tlike":("lower",lambda raw,run:Fraction(raw["sampled_tlike_total"],run["samples"])),
    "q2_mean_tlike":("lower",lambda raw,run:Fraction(raw["qubits"]**2*raw["sampled_tlike_total"],run["samples"])),
    "mean_nll_nano":("lower",lambda raw,run:Fraction(raw["nll_nano_sum"],run["samples"])),
    "official_score":("lower",lambda raw,run:Fraction(raw["official_score_numerator"],raw["official_score_denominator"])),
    "instructions":("lower",lambda raw,run:Fraction(raw["instructions"])),
    "elapsed_ns":("lower",lambda raw,run:Fraction(raw["elapsed_ns"])),
    "peak_bytes":("lower",lambda raw,run:Fraction(raw["peak_bytes"])),
    "parameters":("lower",lambda raw,run:Fraction(raw["parameters"])),
}
ALLOWED_OBJECTIVES={
    "complete_decoder":{"error_rate","accuracy","qubits","static_tlike","mean_tlike","q2_mean_tlike","official_score","instructions","elapsed_ns","peak_bytes"},
    "hybrid_quantum_llm":{"error_rate","accuracy","mean_nll_nano","elapsed_ns","peak_bytes","parameters"},
    "kernel":{"error_rate","accuracy","qubits","static_tlike","mean_tlike","instructions","elapsed_ns","peak_bytes"},
    "system":{"error_rate","accuracy","instructions","elapsed_ns","peak_bytes","parameters"},
}

class EvidenceError(ValueError): pass
def require(ok,msg):
    if not ok: raise EvidenceError(msg)
def obj(v,label):
    require(type(v)==dict,f"{label}: expected object")
    return v
def keys(v,needed,optional,label):
    obj(v,label); need=set(needed); allowed=need|set(optional)
    require(need<=set(v),f"{label}: missing {sorted(need-set(v))}")
    require(set(v)<=allowed,f"{label}: unsupported {sorted(set(v)-allowed)}")
def string(v,label):
    require(type(v)==str and bool(v.strip()),f"{label}: expected nonempty string")
    return v
def nn(v,label):
    require(type(v)==int and v>=0,f"{label}: expected nonnegative integer")
    return v
def pos(v,label):
    require(nn(v,label)>0,f"{label}: expected positive integer")
    return v
def boolean(v,label):
    require(type(v)==bool,f"{label}: expected bool")
    return v
def pair_list(v):
    d={}
    for k,x in v:
        if k in d: raise EvidenceError(f"duplicate JSON key {k}")
        d[k]=x
    return d
def bad_constant(x):raise EvidenceError(f"invalid JSON numeric constant {x}")
def read_json(path):
    with path.open(encoding="utf-8") as f:
        return json.load(f,object_pairs_hook=pair_list,parse_constant=bad_constant)
def sha_file(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def rational_str(x):
    return {"numerator":x.numerator,"denominator":x.denominator}

class Gate:
    def __init__(self,root):
        self.root=Path(root).resolve()
    def ref(self,ref,label,parse=False):
        keys(ref,("path","sha256"),(),label)
        rel=Path(string(ref["path"],label+".path"))
        require(not rel.is_absolute() and ".." not in rel.parts,label+": path must stay beneath manifest directory")
        path=(self.root/rel).resolve()
        require(path.is_relative_to(self.root) and path.is_file(),label+": file missing or outside evidence directory")
        expected=string(ref["sha256"],label+".sha256")
        require(bool(HEX.fullmatch(expected)),label+": invalid sha256")
        actual=sha_file(path)
        require(actual==expected,label+": sha256 mismatch")
        if parse:return read_json(path)
        return actual

    def panel(self,reference,scope):
        label=f"{scope}.panel"
        p=self.ref(reference,label,True)
        keys(p,("schema","scope","panel_id","heldout","dataset","conditions","samples","objective","limits"),(),"panel")
        require(p["schema"]==SCHEMA,p["scope"]+": incompatible schema")
        require(p["scope"]==scope,label+": scope mismatch");string(p["panel_id"],label)
        boolean(p["heldout"],label+".heldout")
        samples=pos(p["samples"],label+".samples")
        self.ref(p["dataset"],label+".dataset")
        self.ref(p["conditions"],label+".conditions")
        metric=p["objective"]
        require(type(metric)==str and metric in ALLOWED_OBJECTIVES[scope],label+": unsupported objective for scope")
        allowed=set(DEC_ERRORS)|{"failed"} if scope=="complete_decoder" else {"failed"}
        limits=obj(p["limits"],label+".limits")
        require(set(limits)==allowed,label+": limits must cover every required error count")
        for k,v in limits.items():require(nn(v,label+"."+k)<=samples,label+": error limit exceeds sample count")
        return p

    def run(self,reference,p,panel_sha,artifact_sha,role,scope):
        label=f"{scope}.{role}"
        v=self.ref(reference,label,True)
        required={"schema","scope","artifact_sha256","panel_sha256","dataset_sha256","conditions_sha256","samples","correct","failed","raw","execution_evidence"}
        if scope=="complete_decoder": required.add("errors")
        if scope=="hybrid_quantum_llm": required.add("model_kind")
        keys(v,required,("notes",),label)
        require(v["schema"]==SCHEMA and v["scope"]==scope,label+": schema/scope mismatch")
        for k,expected in (("artifact_sha256",artifact_sha),("panel_sha256",panel_sha),
                           ("dataset_sha256",p["dataset"]["sha256"]),("conditions_sha256",p["conditions"]["sha256"])):
            require(v[k]==expected,label+": "+k+" mismatch")
        samples=pos(v["samples"],label+".samples")
        require(samples==p["samples"],label+": sample count differs from frozen panel")
        correct,failed=nn(v["correct"],label+".correct"),nn(v["failed"],label+".failed")
        require(correct+failed==samples,label+": correct + failed != samples")
        refs=v["execution_evidence"]
        require(type(refs)==list and bool(refs),label+": raw execution/verification evidence file required")
        for i,ref in enumerate(refs):self.ref(ref,f"{label}.execution_evidence[{i}]")
        raw=obj(v["raw"],label+".raw")
        for k,c in raw.items():nn(c,label+".raw."+k)
        if scope=="complete_decoder":
            require(DEC_FIELDS<=set(raw),label+": missing decoder raw counts")
            pos(raw["qubits"],label+".qubits");pos(raw["instructions"],label+".instructions")
            e=obj(v["errors"],label+".errors")
            require(set(e)==set(DEC_ERRORS),label+": missing or unexpected decoder error category")
            for k,c in e.items():require(nn(c,label+"."+k)<=failed,label+": category count exceeds failure union")
            require(failed<=sum(e.values()),label+": failed count exceeds error-category union maximum")
        if scope=="hybrid_quantum_llm":
            require(v["model_kind"] in ("hybrid_quantum","classical"),label+": unknown model kind")
            require({"quantum_qubits","quantum_calls"}<=set(raw),label+": quantum execution counts required (zero allowed for descriptive results)")
        # Reject objective absence, not unrelated missing optional metrics.
        try: measured=METRICS[p["objective"]][1](raw,v)
        except (KeyError,ZeroDivisionError) as e:raise EvidenceError(label+": missing or invalid objective raw count "+str(e))
        v["_metric"]=measured
        v["_failures"]={"failed":failed,**v.get("errors",{})}
        return v

    def track(self,t):
        label="track";obj(t,label)
        scope=t.get("scope")
        require(type(scope)==str and scope in SCOPES,"unknown scope")
        status=t.get("status")
        require(type(status)==str,scope+": status must be string")
        if status in NEGATIVE:
            keys(t,("scope","status","reason"),("evidence",),scope)
            reason=string(t["reason"],scope+".reason")
            if "evidence" in t:
                require(type(t["evidence"])==list,scope+": evidence must be list")
                for i,ref in enumerate(t["evidence"]):self.ref(ref,f"{scope}.evidence[{i}]")
            return {"scope":scope,"status":status,"reason":reason,"eligible":False,"actual_validated":False,"nonregression":False}
        require(status=="tested",scope+": unsupported status")
        keys(t,("scope","status","evidence_kind","baseline_artifact","candidate_artifact","panels"),("notes",),scope)
        require(t["evidence_kind"] in EVIDENCE,scope+": unknown evidence kind")
        base_sha=self.ref(t["baseline_artifact"],scope+".baseline artifact")
        cand_sha=self.ref(t["candidate_artifact"],scope+".candidate artifact")
        panels=t["panels"]
        require(type(panels)==list and bool(panels),scope+": at least one matched panel required")
        seen=set(); ids=set(); results=[]
        any_win=False; all_nonworse=True; actual=True; all_pass=True
        for item in panels:
            keys(item,("panel","baseline_run","candidate_run"),(),scope+".panel item")
            p=self.panel(item["panel"],scope); sha=item["panel"]["sha256"]
            require(sha not in seen and p["panel_id"] not in ids,scope+": panel duplicated")
            seen.add(sha);ids.add(p["panel_id"])
            b=self.run(item["baseline_run"],p,sha,base_sha,"baseline",scope)
            c=self.run(item["candidate_run"],p,sha,cand_sha,"candidate",scope)
            bm,cm=b["_metric"],c["_metric"]
            direction=METRICS[p["objective"]][0]
            cmp=(cm<bm)-(cm>bm) if direction=="lower" else (cm>bm)-(cm<bm)
            relation={1:"better",0:"tie",-1:"worse"}[cmp]
            correct_pass=all(c["_failures"][k]<=v for k,v in p["limits"].items())
            safe=all(c["_failures"][k]<=v for k,v in b["_failures"].items())
            model_actual=True
            if scope=="hybrid_quantum_llm":
                model_actual=all(v["model_kind"]=="hybrid_quantum" and v["raw"]["quantum_qubits"]>0
                    and v["raw"]["quantum_calls"]>0 for v in (b,c))
            real=t["evidence_kind"]=="actual" and p["heldout"] and model_actual
            all_pass&=correct_pass
            actual&=real
            all_nonworse&=(safe and cmp>=0 and correct_pass)
            any_win|=(cmp>0)
            results.append({"panel_id":p["panel_id"],"panel_sha256":sha,
                 "metric":p["objective"],"direction":direction,"baseline":rational_str(bm),"candidate":rational_str(cm),
                 "objective_relation":relation,"candidate_passed_limits":correct_pass,"correctness_nonregression":safe,
                 "actual_heldout":real,"baseline_counts":b["_failures"],"candidate_counts":c["_failures"]})
        changed=base_sha!=cand_sha
        # Identical artifacts may legitimately tie or yield timing differences, but cannot establish a changed release.
        eligible=bool(actual and all_nonworse and any_win and changed)
        nonregression=bool(actual and all_nonworse)
        return {"scope":scope,"status":"tested","evidence_kind":t["evidence_kind"],"eligible":eligible,
                "actual_validated":bool(actual and all_pass),"nonregression":nonregression,"artifact_changed":changed,
                "baseline_artifact_sha256":base_sha,"candidate_artifact_sha256":cand_sha,"panels":results}

    def benchmark_lock(self,reference):
        if reference is None:return {}
        v=self.ref(reference,"benchmark_lock",True)
        keys(v,("schema","tracks"),("notes",),"benchmark_lock")
        require(v["schema"]==SCHEMA,"lock schema mismatch")
        entries=obj(v["tracks"],"lock.tracks")
        for s,e in entries.items():
            require(s in SCOPES,"lock unknown scope")
            keys(e,("baseline_artifact_sha256","panel_sha256s"),(),s+".lock")
            require(type(e["baseline_artifact_sha256"])==str and bool(HEX.fullmatch(e["baseline_artifact_sha256"])),s+": lock artifact digest invalid")
            p=e["panel_sha256s"]
            require(type(p)==list and bool(p) and all(type(x)==str and bool(HEX.fullmatch(x)) for x in p),s+": lock panel digests invalid")
            require(len(set(p))==len(p),s+": duplicate locked panel")
        return entries

    def check(self,m):
        keys(m,("schema","release","tracks","claims"),("notes","benchmark_lock"),"manifest")
        require(m["schema"]==SCHEMA,"manifest schema mismatch")
        string(m["release"],"release")
        require(type(m["tracks"])==list,"tracks must be a list")
        tracks={}
        lock=self.benchmark_lock(m.get("benchmark_lock"))
        for t in m["tracks"]:
            v=self.track(t); s=v["scope"]
            locked=lock.get(s,{})
            matched=(v["status"]=="tested" and locked.get("baseline_artifact_sha256")==v.get("baseline_artifact_sha256")
                and set(locked.get("panel_sha256s",[]))=={p["panel_sha256"] for p in v.get("panels",[])})
            v["benchmark_lock_matched"]=matched
            v["eligible"]&=matched
            v["nonregression"]&=matched
            require(s not in tracks,"duplicate scope "+s); tracks[s]=v
        require(set(MANDATORY)<=set(tracks),"both mandatory tracks must be explicitly recorded")
        claims=m["claims"]
        keys(claims,("promote_scopes","promote_release"),(),"claims")
        require(type(claims["promote_scopes"])==list and all(type(s)==str and s in tracks for s in claims["promote_scopes"]),"invalid claim scope")
        require(len(set(claims["promote_scopes"]))==len(claims["promote_scopes"]),"duplicate claim scope")
        boolean(claims["promote_release"],"promote_release")
        release_eligible=all(tracks[s]["nonregression"] for s in MANDATORY) and any(tracks[s]["eligible"] for s in MANDATORY)
        prohibited=[s for s in claims["promote_scopes"] if not tracks[s]["eligible"]]
        if claims["promote_release"] and not release_eligible:prohibited.append("overall_release")
        return {"schema":SCHEMA,"release":m["release"],"evidence_valid":True,"promotions_valid":not prohibited,
                "release_eligible":release_eligible,"benchmark_lock_sha256":m.get("benchmark_lock",{}).get("sha256"),"unsupported_promotion_claims":prohibited,"tracks":tracks}

def evaluate(path):
    path=Path(path).resolve()
    return Gate(path.parent).check(read_json(path))
def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest")
    cli.add_argument("--expect-manifest-sha256",help="Verify against an externally recorded immutable manifest digest")
    cli.add_argument("--expect-lock-sha256",help="Verify against an externally recorded immutable benchmark-lock digest")
    args=cli.parse_args(argv)
    try:
        if args.expect_manifest_sha256:require(sha_file(Path(args.manifest))==args.expect_manifest_sha256,"external manifest digest mismatch")
        result=evaluate(args.manifest)
        if args.expect_lock_sha256:require(result["benchmark_lock_sha256"]==args.expect_lock_sha256,"external benchmark-lock digest mismatch")
    except (EvidenceError,OSError,UnicodeError,TypeError,KeyError,ValueError) as e:
        print(json.dumps({"evidence_valid":False,"promotions_valid":False,"release_eligible":False,"error":str(e)},indent=2));return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0 if result["promotions_valid"] else 3
if __name__=="__main__":sys.exit(main())


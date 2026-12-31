"""Refeed exact cross-repository literal candidate into a copy of the saved R4 lineage."""
from pathlib import Path
import argparse,gzip,json,sys,shutil
from campaign import ROOT,LOOP,c,file_sha
sys.path.insert(0,str(ROOT/"qos-r4/engine"))
import controller as ctl
from cli_r4 import registry
R4_BASE=ROOT/"qos-r4/engine/results"
BASE_PINS={"primary":"57c4d37ecf974e3718bc0c065c68684849236f48b66cecb04d5140d43267ec67","heldout":"ea8fb47b3d0405675ab92d3cbb49c08500df98522a2aaedacfaabe785d0f5687"}
def load(p):
    with gzip.open(p,"rt")as f:return json.load(f)
def make_pass(path,expected_parent,candidate_sha,role,tag,additional=()):
    path=Path(path).resolve();artifact_sha=file_sha(path)
    def candidate_transform(incumbent):
        if ctl.digest(incumbent)!=expected_parent:raise ctl.Refusal("proposal only applies to its exact parent")
        if file_sha(path)!=artifact_sha:raise ctl.Refusal("candidate file changed")
        target=load(path)
        if ctl.digest(target)!=candidate_sha:raise ctl.Refusal("candidate canonical content changed")
        return target
    return ctl.r3.Pass(role+"_nexus_"+tag,"1",candidate_transform,tuple([path,*additional]))
def run(tag,candidate,expected_sha,*,role="gtc",directory=None,additional=()):
    if tag not in BASE_PINS:raise ValueError("unknown template")
    src=R4_BASE/tag;dst=Path(directory or ROOT/"qos-nexus/results/r4-continuation"/tag)
    if not dst.exists():
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(src,dst,ignore=shutil.ignore_patterns("*.lock"))
    old=ctl.read_json(dst/"state.json");parent=ctl.read_json(src/"state.json")
    if old["parent_receipt_sha256"]!=parent["parent_receipt_sha256"]:raise ctl.Refusal("wrong continuation lineage")
    p=make_pass(candidate,parent["best_sha256"],expected_sha,role,tag,additional)
    reg=registry()+[p]
    # The frozen trusted external pin applies only to initial R4 state;
    # after successful update retain the returned new pin separately.
    anchor=BASE_PINS[tag]
    if ctl.state_hash(old)!=anchor:raise ctl.Refusal("already advanced; use returned external anchor")
    result=ctl.run(dst,reg,max_passes=1,trusted_anchor=anchor)
    r=ctl.read_json(dst/"state.json")
    out={"passed":result["new_accepts"]==1 and r["best_sha256"]==expected_sha,"problem_id":json.loads((ROOT/"qos-nexus/campaign.json").read_text())["problem_id"],"status":"research-candidate-pending-cross-verification","template":tag,"previous_sha256":parent["best_sha256"],"proposal_sha256":expected_sha,"pass_result":result,"last_event":r["events"][-1],"best_sha256":r["best_sha256"],"best_metric":r["best_metric"],"certificate_sha256":r["certificate_sha256"],"checkpoint_path":str(dst.relative_to(ROOT))}
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("tag",choices=["primary","heldout"]);p.add_argument("candidate",type=Path);p.add_argument("--candidate-sha",required=True);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    o=run(a.tag,a.candidate,a.candidate_sha)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(o,indent=2))
    print(json.dumps({k:o[k]for k in ("template","previous_sha256","proposal_sha256","best_sha256","best_metric")},indent=2))
if __name__=="__main__":main()

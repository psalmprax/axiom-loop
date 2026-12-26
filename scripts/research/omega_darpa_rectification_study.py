"""Seeded fault injection on authentic captured DQI arithmetic tensors."""
import argparse,json,random,time,collections,hashlib
from pathlib import Path
from scientia_x.omega_field_isotopy import discover
from scientia_x.omega_field_rectification import repair
from apedp_dyn.omega_rectification_certificate import verify_repair
from apedp_dyn.omega_evidence_registry import FieldEvidence
from axiom_loop.research.omega_confidence_replay import calibrate,subgroup_audit

def run(models,output):
    rng=random.Random(4813);rows=[];cases=[]
    # Stratify 24 examples each in the two degrees, held-out fault locations.
    for n in (12,24):
        sample=rng.sample([r for r in models if r["model"]["degree"]==n],24)
        for k,r in enumerate(sample):
            T=r["model"]["tensor"];bad=[list(x) for x in T]
            # Deliberately cover anchor corruption, interior and arbitrary positions.
            i,j=((0,rng.randrange(n)) if k%4==0 else (rng.randrange(n),0) if k%4==1 else (rng.randrange(n),rng.randrange(n)))
            bad[i][j]^=1<<rng.randrange(n)
            cases.append((r["start"],n,T,bad,1,k))
            if k%3==0:
                x,y=next((x,y) for x in range(n) for y in range(n) if (x,y)!=(i,j))
                b2=[list(x) for x in bad];b2[x][y]^=1<<rng.randrange(n)
                cases.append((r["start"],n,T,b2,2,k))
    for sid,n,T,bad,faults,k in cases:
        row={"id":sid,"tensor_key":hashlib.sha256(json.dumps(T,separators=(",",":")).encode()).hexdigest(),"degree":n,"faults":faults}
        for arms in (1,8):
            rec=repair(bad,attempts=arms,max_edits=1,seed=k+137)
            ok=False;valid=False
            if rec["status"]=="CANDIDATE_REPAIR":
                try:
                    proof=verify_repair(bad,rec,1);valid=True;ok=proof["tensor"]==T
                except ValueError:pass
            row[str(arms)]={"valid":valid,"recovered_original":ok,"status":rec["status"],"votes":rec.get("votes",0),"candidate_edits":len(rec.get("edits",[]))}
        rows.append(row)
    ledger=FieldEvidence();t=time.monotonic()
    for r in models:ledger.certify(r["model"]["tensor"],discover)
    result={"scope":"actual_DQI_tensor fault injection and exact cache","single_faults":sum(r["faults"]==1 for r in rows),"double_faults":sum(r["faults"]==2 for r in rows),
            "arms":{str(n):{"single_fault_recovered":sum(r[str(n)]["recovered_original"] for r in rows if r["faults"]==1),
                          "double_fault_accepted":sum(r[str(n)]["valid"] for r in rows if r["faults"]==2)} for n in (1,8)},
            "evidence_cache":{"interfaces":len(models),"cache_hits":ledger.hits,"basis_checks":ledger.basis_checks,"uncached_basis_checks":sum(r["model"]["degree"]**2 for r in models),"elapsed_s":time.monotonic()-t},
            "rows":rows,"calibration":calibrate(rows),"subgroup_audit":subgroup_audit(rows)}
    output.write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items() if k!="rows"})
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("models",type=Path);a.add_argument("output",type=Path);p=a.parse_args();run(json.loads(p.models.read_text()),p.output)

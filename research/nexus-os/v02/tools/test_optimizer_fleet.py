"""Host fleet fail-closed regression against an actually completed campaign."""
import argparse,fcntl,hashlib,json,shutil,sqlite3,subprocess,sys,tempfile
from pathlib import Path
from optimizer_fleet import Fleet,canonical

def main():
    p=argparse.ArgumentParser()
    for x in ("work","v02","loop","gtc","rustc"):p.add_argument("--"+x,required=True,type=Path)
    a=p.parse_args()
    base=[sys.executable,str(Path(__file__).with_name("optimizer_fleet.py"))]
    for x in ("v02","loop","gtc","rustc"):base.extend(["--"+x,str(getattr(a,x).resolve())])
    work=a.work.resolve();receipt=json.loads((work/"fleet-receipt.json").read_text())
    assert receipt["completed"]==receipt["total"]==6 and receipt["fresh_jobs"]==0 and receipt["reused_jobs"]==6
    def invoke(path,*args):
        return subprocess.run(base+["--work",str(path),"--max-jobs","0",*args],capture_output=True,text=True,timeout=60)
    # Exact anchor succeeds; wrong anchor refuses. No jobs can execute.
    assert invoke(work,"--anchor",receipt["anchor"]).returncode==0
    assert invoke(work,"--anchor","0"*64).returncode!=0
    with (work/"writer.lock").open("a+b") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert invoke(work).returncode!=0
    assert Fleet.gate({"correctness":True,"comparable":True,"cost_vectors":[[[1,2],[2,2]]]})
    for rows in ([[[1,3],[2,2]]],[[[2,2],[2,2]]],[[[1,1],[2,2]],[[3,1],[2,2]]]):
        assert not Fleet.gate({"correctness":True,"comparable":True,"cost_vectors":rows})
    # Clone durable checkpoint and immutable artifacts. Corrupt only disposable
    # clone, no writes to the original accepted campaign.
    with tempfile.TemporaryDirectory() as td:
        dst=Path(td)/"cp";shutil.copytree(work,dst)
        db=sqlite3.connect(dst/"checkpoint.sqlite")
        row=db.execute("SELECT job_id,result,artifact FROM jobs WHERE track='qec' AND round=1").fetchone()
        r=json.loads(row[1]);r["decision"]="promote" if r["decision"]=="retain" else "retain"
        bad=canonical(r);(dst/row[2]).write_bytes(bad)
        db.execute("UPDATE jobs SET result=?,result_sha=? WHERE job_id=?",(bad.decode(),hashlib.sha256(bad).hexdigest(),row[0]));db.commit();db.close()
        z=invoke(dst)
        assert z.returncode!=0 and "promotion mismatch" in z.stderr,z.stderr
        # Independently modify source clone and ensure source identity refusal.
        kit=Path(td)/"kit";shutil.copytree(a.v02,kit)
        with (kit/"rust/compiler.rs").open("a") as f:f.write("\n// changed source\n")
        z=subprocess.run(base+["--v02",str(kit),"--work",str(work),"--max-jobs","0"],capture_output=True,text=True,timeout=60)
        assert z.returncode!=0 and "identity changed" in z.stderr,z.stderr
    print(json.dumps({"checkpoint_hostile_tests":7,"atomic_resume_zero_reexecute":True,"concurrent_writer_refused":True,
                      "forged_decision_with_rehashed_receipt_refused":True,"source_change_refused":True},indent=2))
if __name__=="__main__":main()

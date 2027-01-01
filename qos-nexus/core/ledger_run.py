"""Campaign custody using the actual NEXUS SQLite ledger and fenced units."""
from campaign import ROOT,LOOP,c,Ledger,build,git_source,PINS,R4
from pathlib import Path
import json
D=ROOT/"qos-nexus/results";DB=D/"campaign.sqlite"
ROLES=("gtc","scientia","apedp","mag","geometry","native","loop")
def problem():return json.loads((ROOT/"qos-nexus/campaign.json").read_text())
def init():
    D.mkdir(parents=True,exist_ok=True)
    p=problem(); pid=p["problem_id"]
    with Ledger(DB,budget=len(ROLES))as l:
        base=l.evidence("loop-source",{"problem_id":pid,"workloads":p["problem"]["inputs"]["workloads"],"scope":"frozen R4 source evidence"})
        claims={}
        for i,role in enumerate(ROLES):
            l.register_unit(i,{"problem_id":pid,"role":role,"ownership":role,"unit":"one specialist result envelope, not CPU seconds or trials"},1,exclusion_key=pid+":"+role)
            row=l.get_unit(i)
            if row["state"]=="pending":claims[role]=l.claim(i,role,3600000)
            elif row["state"]=="leased":claims[role]={"unit_id":i,"worker":row["worker"],"fence":row["fence"]}
            else:claims[role]={"unit_id":i,"worker":role,"fence":row["fence"],"complete":True}
        x={"problem_id":pid,"baseline_evidence_id":base,"claims":claims,"tip":l.tip(),"scope":"coordinator-side exclusive custody, each actual specialist assigned nonoverlapping responsibility; not a claim of literal compute or worker authentication"}
    (D/"claims.json").write_bytes(c.canonical_bytes(x))
    return x
def finish(role,payload,parents):
    p=problem();claims=json.loads((D/"claims.json").read_text())
    q=claims["claims"][role]
    with Ledger(DB)as l:
        row=l.get_unit(q["unit_id"])
        if row["state"]=="done":
            eid=row["result_evidence"];body=json.loads(l.db.execute("select body from evidence where evidence_id=?",(eid,)).fetchone()[0]);assert body["payload"]==payload;return eid
        if row["state"]!="leased":raise ValueError("unavailable custody fence")
        l.charge(q["unit_id"],role,q["fence"],"record-completed-specialist-result",1)
        return l.finish(q["unit_id"],role,q["fence"],payload,sources=parents)
if __name__=="__main__":print(json.dumps(init(),indent=2))

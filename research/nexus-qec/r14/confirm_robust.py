"""Fresh confirmation of precisely the frozen guarded policy."""
from robust_portfolio import *
from fractions import Fraction
def prepare_frozen(data):
    census=data["layouts"];risks=np.zeros((2,2,4));d=[];marginals=[];circs=[];transfer=[]
    cfgs=choose_layouts()  # only reference identity; alternate frozen below
    old=load_joint();mapping=[set(next(r["mapping"] for r in old["training"] if r["name"]==census[i*2]["name"])) for i in range(2)]
    for i,r in enumerate(census):
        root=HERE/"binaries";f=root/r["binary"];s=root/r["source"]
        if hashlib.sha256(f.read_bytes()).hexdigest()!=r["compressed_sha256"] or hashlib.sha256(s.read_bytes()).hexdigest()!=r["source_sha256"]:raise ValueError("frozen binary mismatch")
        qc=read_binary(f);src=stim.Circuit.from_file(str(s));c=convert(qc,src);sites=mapping
        bank=[c,hot(c,sites[0],gate=1.8,readout=1.5),hot(c,sites[1],gate=1.8,readout=1.5),scaled(c,1.25)]
        hold=[hot(c,sites[0],gate=1.62,readout=1.35),hot(c,sites[1],gate=1.68,readout=1.4),hot(c,set(sorted(sites[0])[1::3])|set(sorted(sites[1])[::2]),gate=1.75,readout=1.45),scaled(c,1.18)]
        p=[];states=[];w=None
        for cc in bank:
            ll,_,n,o=signatures(cc);assert n==24 and o==1
            if w is None:w=IncrementalWalsh(n,ll)
            else:w.replace(ll)
            states.append(w.transform(1));p.append(w.transform(0,list(range(10))))
        avg=sum(states)/len(states);decision=np.where(avg<0,-1.,1.)
        for j,v in enumerate(states):risks[i//2,i%2,j]=(1-float(np.dot(decision,v)))/2
        if not np.allclose(risks[i//2,i%2],r["risk"],rtol=0,atol=1e-10):raise ValueError("risk model mismatch")
        del avg,decision
        d.append(states);marginals.append(np.array(p));circs.append(bank);transfer.append(hold)
        print("confirmed frozen bank",r["name"],r["basis"],flush=True)
    return d,marginals,risks,circs,transfer
def main():
    file=HERE/"evidence/robust.json";data=json.loads(file.read_text())
    signs,like,risks,circs,transfer=prepare_frozen(data)
    thresholds=data["deviance_thresholds"]
    result=dict(scope="fresh frozen guarded common layout confirmation; historical-device synthetic noise only",plan_sha256=hashlib.sha256((HERE/"CONFIRM_PLAN.md").read_bytes()).hexdigest(),frozen_receipt_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),layouts=data["layouts"],deviance_thresholds=thresholds,panels=[])
    for i,c in enumerate((circs,transfer)):
        p,rows=panel(c,signs,like,risks,i,thresholds,eps_n=32,seed_offset=9000000);parts=[]
        for j in range(0,len(rows),3):
            f=HERE/"evidence"/f"confirmation-{i}-{j//3:02}.json";raw=(json.dumps(rows[j:j+3],separators=(",",":"))+"\n").encode();f.write_bytes(raw);parts.append(dict(file=f.name,sha256=hashlib.sha256(raw).hexdigest()))
        result["panels"].append(dict(p,episodes=parts));print("confirmation",p,flush=True)
        (HERE/"evidence/robust-confirm.json").write_text(json.dumps(result,indent=2))
    result["strict_admission"]=all(r["p"]<=.05/4 and sum(r["gains"])>0 for p in result["panels"] for r in p["comparisons"])
    (HERE/"evidence/robust-confirm.json").write_text(json.dumps(result,indent=2))
if __name__=="__main__":main()

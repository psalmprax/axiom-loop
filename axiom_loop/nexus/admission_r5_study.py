"""Exhaustive DAG verifier and actual archived R4 evidence replay."""
from __future__ import annotations
import argparse, itertools, json, shutil, tempfile
from pathlib import Path
import hashlib
from .admission_r5 import closure, audited_snapshot, verify_run
from .ledger import Ledger, Conflict


def run_study(archive: Path, frozen: Path):
    receipts = {}; failures = {}; controls = {}
    def pins(name):
        m=(frozen/(name+'-manifest.json')).read_bytes(); r=(frozen/(name+'-report.json')).read_bytes()
        return {'expected_tip':json.loads(r)['ledger_tip'],'expected_manifest_sha':hashlib.sha256(m).hexdigest(),'expected_report_sha':hashlib.sha256(r).hexdigest()}
    for name in ('final-public-r4','historical-r4','private-r4'):
        try: receipts[name]=verify_run(archive/name,**pins(name))
        except ValueError as exc:
            if name!='historical-r4' or str(exc)!='study artifacts differ from committed evidence':raise
            # The delivered historical bundle intentionally excludes the restored input tree.
            q=audited_snapshot(archive/name/'ledger.sqlite',pins(name)['expected_tip'])
            assert all(q['accepted'].values())
            failures[name]={'refused':'full artifact closure absent in delivered archive','ledger_graph':q['counts']}
    with tempfile.TemporaryDirectory() as tmp:
        dst=Path(tmp)/'r4';shutil.copytree(archive/'final-public-r4',dst)
        p=pins('final-public-r4'); snap=audited_snapshot(dst/'ledger.sqlite',p['expected_tip']); units=snap['units']
        # Real archive, real dependent evidence ancestry: 406 -> 407; 403 -> 408.
        for victim, child in ((406,407),(403,408)):
            clone=Path(tmp)/str(victim);shutil.copytree(dst,clone)
            with Ledger(clone/'ledger.sqlite') as l:
                l.verify_evidence(units[victim]['result_evidence'],'r5-independent-adverse-review','fail',{'controlled_test':True})
                new=l.tip(); old_local=l.accepted(units[child]['result_evidence'])
            result=audited_snapshot(clone/'ledger.sqlite',new)['accepted']
            assert old_local and not result[units[child]['result_evidence']]
            try: audited_snapshot(clone/'ledger.sqlite',p['expected_tip'])
            except Conflict: pass
            else: raise AssertionError('stale external anchor admitted')
            controls[str(victim)]={'dependent_unit':child,'old_direct_accepts':old_local,'new_transitive_accepts':False,'old_anchor_refused':True}
        receipt=dst/'study-401.json'; old=receipt.read_bytes();receipt.write_bytes(old+b' ')
        try:verify_run(dst,**p)
        except ValueError:controls['tampered_receipt']=True
        else:raise AssertionError('tamper admitted')
        receipt.write_bytes(old)
        artifact=next(x for x in (dst/'study-artifacts').rglob('*') if x.is_file());artifact.write_bytes(artifact.read_bytes()+b' ')
        try:verify_run(dst,**p)
        except ValueError:controls['tampered_artifact']=True
        else:raise AssertionError('tamper admitted')
    # Full matrix of five-node ordered DAGs and three verdict states.
    n=range(5); edges=[(a,b) for a in n for b in n if a<b]; states=([],['pass'],['pass','fail']); checks=0; mismatches=0
    for mask in range(1<<len(edges)):
        parents={i:[] for i in n}; ancestors=[1<<i for i in n]
        for k,(a,b) in enumerate(edges):
            if mask>>k&1:parents[b].append(a)
        # Independent transitive closure by bitset fixed point (not Kahn traversal).
        for _ in n:
            for b in n:
                for a in parents[b]:ancestors[b]|=ancestors[a]
        for verdicts in itertools.product(states,repeat=5):
            bad=sum((1<<i)for i in n if verdicts[i]!=['pass'])
            got,_=closure(set(n),parents,dict(enumerate(verdicts)))
            want={i:not bool(ancestors[i]&bad)for i in n}
            mismatches+=got!=want;checks+=1
    assert mismatches==0
    # Compare exact graph work against repeated independent per-root traversal.
    nodes=set(range(4096));parents={i:list(range(max(0,i-8),i))for i in nodes};vs={i:['pass']for i in nodes}
    got,work=closure(nodes,parents,vs); assert all(got.values())
    # Ancestors of i are precisely [0,i], so visitation count for one traversal per root is exact.
    repeated_nodes=len(nodes)*(len(nodes)+1)//2
    return {'archive_receipts':receipts,'explicit_refusals':failures,'controls':controls,'ordered_dags':1<<len(edges),'verdict_cases':checks,'mismatches':mismatches,'scale':{'nodes':len(nodes),'edges':work['edges'],'transitive_node_visits':work['nodes'],'repeated_independent_node_visits':repeated_nodes},'scope':'Exact custody and transitive evidence admission; no scientific promotion.'}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('archive',type=Path);a.add_argument('frozen',type=Path);a.add_argument('out',type=Path); args=a.parse_args();r=run_study(args.archive,args.frozen);args.out.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r,sort_keys=True))

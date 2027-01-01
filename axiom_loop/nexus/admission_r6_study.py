"""Actual R5 selective custody controls and bounded scaling replay."""
from pathlib import Path
import argparse,copy,hashlib,itertools,json,tempfile,time
from .admission_r6 import EvidenceIndex, verify, enc, digest
from .ledger import Ledger,content_id

def require_refusal(f):
    try:f()
    except (ValueError,TypeError,KeyError,AttributeError):return True
    raise AssertionError('malformed proof admitted')


def run_study(archive:Path,frozen:Path,out:Path):
    out.mkdir(parents=True,exist_ok=True);runs={};controls=0
    for name in ('final-public-r5','historical-r5','private-r5'):
        m=(frozen/(name+'-manifest.json')).read_bytes();r=(frozen/(name+'-report.json')).read_bytes();report=json.loads(r)
        idx=EvidenceIndex.from_run(archive/name,report['ledger_tip'],hashlib.sha256(m).hexdigest(),hashlib.sha256(r).hexdigest())
        rows=[]
        c=idx.commitment;(out/(name+'-commitment.json')).write_bytes(enc(c))
        for item in report['tracks']:
            targets=[item['evidence_id']];p=idx.prove(targets);s=verify(p,c,targets);assert all(s['targets'].values())
            (out/f"{name}-{item['unit_id']}-proof.json").write_bytes(enc(p))
            rows.append({'unit':item['unit_id'],**s})
            for field in ('commitment_id','targets','leaves','target_bodies'):
                bad=copy.deepcopy(p)
                if field=='commitment_id':bad[field]='0'*64
                elif field=='targets':bad[field]=[]
                elif field=='leaves':bad[field].pop()
                else:bad[field][targets[0]]['producer']='wrong'
                controls+=require_refusal(lambda:verify(bad,c,targets))
            if p['siblings']:
                bad=copy.deepcopy(p);bad['siblings'][0]['hash']='0'*64;controls+=require_refusal(lambda:verify(bad,c,targets))
        runs[name]={'commitment':c,'ledger_bytes':(archive/name/'ledger.sqlite').stat().st_size,'queries':rows}
    # Actual late-adverse review on a COPY of the R5 ledger, not the frozen archive.
    import shutil
    with tempfile.TemporaryDirectory()as tmp:
        q=Path(tmp)/'copy.sqlite';shutil.copyfile(archive/'final-public-r5'/'ledger.sqlite',q)
        report=json.loads((archive/'final-public-r5'/'report.json').read_bytes());by={r['unit_id']:r['evidence_id']for r in report['tracks']}
        original=EvidenceIndex.from_ledger(q,report['ledger_tip'],'1'*64,'2'*64);p=original.prove([by[507]])
        with Ledger(q)as l:
            l.verify_evidence(by[506],'r6-adverse-review','fail',{'controlled_negative':True});new_tip=l.tip()
        newer=EvidenceIndex.from_ledger(q,new_tip,'1'*64,'2'*64);replacement=newer.prove([by[507]])
        assert verify(p,original.commitment,[by[507]])['targets'][by[507]]
        assert not verify(replacement,newer.commitment,[by[507]])['targets'][by[507]]
        controls+=require_refusal(lambda:verify(p,newer.commitment,[by[507]]))
    # Independent exhaustive tiny multiproof panel, including non-power-of-two padding.
    total=0;single_count=0
    for n in range(1,11):
        bodies={};reviews={}
        for i in range(n):
            v={'producer':'p','payload':{'i':i},'sources':[]};k=content_id('axiom-nexus/evidence/v1',v);bodies[k]=v;reviews[k]=[{'reviewer':'v','verdict':'pass','receipt_sha256':'3'*64}]
        idx=EvidenceIndex(bodies,reviews,'1'*64,'2'*64,'3'*64);ids=sorted(bodies)
        for mask in range(1,1<<n):
            t=[ids[i]for i in range(n)if mask>>i&1];p=idx.prove(t);v=verify(p,idx.commitment,t);assert all(v['targets'].values())and v['verified_leaf_count']==len(t);total+=1
            single_count+=sum(len(idx.prove([i])['siblings'])for i in t)-len(p['siblings'])
    # Actual 1,024 committed ledger records across 32 disjoint dependency chains.
    # Each query targets 4 chains; compare compact multiproofs with four single proofs.
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp)/'scale.sqlite';targets=[];start=time.monotonic_ns()
        with Ledger(p,2048)as l:
            for group in range(32):
                prior=None
                for i in range(32):
                    e=l.evidence(f'producer-{group}',{'group':group,'i':i,'payload':'x'*512},sources=[]if prior is None else [prior]);l.verify_evidence(e,'reviewer','pass',{'checked':True});prior=e
                targets.append(prior)
            tip=l.tip()
        build_start=time.monotonic_ns();idx=EvidenceIndex.from_ledger(p,tip,'1'*64,'2'*64);build_ns=time.monotonic_ns()-build_start
        queries=[]
        for i in range(8):
            t=targets[i*4:(i+1)*4];proof=idx.prove(t);v=verify(proof,idx.commitment,t);assert all(v['targets'].values())and v['ancestors']==128
            standalone=sum(len(enc(idx.prove([x])))for x in t);multi=len(enc(proof));assert multi<standalone
            queries.append({'proof_bytes':multi,'standalone_proof_bytes':standalone,'ancestors':v['ancestors'],'siblings':v['sibling_hashes']})
        scale={'ledger_bytes':p.stat().st_size,'nodes':1024,'edges':992,'index_build_ns':build_ns,'ledger_and_index_ns':time.monotonic_ns()-start,'queries':queries}
    receipt={'passed':True,'scope':'Selective custody against external audited-index commitment; not scientific proof/authentication or consensus. Archive source anchors independently pinned; stale-proof control tested on copy.', 'runs':runs,'tamper_controls':controls,'exhaustive_small_target_subsets':total,'sibling_hashes_avoided_small_cases':single_count,'scale':scale}
    (out/'study.json').write_bytes(enc(receipt));return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('frozen',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(run_study(a.archive,a.frozen,a.out),sort_keys=True))

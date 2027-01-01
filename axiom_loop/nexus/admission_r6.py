"""Selective transitive evidence admission against an externally pinned Merkle index.

The index is produced from an audited ledger snapshot. A verifier trusts an
independently distributed index commitment, NOT any root furnished alongside
an untrusted proof. This transports evidence custody, not mathematical truth.
"""
from __future__ import annotations
import hashlib,json,sqlite3,tempfile
from pathlib import Path
from .ledger import Ledger,canonical_json,content_id,_hash,LedgerError
from .admission_r5 import closure

SCHEMA='axiom-nexus/evidence-index/1'
EMPTY=hashlib.sha256(b'\x02').digest()

def enc(obj):return canonical_json(obj).encode('ascii')
def leaf(v):return hashlib.sha256(b'\x00'+enc(v)).digest()
def branch(a,b):return hashlib.sha256(b'\x01'+a+b).digest()
def digest(v):return hashlib.sha256(enc(v)).hexdigest()
def _proof_nodes(indices,n):
    p=set(indices);out=[]
    for level in range((n-1).bit_length()):
        missing={i^1 for i in p}-p
        out.extend((level,i) for i in sorted(missing))
        p={i//2 for i in p}
    return out

def _ancestor_ids(targets,table):
    pending=list(targets);seen=set()
    while pending:
        k=pending.pop()
        if k in seen:continue
        if k not in table:raise ValueError('missing ancestor')
        seen.add(k);pending.extend(table[k]['sources'])
    return seen

class EvidenceIndex:
    def __init__(self,body,verdicts,tip,manifest_sha,report_sha):
        for h in (tip,manifest_sha,report_sha):_hash(h)
        if not body or set(body)!=set(verdicts):raise ValueError('missing audit evidence')
        self.bodies=body;self.records=[];self.loc={}
        for i,k in enumerate(sorted(body)):
            _hash(k);v=body[k]
            if content_id('axiom-nexus/evidence/v1',v)!=k:raise ValueError('invalid evidence identity')
            src=v['sources'];reviews=verdicts[k]
            if src!=sorted(set(src)) or any(p not in body for p in src):raise ValueError('bad source closure')
            if len({r['reviewer']for r in reviews})!=len(reviews)or any(r['reviewer']==v['producer']or r['verdict']not in ('pass','fail')for r in reviews):raise ValueError('bad verification binding')
            self.records.append({'evidence_id':k,'producer':v['producer'],'sources':src,'reviews':sorted(reviews,key=lambda r:r['reviewer'])})
            self.loc[k]=i
        # Refuse cycles before any publication.
        closure(set(body),{r['evidence_id']:r['sources']for r in self.records},{r['evidence_id']:[v['verdict']for v in r['reviews']]for r in self.records})
        n=len(self.records);size=1<<(n-1).bit_length();self.levels=[[leaf(r)for r in self.records]+[EMPTY]*(size-n)]
        while len(self.levels[-1])>1:
            a=self.levels[-1];self.levels.append([branch(a[i],a[i+1])for i in range(0,len(a),2)])
        self.commitment={'schema':SCHEMA,'ledger_tip':tip,'manifest_sha256':manifest_sha,'report_sha256':report_sha,'count':n,'root':self.levels[-1][0].hex()}
    def prove(self,targets):
        if not targets or len(set(targets))!=len(targets):raise ValueError('invalid targets')
        targets=sorted(targets);table={r['evidence_id']:r for r in self.records}
        indices=sorted(self.loc[k]for k in _ancestor_ids(targets,table))
        return {'schema':SCHEMA,'commitment_id':digest(self.commitment),'targets':targets,
                'leaves':[{'index':i,'record':self.records[i]}for i in indices],
                'siblings':[{'level':l,'index':i,'hash':self.levels[l][i].hex()}for l,i in _proof_nodes(indices,len(self.records))],
                'target_bodies':{k:self.bodies[k]for k in targets}}

    @classmethod
    def from_run(cls,root,expected_tip,expected_manifest_sha,expected_report_sha):
        root=Path(root).resolve(strict=True)
        # External hashes come from an independently trusted release. Only the
        # selected body's content is transported; entire artifact validation is
        # a separate R5 gate.
        m=(root/'manifest.json').read_bytes();r=(root/'report.json').read_bytes()
        if hashlib.sha256(m).hexdigest()!=expected_manifest_sha or hashlib.sha256(r).hexdigest()!=expected_report_sha:raise ValueError('release digest changed')
        rr=json.loads(r)
        if rr['manifest_sha256']!=expected_manifest_sha or rr['ledger_tip']!=expected_tip:raise ValueError('wrong run anchor')
        return cls.from_ledger(root/'ledger.sqlite',expected_tip,expected_manifest_sha,expected_report_sha)

    @classmethod
    def from_ledger(cls,path,tip,manifest_sha,report_sha):
        _hash(tip)
        path=Path(path).resolve(strict=True)
        with tempfile.TemporaryDirectory()as tmp:
            target=Path(tmp)/'snapshot.sqlite'
            src=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True);dst=sqlite3.connect(target)
            try:src.backup(dst)
            finally:src.close();dst.close()
            with Ledger(target)as l:
                l.audit(anchor=tip)
                body={};reviews={}
                for eid,producer,raw in l.db.execute('SELECT evidence_id,producer,body FROM evidence'):
                    v=json.loads(raw)
                    if v['producer']!=producer or canonical_json(v)!=raw or content_id('axiom-nexus/evidence/v1',v)!=eid:raise LedgerError('invalid audited evidence')
                    body[eid]=v;reviews[eid]=[]
                for eid,who,verdict,receipt in l.db.execute('SELECT evidence_id,reviewer,verdict,receipt FROM verifications'):
                    if eid not in reviews:raise LedgerError('unbound verification')
                    rr=json.loads(receipt)
                    if canonical_json(rr)!=receipt:raise LedgerError('noncanonical verification')
                    reviews[eid].append({'reviewer':who,'verdict':verdict,'receipt_sha256':hashlib.sha256(receipt.encode('ascii')).hexdigest()})
                return cls(body,reviews,tip,manifest_sha,report_sha)


def verify(proof,expected_commitment,expected_targets):
    """Verify a canonical minimal multiproof + complete selected ancestor closure."""
    c=expected_commitment
    if type(c)is not dict or set(c)!={'schema','ledger_tip','manifest_sha256','report_sha256','count','root'}or c['schema']!=SCHEMA:raise ValueError('invalid external commitment')
    for k in ('ledger_tip','manifest_sha256','report_sha256','root'):_hash(c[k])
    n=c['count']
    if type(n)is not int or not 1<=n<=10**7:raise ValueError('index count bound')
    if type(proof)is not dict or set(proof)!={'schema','commitment_id','targets','leaves','siblings','target_bodies'}or proof['schema']!=SCHEMA or proof['commitment_id']!=digest(c):raise ValueError('commitment mismatch')
    if not expected_targets or len(set(expected_targets))!=len(expected_targets)or proof['targets']!=sorted(expected_targets):raise ValueError('target mismatch')
    tbl={};indices=[];values={}
    for e in proof['leaves']:
        if set(e)!={'index','record'}:raise ValueError('leaf schema')
        i=e['index'];r=e['record']
        if type(i)is not int or not 0<=i<n or (indices and i<=indices[-1]):raise ValueError('leaf ordering/range')
        if set(r)!={'evidence_id','producer','sources','reviews'}:raise ValueError('leaf fields')
        k=_hash(r['evidence_id']);src=r['sources'];reviews=r['reviews']
        if k in tbl or src!=sorted(set(src))or any(_hash(p)!=p for p in src):raise ValueError('source set')
        if any(set(v)!={'reviewer','verdict','receipt_sha256'}or v['verdict']not in ('pass','fail')or v['reviewer']==r['producer']for v in reviews):raise ValueError('review schema')
        names=[v['reviewer']for v in reviews]
        if names!=sorted(set(names)):raise ValueError('review ordering')
        for v in reviews:_hash(v['receipt_sha256'])
        tbl[k]=r;indices.append(i);values[i]=leaf(r)
    if not indices or list(tbl)!=sorted(tbl)or _ancestor_ids(expected_targets,tbl)!=set(tbl):raise ValueError('missing/extraneous ancestors')
    needed=_proof_nodes(indices,n)
    supplied=[(x['level'],x['index'])for x in proof['siblings']]
    if needed!=supplied:raise ValueError('noncanonical or incomplete siblings')
    sibling={}
    for x in proof['siblings']:
        if set(x)!={'level','index','hash'}or type(x['level'])is not int or type(x['index'])is not int:raise ValueError('sibling shape')
        sibling[(x['level'],x['index'])]=bytes.fromhex(_hash(x['hash']))
    for l in range((n-1).bit_length()):
        keys=set(values);next_values={}
        for i in sorted({i//2 for i in keys}):
            a=values.get(2*i,sibling.get((l,2*i)));b=values.get(2*i+1,sibling.get((l,2*i+1)))
            if a is None or b is None:raise ValueError('missing sibling')
            next_values[i]=branch(a,b)
        values=next_values
    if set(values)!={0}or values[0].hex()!=c['root']:raise ValueError('Merkle root mismatch')
    bodies=proof['target_bodies']
    if set(bodies)!=set(expected_targets):raise ValueError('target body coverage')
    for k,b in bodies.items():
        if content_id('axiom-nexus/evidence/v1',b)!=k or b['sources']!=tbl[k]['sources']or b['producer']!=tbl[k]['producer']:raise ValueError('target body mismatch')
    ok,stats=closure(set(tbl),{k:r['sources']for k,r in tbl.items()},{k:[v['verdict']for v in r['reviews']]for k,r in tbl.items()})
    return {'targets':{k:ok[k]for k in sorted(expected_targets)},'ancestors':stats['nodes'],'edges':stats['edges'],'sibling_hashes':len(needed),'verified_leaf_count':len(tbl),'commitment_id':digest(c),'proof_bytes':len(enc(proof))}

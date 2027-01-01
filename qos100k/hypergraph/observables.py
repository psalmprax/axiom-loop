"""Persistent exact-observable service for the QOS host quantum OS layer.
Different API from measurement-shot jobs: result is an exact expectation,
not a sequence of measurement outcomes. Limits apply; no arbitrary GPU or
arbitrary Clifford+T claim. Trust the host's local database permissions.
"""
from pathlib import Path
import argparse,hashlib,json,sqlite3,sys,uuid,time
from .engine import compile_state,pauli_mean,typed_gate_counts,Refused,Limits
from ..oslayer.ir import canonical,digest,valid_namespace,valid_job_id
MAX_BYTES=32<<20
VERSION='qos.observable.v1'
LIMITS=Limits(max_gates=1_000_000,max_form=64,max_phase_terms=500_000,max_products=4_000_000,max_quadratic_edges=500_000,max_fill=4_000_000)
def validate(req):
    if type(req)is not dict or set(req)!={'version','qubits','gates','queries'}or req['version']!=VERSION:raise Refused('observable ABI')
    n=req['qubits'];gs=req['gates'];qs=req['queries']
    if type(n)is not int or not 1<=n<=100000 or type(gs)is not list or len(gs)>LIMITS.max_gates or type(qs)is not list or not 1<=len(qs)<=16:raise Refused('observable request bounds')
    for g in gs:
        if type(g)is not list or not g or g[0]not in ('H','X','Z','CX','CZ','SWAP','CCZ') or any(type(i)is not int or not 0<=i<n for i in g[1:]):raise Refused('gate syntax')
    for q in qs:
        if type(q)is not dict or set(q)!={'x','z'}:raise Refused('query syntax')
        for s in q.values():
            if type(s)is not list or len(s)>n or any(type(i)is not int or not 0<=i<n for i in s) or len(set(s))!=len(s):raise Refused('invalid Pauli mask')
    raw=canonical(req)
    if len(raw)>MAX_BYTES:raise Refused('request byte cap')
    return raw

def evaluate(req,check=lambda:None):
    raw=validate(req);check();state=compile_state(req['qubits'],req['gates'],LIMITS)
    rows=[]
    for q in req['queries']:
        check();rows.append(pauli_mean(state,q['x'],q['z'],LIMITS))
    check()
    count=typed_gate_counts(req['gates'])
    return {'version':'qos.observable.result.v1','request_sha256':hashlib.sha256(raw).hexdigest(),'state_sha256':state.sha(),'width':state.n,'gate_counts':count,'static_toffoli_like':count.get('CCZ',0),'phase_terms':len(state.phase),'phase_expansion_products':state.work,'rows':rows,'scope':'exact signed Pauli expectations of affine-cubic hypergraph; no sampling or noisy backend'}

class Service:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.path)as db:
            db.execute('CREATE TABLE IF NOT EXISTS observable_jobs(id TEXT PRIMARY KEY, namespace TEXT NOT NULL, state TEXT NOT NULL, request BLOB NOT NULL, request_sha TEXT NOT NULL, backend_sha TEXT NOT NULL, result BLOB, result_sha TEXT, failure TEXT, lease TEXT, expires_ns INTEGER)')
            db.execute('CREATE INDEX IF NOT EXISTS observable_ns ON observable_jobs(namespace,state)')
            columns={r[1]for r in db.execute('PRAGMA table_info(observable_jobs)')}
            if 'lease'not in columns:db.execute('ALTER TABLE observable_jobs ADD COLUMN lease TEXT')
            if 'expires_ns'not in columns:db.execute('ALTER TABLE observable_jobs ADD COLUMN expires_ns INTEGER')
    @staticmethod
    def backend_id():
        p=Path(__file__).parent
        return digest({n:hashlib.sha256((p/n).read_bytes()).hexdigest()for n in ('engine.py','observables.py')})
    def submit(self,namespace,req):
        valid_namespace(namespace);raw=validate(req);jid=uuid.uuid4().hex;sha=hashlib.sha256(raw).hexdigest()
        with sqlite3.connect(self.path,isolation_level=None)as db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT COUNT(*) FROM observable_jobs').fetchone()[0]>=128:raise Refused('job count quota')
            if db.execute('SELECT COUNT(*) FROM observable_jobs WHERE namespace=? AND state IN (\'QUEUED\',\'RUNNING\')',(namespace,)).fetchone()[0]>=16:raise Refused('namespace queue quota')
            if db.execute('SELECT COALESCE(SUM(length(request)+COALESCE(length(result),0)),0) FROM observable_jobs').fetchone()[0]+len(raw)>512<<20:raise Refused('database payload quota')
            db.execute('INSERT INTO observable_jobs(id,namespace,state,request,request_sha,backend_sha) VALUES(?,?,?,?,?,?)',(jid,namespace,'QUEUED',raw,sha,self.backend_id()));db.commit()
        return jid
    def _row(self,db,ns,jid):
        valid_namespace(ns);valid_job_id(jid);db.row_factory=sqlite3.Row
        r=db.execute('SELECT * FROM observable_jobs WHERE id=? AND namespace=?',(jid,ns)).fetchone()
        if r is None:raise KeyError('unknown observable job in namespace')
        return r
    def status(self,ns,jid):
        with sqlite3.connect(self.path)as db:r=self._row(db,ns,jid)
        return {'job_id':jid,'state':r['state'],'failure':r['failure']}
    def cancel(self,ns,jid):
        with sqlite3.connect(self.path,isolation_level=None)as db:
            db.execute('BEGIN IMMEDIATE');r=self._row(db,ns,jid)
            if r['state'] in ('QUEUED','RUNNING'):
                db.execute("UPDATE observable_jobs SET state='CANCELLED',lease=NULL,expires_ns=NULL WHERE id=?",(jid,))
            db.commit()
        return self.status(ns,jid)
    def recover_stale(self,ns,jid):
        with sqlite3.connect(self.path,isolation_level=None)as db:
            db.execute('BEGIN IMMEDIATE');r=self._row(db,ns,jid)
            if r['state']!='RUNNING' or (r['expires_ns'] is not None and r['expires_ns']>time.time_ns()):raise Refused('no expired execution lease')
            db.execute("UPDATE observable_jobs SET state='FAILED',failure='expired lease; submit again',lease=NULL,expires_ns=NULL WHERE id=?",(jid,));db.commit()
        return self.status(ns,jid)
    def run(self,ns,jid):
        token=uuid.uuid4().hex;lease_ns=900_000_000_000
        with sqlite3.connect(self.path,isolation_level=None)as db:
            db.execute('BEGIN IMMEDIATE');r=self._row(db,ns,jid)
            if r['state']!='QUEUED':raise Refused('job not queued')
            if db.execute("SELECT COUNT(*) FROM observable_jobs WHERE state='RUNNING'").fetchone()[0]>=1:raise Refused('observable capacity already reserved')
            if r['request_sha']!=hashlib.sha256(r['request']).hexdigest()or r['backend_sha']!=self.backend_id():raise Refused('immutable request/backend mismatch')
            db.execute("UPDATE observable_jobs SET state='RUNNING',lease=?,expires_ns=? WHERE id=?",(token,time.time_ns()+lease_ns,jid));db.commit();raw=r['request']
        def check():
            with sqlite3.connect(self.path,isolation_level=None)as db:
                db.execute('BEGIN IMMEDIATE');r=self._row(db,ns,jid)
                if r['state']!='RUNNING' or r['lease']!=token or r['expires_ns']<=time.time_ns():raise Refused('execution lease lost or cancelled')
                db.execute('UPDATE observable_jobs SET expires_ns=? WHERE id=? AND lease=?',(time.time_ns()+lease_ns,jid,token));db.commit()
        try:
            result=evaluate(json.loads(raw),check);rs=canonical(result)
        except Exception as e:
            with sqlite3.connect(self.path)as db:db.execute("UPDATE observable_jobs SET state='FAILED',failure=?,lease=NULL,expires_ns=NULL WHERE id=? AND state='RUNNING' AND lease=?",(f'{type(e).__name__}: {e}',jid,token))
            raise
        with sqlite3.connect(self.path,isolation_level=None)as db:
            db.execute('BEGIN IMMEDIATE');r=self._row(db,ns,jid)
            if r['state']!='RUNNING' or r['lease']!=token or r['expires_ns']<=time.time_ns():raise Refused('cannot commit after lease loss')
            db.execute("UPDATE observable_jobs SET state='SUCCEEDED',result=?,result_sha=?,lease=NULL,expires_ns=NULL WHERE id=? AND lease=?",(rs,hashlib.sha256(rs).hexdigest(),jid,token));db.commit()
        return result
    def receipt(self,ns,jid,*,replay=False):
        with sqlite3.connect(self.path)as db:r=self._row(db,ns,jid)
        if r['state']!='SUCCEEDED':raise Refused('no completed observable result')
        if hashlib.sha256(r['request']).hexdigest()!=r['request_sha']or hashlib.sha256(r['result']).hexdigest()!=r['result_sha']or r['backend_sha']!=self.backend_id():raise Refused('receipt integrity mismatch')
        result=json.loads(r['result'])
        if replay and result!=evaluate(json.loads(r['request'])):raise Refused('deterministic replay mismatch')
        return {'job_id':jid,'state':r['state'],'namespace':ns,'request_sha256':r['request_sha'],'backend_identity':r['backend_sha'],'result_sha256':r['result_sha'],'deterministic_replay':replay,'result':result}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',default='qos-jobs.sqlite3');p.add_argument('--namespace',default='local');sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('submit');s.add_argument('request',type=Path)
    for name in ('run','receipt','cancel','status','recover-stale'):
        c=sub.add_parser(name);c.add_argument('job_id')
        if name=='receipt':c.add_argument('--replay',action='store_true')
    a=p.parse_args(argv);rt=Service(a.db);ns=a.namespace
    if a.cmd=='submit':
        if a.request.stat().st_size>MAX_BYTES:raise Refused('request file size')
        out={'job_id':rt.submit(ns,json.loads(a.request.read_text())),'state':'QUEUED'}
    elif a.cmd=='run':out=rt.run(ns,a.job_id)
    elif a.cmd=='cancel':out=rt.cancel(ns,a.job_id)
    elif a.cmd=='status':out=rt.status(ns,a.job_id)
    elif a.cmd=='recover-stale':out=rt.recover_stale(ns,a.job_id)
    else:out=rt.receipt(ns,a.job_id,replay=a.replay)
    print(json.dumps(out,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())

"""QOS compact 10M structured circuit service.
The only accepted IR describes the exact finite-range chain family.
Native Linux/WSL/Kaggle compiler g++ + OpenSSL libcrypto required.
Executable is compiled from bundled source; no arbitrary commands in jobs.
"""
from pathlib import Path
import hashlib,json,sqlite3,subprocess,argparse,uuid,time
from ..oslayer.ir import canonical,digest,valid_namespace,valid_job_id
VERSION='qos.stream.phasechain.v1'
class Refused(ValueError):pass
def validate(req):
    if type(req)is not dict or set(req)!={'version','qubits','cubic_tiles'}or req['version']!=VERSION:raise Refused('compact phase-chain ABI')
    n,k=req['qubits'],req['cubic_tiles']
    if type(n)is not int or type(k)is not int or not 4<=n<=10000000 or (n-1)%3 or not 1<=k<=(n-1)//3:raise Refused('unsupported compact size')
    return canonical(req)
def verify_metrics(req,r):
    n,k=req['qubits'],req['cubic_tiles'];m=(n-1)//3
    d={'width':n,'connected_chain_edges':n-1,'cubic_tiles':k,'baseline_total_gates':2*n-1+2*k,'optimized_total_gates':2*n-1+3*k,'baseline_CCZ':2*k,'optimized_CCZ':k,'basis_lanes_tested':64,'actual_wire_bit_checks':64*n,'phase_discrepancies':0,'local_dirty_controls':16*k,'passed':True}
    if any(r.get(key)!=v for key,v in d.items()):raise Refused('native receipt counters')
    if len(r.get('observables',[]))!=9 or any(x.get('query')!=i or not x.get('matched_literal')for i,x in enumerate(r['observables'])):raise Refused('native observable receipt')
    # Independent analytical global query: CZ linear boundary cancels; each
    # cubic tile contributes (a+b)(c+d) after Z correction, averages to 1/2.
    sign=(-1)**(m+k+1-int(k==m));a=r['observables'][7];z=r['observables'][8]
    if (a['numerator'],a['denominator_exponent'])!=(sign,k):raise Refused('independent global phase-witness mismatch')
    if (z['numerator'],z['denominator_exponent'])!=(1,int(k==m)):raise Refused('independent tail stabilizer mismatch')
    return {'global_transfer_analytic':True,'tail_stabilizer_analytic':True,'scope':'exact ideal phase-chain only; no ideal sample error extrapolation or noise guarantee'}
def sha(p):
    with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Service:
    def __init__(self,db,builddir):
        self.db=Path(db);self.db.parent.mkdir(exist_ok=True,parents=True);self.builddir=Path(builddir);self.builddir.mkdir(exist_ok=True,parents=True)
        self.source=Path(__file__).with_name('stream.cpp');self.binary=self.builddir/'qos-phasechain'
        with sqlite3.connect(self.db)as d:d.execute('CREATE TABLE IF NOT EXISTS phasechain_jobs(id TEXT PRIMARY KEY, ns TEXT, state TEXT, request BLOB, request_sha TEXT, source_sha TEXT, result BLOB, result_sha TEXT, binary_sha TEXT, lease TEXT, expires_ns INTEGER, failure TEXT)')
    def build(self):
        # The command and source are fixed by the implementation, not user IR.
        target=self.builddir/('build-'+uuid.uuid4().hex)
        try:
            subprocess.run(['g++','-O3','-std=c++17',str(self.source),'-o',str(target),'-lcrypto'],check=True,timeout=120,capture_output=True)
            target.replace(self.binary)
        finally:
            target.unlink(missing_ok=True)
        return {'source_sha256':sha(self.source),'binary_sha256':sha(self.binary)}
    def submit(self,ns,req):
        valid_namespace(ns);raw=validate(req);jid=uuid.uuid4().hex
        with sqlite3.connect(self.db)as d:
            if d.execute('SELECT COUNT(*) FROM phasechain_jobs').fetchone()[0]>=128:raise Refused('compact job capacity')
            d.execute('INSERT INTO phasechain_jobs(id,ns,state,request,request_sha,source_sha) VALUES(?,?,?,?,?,?)',(jid,ns,'QUEUED',raw,hashlib.sha256(raw).hexdigest(),sha(self.source)))
        return jid
    def _row(self,d,ns,jid):
        valid_namespace(ns);valid_job_id(jid);d.row_factory=sqlite3.Row;r=d.execute('SELECT * FROM phasechain_jobs WHERE id=? AND ns=?',(jid,ns)).fetchone()
        if r is None:raise KeyError('unknown compact job')
        return r
    def status(self,ns,jid):
        with sqlite3.connect(self.db)as d:r=self._row(d,ns,jid)
        return {'job_id':jid,'state':r['state'],'failure':r['failure']}
    def cancel(self,ns,jid):
        with sqlite3.connect(self.db)as d:
            r=self._row(d,ns,jid)
            if r['state'] in ('QUEUED','RUNNING'):d.execute("UPDATE phasechain_jobs SET state='CANCELLED',lease=NULL,expires_ns=NULL WHERE id=?",(jid,))
        return self.status(ns,jid)
    def recover(self,ns,jid):
        with sqlite3.connect(self.db)as d:
            r=self._row(d,ns,jid)
            if r['state']!='RUNNING'or r['expires_ns']>time.time_ns():raise Refused('no expired execution')
            d.execute("UPDATE phasechain_jobs SET state='FAILED',failure='expired lease; submit again',lease=NULL WHERE id=?",(jid,))
        return self.status(ns,jid)
    def run(self,ns,jid):
        token=uuid.uuid4().hex
        with sqlite3.connect(self.db,isolation_level=None)as d:
            d.execute('BEGIN IMMEDIATE');r=self._row(d,ns,jid)
            if r['state']!='QUEUED' or d.execute("SELECT COUNT(*) FROM phasechain_jobs WHERE state='RUNNING'").fetchone()[0]:raise Refused('compact capacity busy or not queued')
            if hashlib.sha256(r['request']).hexdigest()!=r['request_sha']or sha(self.source)!=r['source_sha']:raise Refused('request/source integrity')
            req=json.loads(r['request']);validate(req);d.execute("UPDATE phasechain_jobs SET state='RUNNING',lease=?,expires_ns=? WHERE id=?",(token,time.time_ns()+300_000_000_000,jid));d.commit()
        try:
            build=self.build();r=json.loads(subprocess.check_output([str(self.binary.resolve()),str(req['qubits']),str(req['cubic_tiles'])],timeout=120,text=True))
            cert=verify_metrics(req,r);assert sha(self.binary)==build['binary_sha256']
            result={'native':r,'independent':cert,**build};blob=canonical(result)
        except Exception as e:
            with sqlite3.connect(self.db)as d:d.execute("UPDATE phasechain_jobs SET state='FAILED',failure=?,lease=NULL WHERE id=? AND lease=?",(str(e),jid,token))
            raise
        with sqlite3.connect(self.db,isolation_level=None)as d:
            d.execute('BEGIN IMMEDIATE');r=self._row(d,ns,jid)
            if r['state']!='RUNNING'or r['lease']!=token or r['expires_ns']<=time.time_ns():raise Refused('execution lease lost')
            d.execute("UPDATE phasechain_jobs SET state='SUCCEEDED',result=?,result_sha=?,binary_sha=?,lease=NULL,expires_ns=NULL WHERE id=? AND lease=?",(blob,hashlib.sha256(blob).hexdigest(),build['binary_sha256'],jid,token));d.commit()
        return result
    def receipt(self,ns,jid):
        with sqlite3.connect(self.db)as d:r=self._row(d,ns,jid)
        if r['state']!='SUCCEEDED':raise Refused('no completed receipt')
        if hashlib.sha256(r['request']).hexdigest()!=r['request_sha']or hashlib.sha256(r['result']).hexdigest()!=r['result_sha']or sha(self.source)!=r['source_sha']:raise Refused('receipt integrity')
        result=json.loads(r['result']);verify_metrics(json.loads(r['request']),result['native'])
        return {'job_id':jid,'namespace':ns,'state':r['state'],'request_sha256':r['request_sha'],'result_sha256':r['result_sha'],'result':result}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',default='qos-jobs.sqlite3');p.add_argument('--build-dir',default='qos-native-build');p.add_argument('--namespace',default='local');sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('submit');s.add_argument('--qubits',type=int,default=10_000_000);s.add_argument('--cubic-tiles',type=int,default=50000)
    for x in ('run','status','receipt','cancel','recover-stale'):sub.add_parser(x).add_argument('job_id')
    a=p.parse_args(argv);rt=Service(a.db,a.build_dir);ns=a.namespace
    if a.cmd=='submit':r={'job_id':rt.submit(ns,{'version':VERSION,'qubits':a.qubits,'cubic_tiles':a.cubic_tiles}),'state':'QUEUED'}
    elif a.cmd=='recover-stale':r=rt.recover(ns,a.job_id)
    else:r=getattr(rt,a.cmd)(ns,a.job_id)
    print(json.dumps(r,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())

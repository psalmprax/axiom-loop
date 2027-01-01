import sqlite3,pytest,shutil
from .service import Service,VERSION,Refused,verify_metrics
def req():return {'version':VERSION,'qubits':10,'cubic_tiles':2}
def test_persistent(tmp_path):
    if not shutil.which('g++'):pytest.skip('native compiler absent')
    s=Service(tmp_path/'jobs.sqlite',tmp_path/'build');j=s.submit('a',req())
    with pytest.raises(KeyError):s.run('b',j)
    r=s.run('a',j);assert r['independent']['global_transfer_analytic']
    a=Service(tmp_path/'jobs.sqlite',tmp_path/'build').receipt('a',j);assert a['result']==r
    with sqlite3.connect(s.db)as d:d.execute('UPDATE phasechain_jobs SET result=? WHERE id=?',(b'{}',j))
    with pytest.raises(Refused):s.receipt('a',j)
def test_refuse_cancel(tmp_path):
    s=Service(tmp_path/'jobs.sqlite',tmp_path/'build');r=req();r['qubits']=10000001
    with pytest.raises(Refused):s.submit('a',r)
    j=s.submit('a',req());assert s.cancel('a',j)['state']=='CANCELLED'
    with pytest.raises(Refused):s.run('a',j)

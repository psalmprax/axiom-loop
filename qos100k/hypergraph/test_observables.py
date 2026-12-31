from .observables import *
import pytest
def req():return {'version':VERSION,'qubits':3,'gates':[['H',0],['H',1],['H',2],['CCZ',0,1,2]],'queries':[{'x':[0],'z':[]}]}
def test_persistent(tmp_path):
    p=tmp_path/'jobs';a=Service(p);j=a.submit('teamA',req())
    with pytest.raises(KeyError):a.run('teamB',j)
    b=Service(p);r=b.run('teamA',j);assert r['rows'][0]['numerator']==1 and r['rows'][0]['denominator_exponent']==1
    assert Service(p).receipt('teamA',j,replay=True)['result']==r
def test_cancel_invalid_tamper(tmp_path):
    p=tmp_path/'jobs';a=Service(p);j=a.submit('local',req());a.cancel('local',j)
    with pytest.raises(Refused):a.run('local',j)
    r=req();r['queries'][0]['x']=[0,0]
    with pytest.raises(Refused):a.submit('local',r)
    j=a.submit('local',req());a.run('local',j)
    with sqlite3.connect(p)as db:db.execute('UPDATE observable_jobs SET result=? WHERE id=?',(b'{}',j))
    with pytest.raises(Refused):a.receipt('local',j)
def test_expired_lease(tmp_path):
    p=tmp_path/'jobs';a=Service(p);j=a.submit('local',req())
    with sqlite3.connect(p)as db:db.execute("UPDATE observable_jobs SET state='RUNNING',lease='stale',expires_ns=1 WHERE id=?",(j,))
    assert a.recover_stale('local',j)['state']=='FAILED'
    with pytest.raises(Refused):a.run('local',j)

"""Small actual R3 DB and R4 anchor trust/negative controls."""
from pathlib import Path
import tempfile,sys,copy,json,sqlite3,hashlib
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'proof'))
sys.path.insert(0,str(P.parents[1]/'qos-r3/optimizer'))
from checkpoint_optimizer import run
from checkpoint_reopen import issue_anchor,reopen,digest,ProofRefusal
from dense_process import circuit,equivalent
def refuse(f):
    try:f()
    except (ValueError,TypeError,RuntimeError,AssertionError):return True
    return False
def main():
 with tempfile.TemporaryDirectory()as t:
    db=Path(t)/'fixture.sqlite'
    src=circuit(4,[['X',0],['X',0],['CX',0,1],['CCX',0,1,2],['CCX',1,0,2],['H',2],['Z',3]])
    r=run(src,db);candidate=r['circuit'];receipt=r['receipt']
    assert equivalent(src,candidate)['equal']
    # Force SQLite checkpoint2 disk seal.
    con=sqlite3.connect(db);con.execute('PRAGMA wal_checkpoint(TRUNCATE)');con.close()
    issued=issue_anchor(src,candidate,receipt,db)
    pin=issued['anchor_sha256'];anchor=issued['anchor'];good=reopen(src,candidate,receipt,db,anchor=anchor,trusted_anchor_sha256=pin)
    assert good['mode']=='warm_external_anchor'and not good['anf_recomputed']
    # Without a trusted digest, anchor is irrelevant and full replay is required.
    cold=reopen(src,candidate,receipt,db,anchor=anchor);assert cold['mode']=='full_unanchored'and cold['anf_recomputed']
    bad=copy.deepcopy(anchor);bad['checkpoint_sha256']='0'*64
    controls={'bad_anchor':refuse(lambda:reopen(src,candidate,receipt,db,anchor=bad,trusted_anchor_sha256=pin)),
        'wrong_external_digest':refuse(lambda:reopen(src,candidate,receipt,db,anchor=anchor,trusted_anchor_sha256='0'*64)),
        'rehashed_bad_anchor_same_external_pin':refuse(lambda:reopen(src,candidate,receipt,db,anchor={**anchor,'chain_head':'0'*64},trusted_anchor_sha256=pin)),
        'rehashed_bad_anchor_does_not_match_db':refuse(lambda:reopen(src,candidate,receipt,db,anchor=bad,trusted_anchor_sha256=digest(bad))),
        'changed_candidate':refuse(lambda:reopen(src,{**candidate,'measure':[]},receipt,db,anchor=anchor,trusted_anchor_sha256=pin))}
    wal=Path(str(db)+'-wal');wal.write_bytes(b'fake');controls['unsealed_WAL']=refuse(lambda:reopen(src,candidate,receipt,db,anchor=anchor,trusted_anchor_sha256=pin));wal.unlink()
    with db.open('ab')as f:f.write(b'bad')
    controls['modified_db_bytes']=refuse(lambda:reopen(src,candidate,receipt,db,anchor=anchor,trusted_anchor_sha256=pin))
    assert all(controls.values())
    out=dict(passed=True,warm=good['mode'],cold=cold['mode'],source_gate_count=len(src['gates']),candidate_gate_count=len(candidate['gates']),controls=controls,source_hash=hashlib.sha256((P.parent/'proof'/'checkpoint_reopen.py').read_bytes()).hexdigest())
    (P/'anchor-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()

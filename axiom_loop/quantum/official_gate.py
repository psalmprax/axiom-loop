"""Fail-closed competition receipts. Partial/staged/analytic results never promote.

This does not authenticate a third party's claimed receipt; it accepts local
receipts only from an explicitly trusted run, with pinned input and verifier
identities. The checkpoint audit reconstructs the official scoring formula
but labels the result separately from an official verifier return.
"""
from pathlib import Path
import hashlib,json,math,struct,argparse,zipfile
from .controller import atomic

SHOTS={'dqi':102400,'invsqrt':200540928,'chemistry':78016}
KEY={'dqi':'circuit_sha256','invsqrt':'circuit_sha256','chemistry':'submission_sha256'}

def sha(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def validate_receipt(task,receipt,expected_hash):
    if task not in SHOTS:raise ValueError("unknown benchmark")
    if receipt.get('status')!='PASS' or receipt.get('verified_shots')!=SHOTS[task] or receipt.get(KEY[task])!=expected_hash:
        raise ValueError("not a full official receipt for this candidate")
    score=receipt.get('score')
    if not isinstance(score,(int,float)) or not math.isfinite(score) or score<=0:raise ValueError("invalid score")
    return score

def promotion(task,baseline,candidate,baseline_hash,candidate_hash,*,salts):
    """Require paired official full receipts on distinct predeclared salts."""
    salts=tuple(salts)
    if len(set(salts))!=len(salts) or len(salts)<2:
        raise ValueError("need distinct salts")
    scores=[]
    for salt in salts:
        a=validate_receipt(task,baseline[salt],baseline_hash)
        b=validate_receipt(task,candidate[salt],candidate_hash)
        scores.append((salt,a,b))
    return dict(promote=baseline_hash!=candidate_hash and all(b<a for _,a,b in scores),paired=scores)

def audit_dqi(circuit,checkpoint,*,salt):
    # The official functions and simulator are loaded only for this check.
    import numpy as np,kickmix as km
    from dqi import verify_submission_dqi as official
    c=Path(circuit);p=Path(checkpoint);saved=json.loads(p.read_text());ident=saved['identity']
    spec=official.ProblemSpecDQI.benchmark_instance();N=spec.num_shots;B=ident['batch_size']
    assert B>0 and N==SHOTS['dqi'] and N%B==0
    expected=dict(circuit_sha256=sha(c),verifier_sha256=sha(official.__file__),kickmix_sha256=sha(km.__file__),salt=salt,batch_size=B,num_shots=N,max_workers=1)
    if ident!=expected:raise ValueError("checkpoint identities differ")
    starts=list(range(0,N,B))
    seeds=np.random.SeedSequence(official._initial_seed(expected['circuit_sha256'],salt),pool_size=8).generate_state(8*len(starts),dtype=np.uint64).reshape(-1,2,4)
    if len(saved['completed'])!=len(starts):raise ValueError("incomplete checkpoint")
    totals=[0,0,0]
    for i,(start,e) in enumerate(zip(starts,saved['completed'])):
        task=[start,int.from_bytes(seeds[i,0],'little'),int.from_bytes(seeds[i,1],'little')]
        if e['task']!=task:raise ValueError("batch seed or index mismatch")
        a,b,t,op=e['result']
        if any(type(x) is not int or x<0 for x in (a,b,t)) or a+b>B or t!=sum(op.get(k,0) for k in ('CCX','CCZ')):
            raise ValueError("invalid batch accounting")
        for j,x in enumerate((a,b,t)):totals[j]+=x
    with c.open('rb') as f:
        header=f.read(104);version,q,nb,nr,*counts=struct.unpack_from('<4I9Q',header,16)
    if version!=2 or q<spec.n*spec.degree or q>100000:raise ValueError("unexpected KMB header")
    eps=official.clopper_pearson_upper_bound(totals[0]+totals[1],N,log2_delta=official.DEFAULT_LOG2_DELTA)
    if eps>=1/16:raise ValueError("official acceptance error threshold exceeded")
    r=official.repetition_overhead(eps);t=totals[2]/N
    return dict(status='COMPLETE_OFFICIAL_BATCHES_SCORE_RECONSTRUCTED',identity=ident,checkpoint_sha256=sha(p),verified_shots=N,num_qubits=q,num_bits=nb,num_ops=counts[0],
                value_errors=totals[0],phase_errors=totals[1],effective_error_rate=eps,repetition_factor=r,toffoli_count=t,score=r*q*q*t,
                official_final_receipt=False,qualification='The official verifier completed every sample batch; final reaction-depth/receipt generation did not return. Score reconstructed using the same official functions. Not promotion evidence.')

def chemistry_hash(directory):
    d=Path(directory);files=sorted(d.glob('angle_k_*.kmb'),key=lambda p:int(p.stem.split('_')[-1]))
    if len(files)!=15 or [int(p.stem.split('_')[-1]) for p in files]!=list(range(15)):raise ValueError("unexpected chemistry family")
    h=hashlib.sha256()
    for p in files:
        with p.open('rb') as f:
            while b:=f.read(1<<20):h.update(b)
    with zipfile.ZipFile(d/'submission.npz') as z:
        for k in ('U','W','H2_I','H1_I','Hsym_lower','tree_edges'):
            h.update(z.read(k+'.npy'))
    return h.hexdigest()

def audit_portfolio(root,runs,out):
    r=Path(root);runs=Path(runs);c=r/'r4/candidate';prior=r/'r4/results'
    hashes={'dqi':sha(c/'dqi.kmb'),'invsqrt':sha(c/'invsqrt.kmb'),'chemistry':chemistry_hash(c/'dfthcsos')}
    reports={}
    for task in ('invsqrt','chemistry'):
        reports[task]={}
        for salt,name in [('', 'default'),('research-r2-salt1','salt1')]:
            p=prior/f'{task}-{name}.json';receipt=json.loads(p.read_text());validate_receipt(task,receipt,hashes[task])
            reports[task][salt]=dict(receipt=receipt,receipt_sha256=sha(p),provenance='previous local official verifier receipt; salt label from R4 snapshot')
    reports['dqi']={}
    for salt,p in [('',prior/'dqi-default-checkpoint.json'),('AXIOM-Q-2026-12-25-holdout-1',runs/'dqi-salt-holdout1.checkpoint.json')]:
        reports['dqi'][salt]=audit_dqi(c/'dqi.kmb',p,salt=salt)
    result=dict(hashes=hashes,reports=reports,promotion='NOT_AUTHORIZED_OR_CERTIFIED',qualification='Existing candidates, not R20 or AXIOM-Q kernels. DQI final official receipts are absent.')
    atomic(out,result)
    for task,rec in reports.items():
        print(task,[(s,(v.get('receipt') or v)['score'],(v.get('receipt') or v)['verified_shots']) for s,v in rec.items()])
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('quantum_root');p.add_argument('runs');p.add_argument('output')
    a=p.parse_args();audit_portfolio(a.quantum_root,a.runs,a.output)

"""Fail-closed scoped admission control; mathematical proof is externally verified."""
from pathlib import Path
from fractions import Fraction
import hashlib,json,math
from scipy.stats import beta
TARGET=Fraction(1,10**23);N=10_000_000
MODEL='independent-categorical-pauli-full-circuit'
def req(x,m):
    if not x:raise ValueError(m)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def exact(v):
    req(isinstance(v,str),'exact fraction string required')
    q=Fraction(v);req(0<=q<=1,'probability domain');return q
def pinned_file(root,ref,expected):
    req(isinstance(ref,dict)and set(ref)=={'path','sha256'},'file reference')
    p=(root/ref['path']).resolve();req(p.is_relative_to(root.resolve())and p.is_file(),'file within root')
    req(expected==ref['sha256']==sha(p),'external file pin')
    return p
def admit(r,*,root,expected_campaign,expected_contract,expected_producers,expected_proof_pins):
    """External pins bind verifier-generated artifacts, not claimant-provided trust.
    This checks admission structure and exact normalization; does not itself
    prove unseen mathematics. No sample-only promotion to ultra-rare target.
    """
    root=Path(root)
    req(r['problem_id']==expected_campaign,'campaign')
    req(r['model_contract']==expected_contract and r['model_contract']['family']==MODEL,'model/rounds/noise mismatch')
    req(type(r['logical_target'])is int and r['logical_target']==N,'10M workload')
    req(type(r['modeled_physical'])is int and r['modeled_physical']>0,'resource count')
    req(r['evidence_kind'] in ('mathematical_bound','sample_only'),'scope')
    rows=r['basis_rows'];req(type(rows)is list and len(rows)==2 and {x['basis']for x in rows}=={'x','z'},'both bases')
    out=[]
    for b in rows:
        axis=b['basis'];exp=expected_producers[axis]
        pinned_file(root,b['source_ref'],exp['source_sha256']);pinned_file(root,b['decoder_ref'],exp['decoder_sha256'])
        req(b['model_sha256']==exp['model_sha256'],'actual circuit fingerprint')
        if r['evidence_kind']=='mathematical_bound':
            # proof verifier is externally pinned. File binds source and
            # decoder, model, basis, normalization and exact probability.
            f=pinned_file(root,b['proof_ref'],expected_proof_pins[axis]);z=json.loads(f.read_text())
            req(z.get('passed') is True and z['problem_id']==expected_campaign and z['basis']==axis,'proof result')
            req(z['scope']==MODEL and z['model_sha256']==exp['model_sha256'] and z['decoder_sha256']==exp['decoder_sha256'] and z['source_sha256']==exp['source_sha256'],'proof provenance')
            req(z['unit']=='per-memory-per-basis' and b['unit']==z['unit'],'probability normalization')
            upper=exact(z['upper']);req(upper==exact(b['upper']),'receipt probability mismatch')
        else:
            shots,fail=b['shots'],b['failures'];req(type(shots)is int and type(fail)is int and shots>0 and 0<=fail<=shots,'sample counts')
            req(b['unit']=='per-memory-per-basis','sample normalization')
            # Familywise one-sided 95% independent two-basis confidence.
            upper=float(beta.ppf(.975,fail+1,shots-fail))if fail<shots else 1.
            req(not b.get('proof_ref'),'sample cannot carry proof')
        out.append(upper)
    if r['evidence_kind']=='sample_only':
        return dict(passed=True,evidence_kind='sample_only',target_admitted=False,confidence_joint_upper=min(1.,N*sum(out)),reason='observed finite software shots not exact probability certificate')
    joint=min(Fraction(1),N*sum(out));req(joint==exact(r['claimed_joint_upper']),'incorrect 10M/two-basis union')
    return dict(passed=True,evidence_kind='mathematical_bound',target_admitted=joint<=TARGET,joint_upper=str(joint),reason='exact proof artifacts externally verified under identical model; no hardware claim')

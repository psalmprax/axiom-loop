"""Independent R4 incremental admission audit, including explicit trust-boundary negative."""
from pathlib import Path
import sys,json,copy,hashlib,gzip,time
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'proof'))
from incremental_proof import certify,digest,ProofRefusal,metric,identity
from panel import panels
from dense_process import equivalent,circuit

def refuses(fn):
    try:fn()
    except (ValueError,TypeError,RuntimeError,AssertionError):return True
    return False
def run():
    controls={};positive,negative=panels();totals=dict(positive=0,negative=0,amplitudes=0,choi_entries=0,mixed_entries=0)
    for a,b,label in positive+negative:
        exact=equivalent(a,b);ok=exact['equal']
        if ok:assert certify(a,b)['passed']is True
        else:assert refuses(lambda:certify(a,b)),label
        totals['positive'if ok else'negative']+=1
        for key,field in [('amplitudes','amplitudes'),('choi_entries','choi_matrix_entries'),('mixed_entries','mixed_matrix_entries')]:totals[key]+=exact.get(field,0)
    # A crossing added only in candidate must force union partition. False
    # candidate cannot pass by source-only component boundary.
    a=circuit(4,[['CX',0,1],['CX',2,3]])
    b=circuit(4,[['CX',0,1],['CX',2,3],['CX',1,2]])
    controls['candidate_only_cross_link']=refuses(lambda:certify(a,b));assert not equivalent(a,b)['equal']
    # Same circuit identity on disjoint relabeled supports, including two
    # nonlinear control orderings and independent barriers.
    g=[['CCX',0,1,2],['CCX',1,0,2],['CCX',3,4,5],['CCX',4,3,5],['H',2],['H',5]]
    a=circuit(6,g);b=circuit(6,[['H',2],['H',5]])
    v=certify(a,b);assert v['counts']['same_run_reused_regions']==1 and v['counts']['fresh_anf_regions']==1
    assert equivalent(a,b)['equal'];pin=digest(v)
    resumed=certify(a,b,prior_certificate=v,trusted_prior_sha256=pin)
    assert resumed['counts']['trusted_reused_regions']==1 and resumed['new_anf_work']==0
    cold=certify(a,b,prior_certificate=v)
    assert cold['counts']['trusted_reused_regions']==0 and cold['counts']['fresh_anf_regions']==1
    controls['cross_run_pinned_reuse']=True;controls['unanchored_old_cache_ignored']=True
    corrupt=copy.deepcopy(v);key=next(iter(corrupt['proofs']));corrupt['proofs'][key]['anf_sha256']='0'*64
    controls['tampered_cache_original_anchor']=refuses(lambda:certify(a,b,prior_certificate=corrupt,trusted_prior_sha256=pin))
    controls['wrong_anchor']=refuses(lambda:certify(a,b,prior_certificate=v,trusted_prior_sha256='0'*64))
    # A self-rehashed malicious certificate can only be used if the caller
    # explicitly violates the external trusted-anchor requirement. Record
    # as a trust boundary, never as an acceptable default.
    s=circuit(3,[['CCX',0,1,2],['CCX',1,0,2]])
    good=circuit(3,[]);bad=circuit(3,[['CCX',0,1,2]])
    cert=certify(s,good);f=copy.deepcopy(cert);oldkey=next(iter(f['proofs']));p=f['proofs'].pop(oldkey)
    # All local measurements empty in component proof.
    ls=dict(s,measure=[]);lb=dict(bad,measure=[])
    from incremental_proof import _key
    p['candidate_sha256']=digest(lb);p['candidate_metric']=metric(lb)
    newkey=_key(digest(ls),digest(lb),f['limits']);f['proofs'][newkey]=p
    controls['forged_rehashed_untrusted_without_anchor']=refuses(lambda:certify(s,bad,prior_certificate=f))
    controls['forged_rehashed_with_real_external_anchor']=refuses(lambda:certify(s,bad,prior_certificate=f,trusted_prior_sha256=digest(cert)))
    deliberate_violation=certify(s,bad,prior_certificate=f,trusted_prior_sha256=digest(f))
    assert deliberate_violation['passed'] and not equivalent(s,bad)['equal']
    controls['all_controls_passed']=all(controls.values());assert controls['all_controls_passed']
    # Region budget exhaustion vs full-fallback exact proof.
    controls['partition_cap_refusal']=refuses(lambda:certify(a,b,max_regions=1,fallback=False))
    fb=certify(a,b,max_regions=1,fallback=True);assert fb['mode']=='full_fallback'
    # Actual fresh full-size R1→R2 admission, test independently with fresh
    # local dirty bitplanes across actual compiled gates, using pure Python ints.
    large=[];root=P.parents[1]
    import random
    for tag in ('primary','heldout'):
        sp=root/'qos100k/compiler/output'/f'{tag}-source.json.gz';cp=root/'qos-r2/compiler/output'/f'{tag}-v3-optimized.json.gz'
        with gzip.open(sp,'rt')as z:src=json.load(z)
        with gzip.open(cp,'rt')as z:dst=json.load(z)
        t=time.monotonic();z=certify(src,dst);assert z['passed'];elapsed=time.monotonic()-t
        # Independent actual output comparison with fresh dirty inputs.
        rng=random.Random(20261231163377+(tag=='heldout'));base=[rng.getrandbits(64)for i in range(100000)]
        def replay(c):
            x=base.copy()
            for op,*q in c['gates']:
                if op=='CX':x[q[1]]^=x[q[0]]
                elif op=='CCX':x[q[2]]^=x[q[0]]&x[q[1]]
                else:raise ValueError(op)
            return x
        x,y=replay(src),replay(dst);assert x==y
        assert z['source_sha256']==digest(src)and z['candidate_sha256']==digest(dst)
        large.append(dict(tag=tag,source=z['source_sha256'],candidate=z['candidate_sha256'],regions=z['counts']['regions'],proofs=len(z['proofs']),fresh_work=z['new_anf_work'],dirty_wire_bit_checks=6400000,all_equal=True,proof_seconds=elapsed,source_metric=metric(src),candidate_metric=metric(dst)))
    out=dict(passed=True,**totals,controls=controls,trust_boundary=dict(self_rehashed_digest_deliberately_trusted_accepts_false_equivalence=True,warning='requires caller to violate external authenticated anchor contract; no-anchor and real-anchor cases refuse'),actual100k=large,source_hash=identity())
    (P/'proof-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':run()

"""Exact packing all six frozen R5 certified tile profiles, bounded by incumbent cost."""
import hashlib,itertools,json,math
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];D=ROOT/'qos-nexus-qec-r5/composition/optimized';S=10**100;N=10_000_000
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load():
    original=json.loads((D/'certificate.json').read_text());ref=json.loads((D/'refined-certificate.json').read_text())
    rows={tuple(x['tag'] for x in r['components']):r for r in original['tiles']}
    tags=sorted(rows,key=lambda t:(len(t),t));profiles=[]
    for tag in tags:
        r=rows[tag]
        for c in r['components']:
            assert sha(D/f"{c['tag']}-matrix.json")==c['matrix_sha256']
            assert sha(D/f"{c['tag']}-decoder.txt")==c['decoder_sha256']
        q=sum(F(**v) for v in r['basis_upper'].values())*S;assert q.denominator==1
        profiles.append(dict(tag=list(tag),blocks=r['inner_blocks'],capacity=r['capacity'],q=int(q),basis_upper=r['basis_upper']))
    assert len(profiles)==6
    return profiles,ref
def search(relaxed=False):
    p,ref=load();single=p[:3];multi=p[3:];assert [a['tag'][0] for a in single]==['n2047-t18','n2047-t19','n2047-t22']
    a,b,c=single;assert a['capacity']>b['capacity']>c['capacity'] and a['q']>b['q']>c['q']
    qmax=(F(1,10**23) if relaxed else F(**ref['joint_upper']))*S;assert qmax.denominator==1;qmax=int(qmax);imax=ref['inner_blocks']
    best=None;vis=0;feasible=0;multi_cases=0;rejected=0
    bounds=[min(imax//x['blocks'],qmax//x['q']) for x in multi]
    for ms in itertools.product(*(range(v+1) for v in bounds)):
        k0=sum(x['capacity']*m for x,m in zip(multi,ms));i0=sum(x['blocks']*m for x,m in zip(multi,ms));q0=sum(x['q']*m for x,m in zip(multi,ms))
        if i0>imax or q0>qmax:rejected+=1;continue
        multi_cases+=1
        nmin=max(0,(N-k0+a['capacity']-1)//a['capacity'])
        nmax=(min(imax,best[0] if best else imax)-i0)//2047
        for n in range(nmin,nmax+1):
            # For given n,a, optimal b is least needed capacity, since b more
            # expensive in risk than c. This single representative dominates
            # higher b at identical cost; exact integer arithmetic.
            amax=min(n,(qmax-q0-n*c['q'])//(a['q']-c['q']))
            for aa in range(amax+1):
                bb=max(0,(N-k0-n*c['capacity']-aa*(a['capacity']-c['capacity'])+b['capacity']-c['capacity']-1)//(b['capacity']-c['capacity']))
                vis+=1
                if bb>n-aa:continue
                cc=n-aa-bb;counts=(aa,bb,cc,*ms);q=q0+aa*a['q']+bb*b['q']+cc*c['q'];cap=k0+aa*a['capacity']+bb*b['capacity']+cc*c['capacity']
                if q>qmax or cap<N:continue
                feasible+=1;key=(i0+n*2047,q,cap,counts)
                if best is None or key<best:best=key
            # With fixed ms any larger n cannot improve block count once found.
            if best and i0+n*2047>=best[0]:break
    assert best
    return dict(passed=True,profiles=p,baseline_blocks=imax,baseline_q=qmax,selected_counts=list(best[3]),inner_blocks=best[0],q=best[1],capacity=best[2],mult_bounds=bounds,multi_vectors_accepted=multi_cases,multi_vectors_rejected=rejected,canonical_single_representatives=vis,feasible_representatives=feasible,scale=S,scope='same R5 exact certified six frozen tile profiles only, conditional terminal outer preparation, no gate-level outer model. Restricted exact packing; no global code optimality.')
if __name__=='__main__':
    for flag,name in ((False,'search.json'),(True,'relaxed.json')):
        r=search(flag);print({k:v for k,v in r.items() if k!='profiles'});(Path(__file__).parent/name).write_text(json.dumps(r,indent=2)+'\n')

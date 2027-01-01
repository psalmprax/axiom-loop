"""Independent frozen-seed synthetic generic metrology controls."""
import json
from pathlib import Path
import random
import os
import pytest
from fractions import Fraction as Q
from axiom_loop.nexus.metrology import load_source, p, r, oracle, verify, run_case

ROOT=Path(__file__).parent
REPOS={slug:str(Path(os.environ.get('NEXUS_REPO_ROOT', ROOT.parent.parent/'repositories'))/slug) for slug in ('mag-grav','science')}

def check(seed=20261231085, cases=128):
    rng=random.Random(seed)
    mag,_=load_source('mag-grav',REPOS)
    counter={'positive_exact':0,'hidden_truth_covered':0,'unit_transform_invariant':0,'tamper_refused':0,'contradiction_refused':0}
    for i in range(cases):
        effect=Q(rng.randrange(-400,401),16)
        bias=Q(rng.randrange(-400,401),16)
        d=Q(rng.randrange(1,9),16)
        transfer=Q(rng.randint(-int(d*16),int(d*16)),16)
        s=[];ref=[]
        for center,target in [(effect+bias,s),(bias+transfer,ref)]:
            for _ in range(3):
                k=rng.randrange(0,9); error=Q(k,16)
                perturb=Q(rng.randrange(-k,k+1),16)
                target.append(r(center+perturb,error))
        doc=p(s,ref,d).document();result=mag.solve(doc)
        assert verify(mag,doc,result)
        counter['positive_exact']+=1
        lo,hi=oracle(doc)
        assert lo<=effect<=hi
        counter['hidden_truth_covered']+=1
        scale=lambda rows:[r(x.estimate/10,x.hard_error_bound/10,'cm') for x in rows]
        equivalent=p(scale(s),scale(ref),d/10,'cm').document()
        assert equivalent==doc and mag.solve(equivalent)==result
        counter['unit_transform_invariant']+=1
        tampered={**result,'effect_interval':[str(lo-1),str(hi)]}
        assert not verify(mag,doc,tampered)
        counter['tamper_refused']+=1
        errdoc=p(s+[r(effect+bias+100,0)],ref,d).document()
        assert mag.solve(errdoc)['decision']=='incompatible_specimen_channels' and oracle(errdoc) is None
        counter['contradiction_refused']+=1
    return {'seed':seed,'synthetic_cases':cases,'counts':counter,'scope':'Known latent rational fixture, not physical measurements; exact oracle and negative controls.'}

if __name__=='__main__':
    assert all(run_case(unit,REPOS)['passed'] for unit in range(85,101))
    print(json.dumps(check(),sort_keys=True,indent=2))


def test_frozen_metrology_corpus():
    if not all(Path(p).is_dir() for p in REPOS.values()): pytest.skip('pinned companion checkouts not provided')
    assert all(run_case(unit,REPOS)['passed'] for unit in range(85,101))
    assert all(x==128 for x in check()['counts'].values())

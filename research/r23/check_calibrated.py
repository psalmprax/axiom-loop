from calibrated import profile, failure, forward, candidates, select_exact
from math import nan, inf

base = [(0,1,0.,10.),(1,0,0.,20.)]
for bad in ([],base[:1],base+base,base+[(0,2,.1,5)],
            [(0,1,nan,10),base[1]],[(0,1,.75,10),base[1]],
            [(0,1,.1,inf),base[1]],[(True,0,.2,10),base[0]]):
    try:
        profile(2,bad)
    except ValueError:
        continue
    raise AssertionError(bad)
cal = profile(2,base)
assert failure(2,[(0,1)],cal)==0
noisy = profile(2,[(0,1,.18,4),(1,0,.04,5)])
pool = list(candidates(2,[(0,1)],noisy))
assert select_exact(2,pool,noisy)[0]==(1,0)
for fn in (failure,forward):
    assert abs(fn(2,[(0,1)],noisy)-.18)<1e-12
    assert fn(2,[],noisy)==0

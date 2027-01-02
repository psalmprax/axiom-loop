"""Small-panel guard given an externally justified total variation radius."""
from frame import check, distribution, risk, decode, xor_rate, SEED


def guarded(faults,flips,radius=None,seed=SEED):
    """Radius bounds TV on latent true records. Readout channel must be known."""
    ps,es = tuple(map(check,faults)),tuple(map(check,flips))
    if not ps or len(ps)!=len(es) or any(e>.5 for e in es):
        raise ValueError('incompatible panel')
    check(seed)
    baseline = xor_rate(*es)
    def parity(y):
        if len(y)!=len(ps):
            raise ValueError('record length')
        return decode(y,ps,es)
    if radius is None:
        return 'xor',baseline,parity
    check(radius)
    if len(ps)>15:
        raise ValueError('risk enumeration limited to 15 reports')
    def learned(y):
        try:
            return decode(y,ps,es,parity_family=True,seed=seed)
        except ValueError:
            return parity(y)
    bound = risk(distribution(ps,seed),es,learned)+radius
    if bound+1e-12<baseline:
        return 'map',bound,learned
    return 'xor',baseline,parity


if __name__=='__main__':
    from random import Random
    rng = Random(606)
    tests = 0
    for m in range(2,9):
        for _ in range(10):
            ps = [rng.uniform(.001,.05) for _ in range(m)]
            es = [rng.uniform(.001,.05) for _ in range(m)]
            prior = distribution(ps)
            for radius in (0.,.005,.03,.5):
                mode,limit,rule = guarded(ps,es,radius)
                other = [rng.random() for _ in prior]
                total = sum(other)
                shifted = [(1-radius)*a+radius*b/total for a,b in zip(prior,other)]
                assert risk(shifted,es,rule)<=limit+1e-12<=xor_rate(*es)+2e-12
                tests+=1
    assert guarded([.01]*7,[.01]*7,None)[0]=='xor'
    assert guarded([.01]*7,[.01]*7,.04)[0]=='map'
    assert guarded([.01]*7,[.01]*7,.05)[0]=='xor'
    print(tests,'guard checks')

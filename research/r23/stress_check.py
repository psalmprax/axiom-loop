"""Cross-check thermal and correlated noise on the separate stress panel."""
from validate29 import oracle, profiles, cases, losses

for i,(name,p,c,t) in enumerate(profiles()):
    source,test,choices = next(cases(i,p,c,t,1,stress=True))
    for item,late in choices:
        probe = test[-1]
        aer = oracle(source,probe,(item,late),p,c,t,.01)
        expected = 1-(1-aer)*(.999**len(item[1]))
        delta = abs(expected-losses(p,t,c,item,late,[probe],.01,.001)[0])
        print(name,delta)
        if not delta<1e-10:
            raise ArithmeticError('stress replay')

"""All ordered compositions use first argument first."""
from itertools import permutations, product
from statistics import mean
from genesis import laws,infer,lift_laws,tree_costs


def audit():
    tables = laws()
    assert len(set(tables))==len(tables)==3492
    triples = list(product(range(4),repeat=3))
    assert all(t[4*t[4*a+b]+c]==t[4*a+t[4*b+c]] for t in tables for a,b,c in triples)
    for policy in ('active','ordered'):
        sizes = tree_costs(tables,policy)
        print('all tables',policy,len(sizes),mean(sizes),max(sizes))
    for name,op in [('xor',lambda x,y:x^y),('cyclic',lambda x,y:(x+y)%4)]:
        for policy in ('active','ordered'):
            counts = []
            for labels in permutations(range(4)):
                oracle = lambda a,b:labels.index(op(labels[a],labels[b]))
                table,log = infer(oracle,policy)
                assert table==tuple(oracle(a,b) for a,b in product(range(4),repeat=2))
                counts.append(len(log))
            print(name,policy,'mean,max,unqueried',mean(counts),max(counts),384-sum(counts))
    xor,log = infer(lambda a,b:a^b)
    cyclic,second = infer(lambda a,b:(a+b)%4)
    assert log[:4]==second[:4] and log[4][1]!=second[4][1]
    print('shared trace',log[:4],'decision',log[4],second[4])
    # A nonassociative device can agree on the entire adaptive trace.
    hidden = list(xor)
    hidden[0]=1
    assert all(i!=0 for i,_,_ in log)
    prediction,_ = infer(lambda a,b:hidden[4*a+b])
    assert prediction==xor and tuple(hidden)!=prediction
    assert any(hidden[4*hidden[4*a+b]+c]!=hidden[4*a+hidden[4*b+c]] for a,b,c in triples)
    lifts = tuple(lift_laws(xor))
    assert len(lifts)==128
    for policy in ('active','ordered'):
        costs = tree_costs(lifts,policy)
        print('phase laws',policy,len(costs),mean(costs),max(costs))
        assert set(costs)=={4}


if __name__=='__main__':
    audit()

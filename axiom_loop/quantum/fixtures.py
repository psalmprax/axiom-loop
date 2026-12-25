"""Deterministic generated circuit families; train/test families are disjoint."""
import random
from itertools import permutations
from .model import Circuit

TRAIN=('shared_pairs','dense_quadratic','scratch_fanout')
TEST=('triangle_rank','gf8_product','phase_scratch','noncommuting')

def fixture(family,seed):
    r=random.Random(seed);g=[]
    if family in ('shared_pairs','scratch_fanout','phase_scratch'):
        n=6;nt=3;logical=n+nt;scratch=logical
        for k in range(3):
            a,b=r.sample(range(n),2);targets=r.sample(range(n,logical),r.choice((2,3)))
            if family=='shared_pairs':
                g.extend(('CCX',a,b,t) for t in targets)
            else:
                g.append(('CCX',a,b,scratch))
                if family=='phase_scratch':g.append(('Z',scratch))
                g.extend(('CX',scratch,t) for t in targets);g.append(('CCX',a,b,scratch))
        if family=='phase_scratch':g.extend([('CZ',0,1),('Z',n),('Z',n)])
        return Circuit(tuple(range(logical+(family!='shared_pairs'))),(scratch,) if family!='shared_pairs' else (),tuple(g))
    if family in ('dense_quadratic','triangle_rank'):
        n=5;nt=3
        for t in range(n,n+nt):
            if family=='dense_quadratic':
                for i in range(n):
                    for j in range(i+1,n):
                        if r.random()<.5:g.append(('CCX',i,j,t))
            else:
                # A non-bipartite rank-two quadratic with linear overlap.
                a,b,c=r.sample(range(n),3);g.extend([('CCX',a,b,t),('CCX',a,c,t),('CCX',b,c,t)])
        r.shuffle(g);return Circuit(tuple(range(n+nt)),(),tuple(g))
    if family=='gf8_product':
        # Raw GF(2^3) multiplication in polynomial basis; random wire permutation.
        left=list(range(3));right=list(range(3,6));r.shuffle(left);r.shuffle(right)
        for i in range(3):
            for j in range(3):
                x=1<<(i+j)
                while x.bit_length()>3:x^=0b1011<<(x.bit_length()-4)
                for k in range(3):
                    if x>>k&1:g.append(('CCX',left[i],right[j],6+k))
        r.shuffle(g);return Circuit(tuple(range(9)),(),tuple(g))
    if family=='noncommuting':
        q=list(permutations(range(5)))[seed%120]
        return Circuit(tuple(range(5)),(),(('CCX',q[0],q[1],q[2]),('CCX',q[2],q[3],q[4]),('Z',q[4])))
    raise ValueError(family)

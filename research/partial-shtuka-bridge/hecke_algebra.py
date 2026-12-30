"""Finite GL(2,F2) Borel double-coset Hecke algebra over integers.
A concrete finite model, not the general Langlands correspondence.
"""
from itertools import product
from representation_equations import matmul, inverse, eye

def group():
    out=[]
    for a,b,c,d in product(range(2),repeat=4):
        g=((a,b),(c,d))
        if (a*d+b*c)%2:out.append(g)
    return out

def double_cosets(G,B):
    unseen=set(G);out=[]
    while unseen:
        g=min(unseen)
        D={matmul(matmul(b,g),c) for b in B for c in B}
        out.append(D);unseen-=D
    return out

def convolution(f,h,G,B):
    out={}
    for g in G:
        v=sum(f[x]*h[matmul(inverse(x),g)] for x in G)
        if v%len(B):raise ArithmeticError("nonintegral convolution")
        out[g]=v//len(B)
    return out

def benchmark():
    G=group();B=[g for g in G if g[1][0]==0]
    D=double_cosets(G,B)
    I={g:int(g in B) for g in G}
    T={g:1-I[g] for g in G}
    assert len(D)==2
    assert convolution(I,T,G,B)==T==convolution(T,I,G,B)
    assert convolution(T,T,G,B)=={g:2*I[g]+T[g] for g in G}
    checks=0
    for a,b,c in product([I,T],repeat=3):
        assert convolution(convolution(a,b,G,B),c,G,B)==convolution(a,convolution(b,c,G,B),G,B)
        checks+=1
    return dict(group_order=len(G),double_cosets=len(D),associativity_checks=checks,hecke_parameter=2)
if __name__=="__main__":print(benchmark())

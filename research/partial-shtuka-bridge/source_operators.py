"""Finite group specializations of Challenge.lean: rt, Cuspidal, starGL.
Not a verification of the claimed Langlands theorems.
"""
from fractions import Fraction
from itertools import product

def rt(f,h):
    return tuple(f[(g+h)%len(f)] for g in range(len(f)))

def average(f,U):
    return tuple(sum(Fraction(f[(g+u)%len(f)],len(U)) for u in U) for g in range(len(f)))

def cuspidal(f,U):
    return not any(average(f,U))

def star_gl2(a,p):
    x,y,z,w=a; d=pow((x*w-y*z)%p,-1,p)
    return tuple(v*d%p for v in (x,-y,-z,w))

def mm(a,b,p):
    x,y,z,w=a; i,j,k,l=b
    return tuple(v%p for v in (x*i+y*k,x*j+y*l,z*i+w*k,z*j+w*l))

def benchmark():
    n=0
    for f in product(range(-1,2),repeat=4):
        U=(0,2); a=average(f,U)
        assert average(a,U)==a
        for h,k in product(range(4),repeat=2):
            assert rt(rt(f,h),k)==rt(f,(h+k)%4)
            assert average(rt(f,h),U)==rt(a,h)
            n+=2
        assert cuspidal(tuple(x-y for x,y in zip(f,a)),U)
        n+=2
    p=3; G=[a for a in product(range(p),repeat=4) if (a[0]*a[3]-a[1]*a[2])%p]
    m=0
    for a in G:
        assert star_gl2(star_gl2(a,p),p)==a
        for b in G:
            assert star_gl2(mm(a,b,p),p)==mm(star_gl2(a,p),star_gl2(b,p),p)
            m+=1
    return {'translation_projection_checks':n,'star_product_checks':m,'star_involution_checks':len(G)}
if __name__=='__main__': print(benchmark())

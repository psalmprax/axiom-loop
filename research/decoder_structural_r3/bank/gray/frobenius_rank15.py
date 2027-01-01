"""Finite Frobenius descent for GF(64) multiplication, exact rank-15 construction.

Uses evaluation on P^1(F4) as in the existing attributed tower_inverse.py
(Syed Asad Ali, Apache-2.0), with an independent explicit Lagrange formula.
The four finite points are all Frobenius-fixed x^4=x; infinity carries
the degree-four coefficient. This is finite-field descent, not a proof of
absolute shtuka or general Langlands reciprocity.
"""
def rank15(field, base):
    assert field.degree==6 and base.degree==2
    beta=next(x for x in range(2,64) if field.mul(x,x)^x^1==0)
    def embed(x):return (x&1) ^ (beta if x&2 else 0)
    def cmul(x,y):return field.mul(x,y)
    def mv(cols,x):
        r=0
        for i,c in enumerate(cols):
            if x>>i&1:r^=c
        return r
    for theta in range(2,64):
        cols=[cmul(field.pow(theta,i),embed(1<<j)) for i in range(3) for j in range(2)]
        decode={mv(cols,x):x for x in range(64)}
        if len(decode)==64:break
    else:raise ValueError("no degree-three chart")
    # 3 rank-one binary products for GF4: a0*b0, a1*b1,
    # (a0+a1)*(b0+b1); verify the output coefficients independently.
    small=[(1,1,1^2),(2,2,base.mul(2,2)^2),(3,3,2)]
    terms=[]
    for p in range(5):
        rows=[0,0]
        if p==4:
            weight=field.pow(theta,4)^theta
        else:
            weight=1
            for q in range(4):
                if q!=p:weight=cmul(weight,theta^embed(q))
        for i in range(6):
            x=decode[1<<i]
            if p==4:v=x>>4
            else:
                v=0
                for k in range(3):v^=base.mul((x>>(2*k))&3,base.pow(p,k))
            for j in range(2):
                if v>>j&1:rows[j]|=1<<i
        for a,b,w in small:
            ma=mv(rows,a);mb=mv(rows,b)
            terms.append((ma,mb,cmul(weight,embed(w))))
    assert len(terms)==15 and all(a and b and w for a,b,w in terms)
    # Verify all 4096 field pairs against the actual field backend.
    for a in range(64):
        for b in range(64):
            r=0
            for x,y,z in terms:
                if ((a&x).bit_count() & (b&y).bit_count() & 1):r^=z
            assert r==field.mul(a,b)
    return terms

# R12 exact term-outer xform chart. Replacement for emit_source.py::xform.
# Uses the original source's ext_evaluate, scaleview, axpy, cols, M and xor_product.
def _r12_xform_row(b,dest,unit,other,delta,reverse,i,prev=0,post=0):
    t=dest[i];point=32+i;den=M.mul(point,point)^point^delta
    scaleview(b,t,den if reverse else M.inv(den))
    co=ext_evaluate(len(other),delta,i);j=next(j for j,v in enumerate(co) if v);x=other[j]
    for k,c in enumerate(co):
        if k!=j:axpy(b,other[k],x,M.div(c,co[j]))
    axpy(b,unit[1],unit[0],point^prev)
    fac=co[j] if reverse else M.div(co[j],den)
    scaleview(b,x,fac);xor_product(b,unit[0],x,t);scaleview(b,x,M.inv(fac))
    axpy(b,unit[1],unit[0],point^post)
    for k,c in enumerate(co):
        if k!=j:axpy(b,other[k],x,M.div(c,co[j]))


def _r12_xform_rolling(b,dest,unit,other,delta,reverse):
    for i in range(len(dest)):
        _r12_xform_row(b,dest,unit,other,delta,reverse,i,31+i if i else 0,32+i if i<len(dest)-1 else 0)


def _r12_pull(mask,co):
    return sum(((mask&column).bit_count()&1)<<i for i,column in enumerate(co))


def _r12_xform_term(b,dest,unit,other,delta,reverse):
    from tower_inverse import kernel
    from field_tensor import parity_pivot
    m=len(dest);n=len(other)
    if n!=m+1 or m<2:raise ValueError('term chart requires direct evaluation prefix')
    for i in range(m-1):
        assert ext_evaluate(n,delta,i)==tuple(int(j==i+2) for j in range(n))
        p=32+i;den=M.mul(p,p)^p^delta
        scaleview(b,dest[i],den if reverse else M.inv(den))
    for a,beta,c in kernel(12):
        x=parity_pivot(b,unit[0],a);prev=0
        for i in range(m-1):
            p=32+i;pa=_r12_pull(a,cols(p))
            for k in range(12):
                if (pa^prev)>>k&1:b.cx(unit[1][k],x)
            prev=pa
            den=M.mul(p,p)^p^delta
            bb=beta if reverse else _r12_pull(beta,cols(M.inv(den)))
            y=parity_pivot(b,other[i+2],bb)
            pivot=(c&-c).bit_length()-1
            fan=[wire for j,wire in enumerate(dest[i]) if j!=pivot and c>>j&1]
            for w in fan:b.cx(dest[i][pivot],w)
            b.ccx(x,y,dest[i][pivot])
            for w in reversed(fan):b.cx(dest[i][pivot],w)
            parity_pivot(b,other[i+2],bb)
        for k in range(12):
            if prev>>k&1:b.cx(unit[1][k],x)
        parity_pivot(b,unit[0],a)
    _r12_xform_row(b,dest,unit,other,delta,reverse,m-1)


class _R12XformCounter:
    def __init__(self):self.cnot=self.swaps=self.ccxs=0
    @staticmethod
    def _size(v):return 1 if isinstance(v,int) else len(v)
    def cx(self,a,b):assert self._size(a)==self._size(b);self.cnot+=self._size(a)
    def swap(self,a,b):assert self._size(a)==self._size(b);self.swaps+=self._size(a)
    def ccx(self,a,b,c):assert self._size(a)==self._size(b)==self._size(c);self.ccxs+=self._size(a)


@lru_cache(None)
def _r12_xform_admit(m,n,delta,reverse):
    # Count the actual elementary operations of both emitters on synthetic IDs.
    # Refuse nonstandard chart shapes; do not infer valid coordinate layout.
    if m<2 or n!=m+1:return ('rolling',None,None)
    if any(ext_evaluate(n,delta,i)!=tuple(int(j==i+2)for j in range(n))for i in range(m-1)):
        return ('rolling',None,None)
    words=[list(range(k*12,(k+1)*12))for k in range(m+n+2)]
    d,u,o=words[:m],words[m:m+2],words[m+2:]
    c1,c2=_R12XformCounter(),_R12XformCounter()
    _r12_xform_rolling(c1,d,u,o,delta,reverse)
    _r12_xform_term(c2,d,u,o,delta,reverse)
    assert c1.ccxs==c2.ccxs
    a=(c1.cnot,c1.swaps,c1.ccxs);b=(c2.cnot,c2.swaps,c2.ccxs)
    return ('term' if b[0]+3*b[1]<a[0]+3*a[1] else 'rolling',a,b)


def xform(b,dest,unit,other,delta,reverse):
    ws=[getattr(q,'id',q)for rows in (dest,unit,other)for row in rows for q in row]
    assert len(ws)==len(set(ws)) and len(unit)==2 and all(len(row)==12 for rows in (dest,unit,other)for row in rows)
    mode,_,_=_r12_xform_admit(len(dest),len(other),delta,reverse)
    if mode=='term':_r12_xform_term(b,dest,unit,other,delta,reverse)
    else:_r12_xform_rolling(b,dest,unit,other,delta,reverse)

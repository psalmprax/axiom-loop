"""Finite-field interpolation for degree-one times block-polynomial products."""
def lagrange(points,gf,powgf):
    out=[]
    for t in points:
        coeff=[1];den=1
        for s in points:
            if s==t:continue
            nxt=[0]*(len(coeff)+1)
            for i,c in enumerate(coeff):nxt[i]^=gf(c,s);nxt[i+1]^=c
            coeff=nxt;den=gf(den,t^s)
        assert den!=0
        out.append([gf(c,powgf(den,4094))for c in coeff])
    for i,coef in enumerate(out):
        for j,t in enumerate(points):
            ev=0
            for c in reversed(coef):ev=gf(ev,t)^c
            assert ev==int(i==j)
    return out

def install(ctx,block=8):
    gf=ctx['gf'];powgf=ctx['powgf'];terms=ctx['terms'];pf=ctx['parity_frame'];add=ctx['add_scaled']
    cache={}
    def mulblock(p0,p1,qs,ys):
        n=len(qs);assert len(ys)==n+1
        assert len(set(p0+p1+[q for w in qs+ys for q in w]))==12*(2+len(qs)+len(ys))
        if n not in cache:cache[n]=lagrange(list(range(n+1)),gf,powgf)
        out=[]
        for t,weights in enumerate(cache[n]):
            P=add(p1,p0,t) if t else []
            Q=[];power=t
            for w in qs[1:]:
                if power:Q+=add(w,qs[0],power)
                power=gf(power,t)
            # Controlled product in the existing rank-42 chart, with
            # full Lagrange dual output vector and no materialized buffer.
            out+=P+Q
            for ma,mb,mt in terms:
                a,ga=pf(p0,ma);b,gb=pf(qs[0],mb)
                dest=[q for y,c in zip(ys,weights)for j,q in enumerate(y)if (gf(c,mt)>>j)&1]
                assert dest
                t0=dest[0];fan=[f'CX q{t0} q{x}'for x in dest[1:]]
                out+=ga+gb+fan+[f'CCX q{a} q{b} q{t0}']+fan[::-1]+gb[::-1]+ga[::-1]
            out+=Q[::-1]+P[::-1]
        return out
    def quotient(p0,p1,qs,ys,d1):
        assert len(ys)==len(qs)+1
        g=[]
        for j in range(0,len(qs),block):
            end=min(j+block,len(qs))
            g+=mulblock(p0,p1,qs[j:end],ys[j:end+1])
        g+=ctx['affine_shear'](p1,ctx['ID'],0,d1,ys[0],None,[])
        return g
    ctx['interpolated_quotient']=quotient

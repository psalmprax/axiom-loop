"""Resynthesize exact physical field windows with discovered tensor charts.
Full source and replacement polynomial maps are independently compared on
every physical input variable (symbolic ANF, including affine corrections).
Only lower literal-count, non-increasing Toffoli windows are emitted.
"""
import argparse,json,collections,time
from pathlib import Path
from axiom_loop.geometry.charts import Basis,combine
from axiom_loop.geometry.field_geometry import inverse_cols,mm,kernel
from axiom_loop.geometry.tensor_charts import recover_quadratic
from axiom_loop.geometry.bilinear_native import gate_list,adaptive_gate_list,bits
from axiom_geo_native_tensor_review import load

def read_ops(path):
    rows={}
    with open(path)as f:
        for l in f:
            a=l.split()
            if a[0]=='W':s,e=map(int,a[1:]);rows[s]=[];cur=rows[s]
            else:cur.append(tuple(map(int,a)))
    return rows

def cols(rows):
    n=len(rows)
    return [sum(((r>>j)&1)<<i for i,r in enumerate(rows))for j in range(n)]
def rowmat(columns):return cols(columns)
def linear_gates(rows,const=0):
    a=rows[:];n=len(a);g=[]
    for j in range(n):
        k=next((k for k in range(j,n)if a[k]>>j&1),None)
        if k is None:raise ValueError("singular chart")
        if k!=j:a[k],a[j]=a[j],a[k];g.append((34,k,j))
        for i in range(n):
            if i!=j and a[i]>>j&1:a[i]^=a[j];g.append((33,j,i))
    if a!=[1<<i for i in range(n)]:raise AssertionError("affine")
    return list(reversed(g))+[(17,i)for i in bits(const)]

def sparse_basis(v,d):
    old=Basis(v);new=Basis();out=[]
    for a in [1<<i for i in range(d)]+sorted(v,key=lambda x:(x.bit_count(),x)):
        if not old.reduce(a)[0] and new.add(a):out.append(a)
    if len(new)!=len(old):raise AssertionError("sparse basis")
    return out

def independent_poly(ops,d):
    # Polynomial terms over all physical inputs represented by 1+ d + d(d+1)/2
    # bits. Set union in variable monomials is Boolean multiplication.
    s=[1<<(i+1)for i in range(d)]
    def mid(i,j):
        if i==0:return j
        if j==0:return i
        if i==j:return i
        a,b=sorted((i-1,j-1))
        return 1+d+a*(2*d-a-1)//2+(b-a-1)
    for op,*q in ops:
        if op==17:s[q[0]]^=1
        elif op==33:s[q[1]]^=s[q[0]]
        elif op==34:s[q[0]],s[q[1]]=s[q[1]],s[q[0]]
        elif op==49:
            a,b,t=q
            if (s[a]>>(d+1))or(s[b]>>(d+1)):raise ValueError("non-affine controls")
            z=0
            for i in bits(s[a]):
                for j in bits(s[b]):z^=1<<mid(i,j)
            s[t]^=z
        else:raise ValueError("opcode")
    return s

def localize(ops,ids):
    ix={q:i for i,q in enumerate(ids)}
    return [(g[0],*(ix[q]for q in g[1:]))for g in ops]

def source_affine(ops,d):
    L=[1<<i for i in range(d)];C=0;Li=[1<<i for i in range(d)];z=[]
    for op,*q in ops:
        if op==17:C^=1<<q[0]
        elif op==33:
            a,b=q;L[b]^=L[a];Li[a]^=Li[b];C^=((C>>a)&1)<<b
        elif op==34:
            a,b=q;L[a],L[b]=L[b],L[a];Li[a],Li[b]=Li[b],Li[a]
            if ((C>>a)^(C>>b))&1:C^=(1<<a)|(1<<b)
        elif op==49:
            a,b,t=q;z.append((L[a],L[b],Li[t],(C>>a)&1,(C>>b)&1))
        else:raise ValueError("opcode")
    return L,C,z

def transform_chart(x,g,ops):
    d=len(x['ids']);n=x['n'];A=x['A'];V=x['V']
    L,C,z=source_affine(ops,d)
    expected=[(combine(A,a),combine(A,b),combine(V,w),ac,bc)for a,b,w,ac,bc in x['terms']]
    if z!=expected:raise AssertionError("independent literal chart mismatch")
    left=sparse_basis([combine(A,a)for a in g['left']],d)
    right=sparse_basis([combine(A,a)for a in g['right']],d)
    dirs=sparse_basis(V,d);DB=Basis(dirs);LB,RB=Basis(left),Basis(right)
    # Choose dual output rows with minimum coordinate weight where possible.
    im=[sum(((v>>i)&1)<<j for j,v in enumerate(dirs))for i in range(d)]
    I=Basis(im);dual=[]
    for j in range(n):
        r,y=I.reduce(1<<j)
        if r:raise AssertionError("translation chart")
        dual.append(y)
    chart=left+right+dual;B=Basis(chart)
    for y in kernel(im):
        if B.add(y):chart.append(y)
    if len(chart)!=d:raise AssertionError("complete chart")
    # Complete chart maps each chosen displacement to a unit target coordinate.
    for j,v in enumerate(dirs):
        if sum(((v&a).bit_count()%2)<<k for k,a in enumerate(chart))!=1<<(2*n+j):raise AssertionError("dual chart")
    inv=inverse_cols(cols(chart));endrows=rowmat(mm(cols(L),inv))
    pre=linear_gates(chart);post=linear_gates(endrows,C)
    def factors(a,b,w):
        a,b,w=combine(A,a),combine(A,b),combine(V,w)
        u,am=LB.reduce(a);v,bm=RB.reduce(b)
        if u or v:u,am=LB.reduce(b);v,bm=RB.reduce(a)
        rr,wm=DB.reduce(w)
        if u or v or rr:raise AssertionError("factor chart")
        return am,bm,wm
    # Affine corrections from complemented original controls.
    corr=[]
    for a,b,w,ac,bc in x['terms']:
        if not(ac or bc):continue
        dr,wm=DB.reduce(combine(V,w));assert not dr
        for mask,condition in [(a,bc),(b,ac)]:
            if condition:
                r,cm=B.reduce(combine(A,mask));assert not r and not cm>> (2*n)
                corr.extend((33,i,2*n+j)for i in bits(cm)for j in bits(wm))
        if ac and bc:corr.extend((17,2*n+j)for j in bits(wm))
    variants=[('source-factors',[factors(a,b,w)for a,b,w,ac,bc in x['terms']]),('recovered-field',[factors(a,b,w)for a,b,w in g['terms']])]
    best=None
    for name,t in variants:
        for sch,(mid,metrics) in [('pivot',gate_list(t,n,n,n,optimized=True,restarts=3)),('adaptive',adaptive_gate_list(t,n,n,n,restarts=2))]:
            new=pre+mid+corr+post
            if best is None or (metrics['ccx'],len(new))<(best['ccx'],len(best['ops'])):best=dict(name=name+'-'+sch,ops=new,ccx=metrics['ccx'],pre=len(pre),post=len(post),corr=len(corr),mid=len(mid))
    if best['ccx']>x['cost'] or len(best['ops'])>=len(ops):return None
    if independent_poly(ops,d)!=independent_poly(best['ops'],d):raise AssertionError("replacement polynomial mismatch")
    best['ops']=[(g[0],*(x['ids'][i]for i in g[1:]))for g in best['ops']]
    return best

def main(o):
    r=list(load(o.input));literal=read_ops(o.literal);cache={};wins=[];counts=collections.Counter();start=time.monotonic()
    for x in r:
        n=x['n'];k=(n,tuple((a,b,w)for a,b,w,ac,bc in x['terms']))
        if k not in cache:cache[k]=recover_quadratic(x['terms'],n)[0]
        g=cache[k]
        if g is None:continue
        if o.product_only and g['field'].get('geometry')!='product_fields':continue
        old=localize(literal[x['start']],x['ids']);best=transform_chart(x,g,old)
        counts[n]+=1
        if best:
            wins.append(dict(start=x['start'],end=x['end'],old_cost=x['cost'],old_ops=len(old),**best))
            print('admitted',n,x['start'],len(old),len(best['ops']),x['cost'],best['ccx'],flush=True)
    data=dict(screened=dict(counts),wins=wins,saved_ops=sum(x['old_ops']-len(x['ops'])for x in wins),saved_t=sum(x['old_cost']-x['ccx']for x in wins),seconds=time.monotonic()-start)
    Path(o.output).write_text(json.dumps(data,indent=2)+'\n');print({k:v for k,v in data.items()if k!='wins'},'wins',len(wins))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('literal');p.add_argument('output');p.add_argument('--product-only',action='store_true');main(p.parse_args())

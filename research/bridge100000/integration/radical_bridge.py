"""Exact finite Q(√2,i) factor algebra through faithful ordered-operator embedding.
No arbitrary quantum gate set or decoder optimization claim.
"""
from pathlib import Path
import sys,json,hashlib,itertools,math,re
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'bridge10000/engine'))
import ordered_bridge as ob
def need(test,msg):
    if not test:raise ob.Refused(msg)
def rational(x):
    if type(x)is int:return F(x)
    need(type(x)is str and len(x)<=128 and re.fullmatch(r'[+-]?\d+(?:/[1-9]\d*)?',x) is not None,'exact rational coefficient')
    return F(x)
def scalar(x):
    need(type(x)is list and len(x)==4,'coefficient tuple [1,sqrt2,i,i*sqrt2] required')
    return tuple(map(rational,x))
def enc(x):return list(map(str,x))
Z=(F(0),)*4;ONE=(F(1),F(0),F(0),F(0))
def add(x,y):return tuple(a+b for a,b in zip(x,y))
def mul(x,y):
    a,b,c,d=x;e,f,g,h=y
    return (a*e+2*b*f-c*g-2*d*h,
            a*f+b*e-c*h-d*g,
            a*g+c*e+2*(b*h+d*f),
            a*h+b*g+c*f+d*e)
def matrix(x):
    a,b,c,d=x
    return [[enc((a,c)),enc((2*b,2*d))],[enc((b,d)),enc((a,c))]]
def unmatrix(M):
    u=tuple(map(F,M[0][0]));v=tuple(map(F,M[1][0]))
    x=(u[0],v[0],u[1],v[1])
    need(matrix(x)==M,'matrix output escaped the faithful commutative subalgebra')
    return x
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def compile_spec(s):
    need(type(s)is dict and set(s)=={'field','variables','factors','keep'} and s['field']=='Q(sqrt2,i)','radical field contract')
    need(type(s['factors'])is list,'factors list')
    fs=[]
    for f in s['factors']:
        need(type(f)is dict and set(f)=={'scope','values'} and type(f['values'])is list,'invalid factor')
        fs.append({'scope':f['scope'],'values':[matrix(scalar(v))for v in f['values']]})
    graph={'field':'Q(i)','dimension':2,'variables':s['variables'],'factors':fs,'keep':s['keep']}
    ob.parse(graph)
    return graph
def oracle(s):
    d=s['variables'];vars=list(d);keep=s['keep'];buckets=[Z]*math.prod(d[v]for v in keep)
    for x in itertools.product(*(range(d[v])for v in vars)):
        env=dict(zip(vars,x));value=ONE
        for f in s['factors']:
            idx=sum(env[v]*math.prod(d[w]for w in f['scope'][i+1:])for i,v in enumerate(f['scope']))
            value=mul(value,scalar(f['values'][idx]))
        k=sum(env[v]*math.prod(d[w]for w in keep[i+1:])for i,v in enumerate(keep));buckets[k]=add(buckets[k],value)
    return list(map(enc,buckets))
def certify(s,strategy='auto'):
    g=compile_spec(s);r=ob.certify(g,strategy=strategy)
    vals=[enc(unmatrix(M))for M in r['output']['values']];want=oracle(s)
    need(vals==want,'independent radical coefficient arithmetic disagrees')
    out={'field':'Q(sqrt2,i)','axes':s['keep'],'shape':r['output']['shape'],'values':vals}
    c={'schema':'exact-radical-factor-bridge/v1','spec_sha256':digest(s),'output':out,'matrix_certificate':r,'independent_oracle_sha256':digest(want),'strategy':strategy}
    c['certificate_sha256']=digest(c);return c
def verify(s,c):
    try:return certify(s,c['strategy'])==c
    except (ob.Refused,TypeError,KeyError,ValueError,IndexError):return False
def real_mul(a,b):
    return (a[0]*b[0]+2*a[1]*b[1],a[0]*b[1]+a[1]*b[0])
def nonnegative(x):
    a,b=x
    if a>=0 and b>=0:return True
    if a<=0 and b<=0:return not(a or b)
    if a>=0:return a*a>=2*b*b
    return 2*b*b>=a*a
def born(output,normalize=False):
    need(type(output)is dict and output.get('field')=='Q(sqrt2,i)','radical amplitude output required')
    need(type(normalize)is bool,'normalize bool required')
    axes,shape,vals=output.get('axes'),output.get('shape'),output.get('values')
    need(type(axes)is list and type(shape)is list and len(axes)==len(shape) and all(type(a)is str and a for a in axes) and len(set(axes))==len(axes) and all(type(d)is int and d>0 for d in shape) and type(vals)is list and len(vals)==math.prod(shape) and len(vals)<=ob.MAX_ASSIGNMENTS,'invalid radical output axes/shape')
    rows=[]
    for v in output['values']:
        a,b,c,d=scalar(v);z=(a*a+2*b*b+c*c+2*d*d,2*(a*b+c*d))
        need(nonnegative(z),'negative squared norm');rows.append(z)
    total=(sum(x[0]for x in rows),sum(x[1]for x in rows))
    if normalize:
        need(total!=(0,0)and nonnegative(total),'zero or negative norm')
        a,b=total;det=a*a-2*b*b;need(det!=0,'noninvertible nonzero norm');rows=[real_mul(v,(a/det,-b/det))for v in rows]
    return {'axes':output['axes'],'shape':output['shape'],'values':[enc(x)for x in rows],'total_before_normalization':enc(total),'normalized':normalize}

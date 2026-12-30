"""Independent exhaustive set partition oracle; no reliance on refinement algorithm."""
from itertools import product
from pathlib import Path
import copy,json,random
from quotient_bridge import quotient,verify,digest
def partitions(n):
    def go(a):
        if len(a)==n:yield tuple(a);return
        for x in range(max(a,default=-1)+2):yield from go(a+[x])
    yield from go([])
def same(p,i,j):return p[i]==p[j]
def congruent(s,p):
    n=s['states']
    for i in range(n):
        for j in range(i):
            if same(p,i,j) and s['observations'][i]!=s['observations'][j]:return False
    for op in s['operations']:
        for a,b in product(product(range(n),repeat=op['arity']),repeat=2):
            if any(not same(p,i,j) for i,j in zip(a,b)):continue
            u=a[0] if len(a)==1 else a[0]*n+a[1];v=b[0] if len(b)==1 else b[0]*n+b[1]
            if not same(p,op['table'][u],op['table'][v]):return False
    return True
def run():
    rows=[];rng=random.Random(30121054)
    for i in range(25):
        n=2+i%5
        if i<15:
            m=2 if n%2==0 else n
            obs=[x%m for x in range(n)] if i%3!=1 else [int(x==0) for x in range(n)]
            add=[(a+b)%n for a,b in product(range(n),repeat=2)]
            mul=[(a*b)%n for a,b in product(range(n),repeat=2)]
        else:
            obs=[rng.randrange(2) for _ in range(n)];add=[rng.randrange(n) for _ in range(n*n)];mul=[rng.randrange(n) for _ in range(n*n)]
        s=dict(states=n,observations=obs,operations=[dict(name='a',arity=2,table=add),dict(name='m',arity=2,table=mul)])
        r=quotient(s);p=r['projection'];valid=[z for z in partitions(n) if congruent(s,z)];assert congruent(s,p)
        assert all(not same(z,a,b) or same(p,a,b) for z in valid for a in range(n) for b in range(n))
        assert len(set(p))==min(len(set(z)) for z in valid)
        bad=copy.deepcopy(r);bad['quotient']['operations'][0]['table'][0]=(bad['quotient']['operations'][0]['table'][0]+1)%bad['quotient']['states'] if bad['quotient']['states']>1 else -1
        bad['certificate_sha256']=digest({k:v for k,v in bad.items() if k!='certificate_sha256'})
        try:assert not verify(s,bad)
        except ValueError:pass
        rows.append(dict(input=s,quotient_states=r['quotient']['states'],partition=p,valid_partitions=len(valid),receipt=r,tamper_rejected=True))
    out={'checks':len(rows),'all_valid_partitions_refine_quotient':True,'tamper_rejections':len(rows),'cumulative_states':sum(r['input']['states'] for r in rows),'quotient_states':sum(r['quotient_states']for r in rows),'rows':rows}
    Path(__file__).with_name('quotient-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='rows'})
if __name__=='__main__':run()

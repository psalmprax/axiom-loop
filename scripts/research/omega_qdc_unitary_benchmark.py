"""Deterministic exploratory panel; not a blind or preregistered benchmark."""
import argparse,json,random,time
from pathlib import Path
from collections import Counter
from axiom_loop.research.omega_qdc import compile_architecture
from apedp_dyn.omega_qdc_unitary import replay

def spec(m,n,**kw):return dict(schema='axiom.qdc.unitary/v1',mode=m,qubits=n,**kw)
def cases():
    rng=random.Random(27122026);cases=[]
    for i in range(12):
        n=3+i%2;axes=''.join(rng.choice('XYZ') for _ in range(n));rots=[]
        for j in range(6):
            mask=rng.randrange(1,1<<n);p=''.join(c if mask>>b&1 else 'I' for b,c in enumerate(axes));k=rng.choice([1,3,5,7]);rots.append((p,k))
        rots+= [(rots[0][0],(-rots[0][1])%8),(rots[2][0],(-rots[2][1])%8)]
        cases.append(('shared-compatible',spec('pauli',n,rotations=rots)))
    for i in range(12):
        n=3+i%2;rots=[(''.join(rng.choice('IXYZ') for _ in range(n)),rng.randrange(1,8)) for j in range(7)]
        cases.append(('mixed-pauli',spec('pauli',n,rotations=rots)))
    # Native circuits generated without using the compiler's Pauli proposal code.
    for i in range(8):
        n=3+i%2;g=[]
        for j in range(6):
            q=rng.randrange(n);t=(q+1)%n;f=[('H',q),('CX',q,t),('S',t)]
            g+=f+[('T',t)]+[('SDG',t),('CX',q,t),('H',q)]
            if j%2==0:g+=f+[('TDG',t)]+[('SDG',t),('CX',q,t),('H',q)]
        cases.append(('source-clifford',spec('source',n,width=n,gates=g)))
    for i in range(8):
        n=3+i%2;g=[]
        for j in range(22):
            op=rng.choice(['H','S','SDG','T','TDG','X','Z','CX']);q=rng.randrange(n)
            g.append((op,q,(q+rng.randrange(1,n))%n) if op=='CX' else (op,q))
        cases.append(('mixed-source',spec('source',n,width=n,gates=g)))
    cases += [('qft',spec('qft',i)) for i in (1,2,3)]
    return cases

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('out',type=Path);o=a.parse_args();rows=[];start=time.monotonic()
    cs=cases()
    panels=[('unrestricted',None,list(enumerate(cs)))]+[(k,k,[(i,cs[i]) for i in (0,5,12,17,24,28,32,36,42)]) for k in ('line','ring')]
    for panel,top,items in panels:
        for i,(family,p) in items:
            r=compile_architecture(p,topology=top)
            if r['status']!='CERTIFIED' or r['baseline'] is None:raise RuntimeError('missing comparator')
            proof=replay(json.loads(json.dumps(r)));b=r['baseline']['certificate']['resources'];s=proof['resources']
            if s['width']>b['width']:raise RuntimeError('unexpected width expansion')
            local=[x['resources'] for x in r['ledger'] if x['status']=='CERTIFIED' and x['label'].startswith(('individual-paulis','native-source','relative-conjugation','textbook-qft'))]
            strong=min(local,key=lambda a:tuple(a[m] for m in ['t','cx','gates','depth','width','t_depth']))
            rows.append({'panel':panel,'case':i,'family':family,'baseline':b,'local_baseline':strong,'selected':s,'receipt':r})
            print(panel,i,family,'T',b['t'],s['t'],'CX',b['cx'],s['cx'],flush=True)
    def summarize(rs):
        metrics=('t','cx','gates','depth','width','t_depth')
        return {'cases':len(rs),'totals':{m:{'baseline':sum(r['baseline'][m] for r in rs),'selected':sum(r['selected'][m] for r in rs),'local_baseline':sum(r['local_baseline'][m] for r in rs),'improved_vs_local':sum(r['selected'][m]<r['local_baseline'][m] for r in rs),'regressed_vs_local':sum(r['selected'][m]>r['local_baseline'][m] for r in rs),'improved':sum(r['selected'][m]<r['baseline'][m] for r in rs),'regressed':sum(r['selected'][m]>r['baseline'][m] for r in rs)} for m in metrics},'ledger':dict(Counter(x['status'] for r in rs for x in r['receipt']['ledger']))}
    summary={p:summarize([r for r in rows if r['panel']==p]) for p in ('unrestricted','line','ring')};summary['unrestricted_by_family']={f:summarize([r for r in rows if r['panel']=='unrestricted' and r['family']==f]) for f in sorted(set(r['family'] for r in rows))};summary['replayed']=len(rows)
    o.out.write_text(json.dumps({'summary':summary,'rows':rows},separators=(',',':'))+'\n');print(json.dumps(summary,indent=2));print('elapsed',time.monotonic()-start)
if __name__=='__main__':main()

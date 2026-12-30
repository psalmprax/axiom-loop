"""Small independent receipt audit of compact ledger/witnesses; full native replay in replay.cpp."""
import json, hashlib, math
from pathlib import Path
from collections import Counter
H=Path(__file__).parent
rows=[json.loads(s) for s in (H/'blocks.jsonl').read_text().splitlines()]
summary=json.loads((H/'summary.json').read_text());replay=json.loads((H/'verification.json').read_text())
assert len(rows)==160 and rows[0]['first_id']==16000000 and rows[-1]['last_id']==31999999
acc=Counter();hist=[0]*11;families=[0]*3
for j,b in enumerate(rows):
 assert b['first_id']==16000000+j*100000 and b['last_id']==b['first_id']+99999
 assert b['cases']==100000 and b['coefficient_comparisons']==1000000
 assert sum(b['counts'].values())==100000 and sum(b['first_nonintegral_order'])==100000
 assert b['families']==[50000,25000,25000] and b['counts']['pass']==50000
 assert b['first_nonintegral_order'][0]==b['counts']['pass']+b['counts']['counterexample']
 assert b['first_obstruction_after_order7']==sum(b['first_nonintegral_order'][8:])
 acc.update(b['counts'])
 for i,x in enumerate(b['first_nonintegral_order']):hist[i]+=x
 for i,x in enumerate(b['families']):families[i]+=x
full=hashlib.sha256(''.join(b['sha256']for b in rows).encode()).hexdigest()
assert full==summary['block_digest_sha256'] and acc==summary['counts']==replay['counts'] and hist==summary['first_nonintegral_order'] and families==summary['families']
assert replay['errors']==0 and replay['replayed_cases']==16000000 and replay['blocks']==160
# Third language exact witness calculation: characteristic recurrence and explicit signed Stirling coefficients.
S=[[0]*11 for _ in range(11)];S[0][0]=1
for k in range(1,11):
 for m in range(1,k+1):S[k][m]=S[k-1][m-1]-(k-1)*S[k-1][m]
seen=set();wcnt=Counter()
for line in (H/'witnesses.jsonl').read_text().splitlines():
 w=json.loads(line);z=w['id']-16000000;assert 0<=z<16000000;domain,j=divmod(z,4000);s=domain-2000;p=s%2
 f=0 if j<2000 else 1 if j<3000 else 2
 g=2*(j if f==0 else j-1999 if f==1 else j-3000)+p
 D=g*g+(0 if f==0 else 4 if f==1 else -4*math.factorial(10));q=(s*s-D)//4;c2=math.comb(s,2)-q if s>=0 else s*(s-1)//2-q
 assert w['family']==f and w['discriminant']==D and w['product']==q and w['input']=={'rank':2,'horizon':10,'infinite':True,'c1':s,'c2':c2}
 P=[2,s]
 for k in range(2,11):P.append(s*P[-1]-q*P[-2])
 t=[sum(S[k][m]*P[m] for m in range(1,k+1))for k in range(1,11)]
 assert t==list(map(int,w['numerators']))
 fail=next((k for k,x in enumerate(t,1)if x%math.factorial(k)),0)
 r=math.isqrt(D)if D>=0 else -1;split=D>=0 and r*r==D and (s-r)%2==0
 status='pass'if split else'refused'if fail else'counterexample'
 assert w['status']==status and w['first_nonintegral_order']==fail
 if split:assert w['roots']==[(s-r)//2,(s+r)//2]
 key=(z//100000,status);assert key not in seen;seen.add(key);wcnt[status]+=1
assert len(seen)==480 and all(v==160 for v in wcnt.values())
out={'block_count':len(rows),'compact_witnesses':len(seen),'witness_counts':dict(wcnt),'replayed_cases':replay['replayed_cases'],'digest':full,'errors':0}
(H/'ledger_verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))

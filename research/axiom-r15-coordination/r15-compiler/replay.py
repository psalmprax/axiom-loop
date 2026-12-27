"""Independent original source replay, not only R14 gate equivalence."""
from pathlib import Path
import json,hashlib,itertools
from scientia_x.quantum_sparse_phase import verify_sparse_phase
P=Path(__file__).parent;R=P.parent/'AXIOM-R14'/'AXIOM-R13'/'AXIOM-INVENTIVE-R12'/'r12-flat-phase';a={x['id']:x for x in json.load(open(R/'receipt.json'))['rows']};b={x['id']:x for x in json.load(open(R/'fixtures/r11-receipt.json'))['rows']};s=json.load(open(R/'fixtures/r6-panel.json'))['rows'];c=json.load(open(P/'selected-receipt.json'))['rows']
def simulate(g,x,width,off):
 a=[(x>>j)&1 for j in range(width)];p=off
 for op,*v in g:
  if op=='CX':a[v[1]]=(a[v[1]]+a[v[0]])%2
  elif op=='CCX':a[v[2]]=(a[v[2]]+a[v[0]]*a[v[1]])%2
  elif op=='X':a[v[0]]=1-a[v[0]]
  elif op=='SWAP':a[v[0]],a[v[1]]=a[v[1]],a[v[0]]
  elif op=='P8':p=(p+v[1]*a[v[0]])%8
  elif op in ('CZ','CCZ'):
   t=1
   for j in v:t*=a[j]
   p=(p+4*t)%8
  else:raise ValueError(op)
 return sum(a[j]<<j for j in range(width)),p%8
checks=0;symbolic=[];rows=[]
for q in c:
 id=q['id'];x=a[id];n=x['n'];g=q['gates'];tab=x.get('table',b.get(id,{}).get('table'));off=(x['global_phase']+q['additional_global_phase'])%8
 if tab is not None:
  width=max([n]+[1+max(v[:1] if op=='P8' else v) for op,*v in g]);
  for i,t in enumerate(tab):
   y,phase=simulate(g,i,width,off)
   if y!=i or phase!=t:raise ArithmeticError(('original source table mismatch',id,i,y,phase,t))
  checks+=len(tab);rows.append({'id':id,'table_checks':len(tab)})
 else:
  i=int(id.split('-')[-1]);orig=s[i];p={}
  for m,k in orig['hidden_features']:
   v=[j for j in range(n) if m>>j&1]
   for d,k2 in ((1,k),(2,-2*k),(3,4*k)):
    for js in itertools.combinations(v,d):
     h=sum(1<<j for j in js);p[h]=(p.get(h,0)+k2)%8
  cert=verify_sparse_phase(n,[(m,k) for m,k in p.items() if k],g,global_phase=3,circuit_global_phase=off);symbolic.append({'id':id,'certificate':cert})
print('original independent basis checks',checks,'symbolic',len(symbolic),'coefficients',sum(r['certificate']['coefficient_count'] for r in symbolic),flush=True)
(P/'independent-replay.json').write_text(json.dumps({'table_checks':checks,'table_rows':rows,'symbolic_rows':symbolic},indent=2)+'\n')
# Pareto alternate also independently verified from original monomial source.
q=json.load(open(P/'pareto-alternative.json'));x=a[q['id']];n=x['n'];orig=s[int(q['id'].split('-')[-1])];p={}
for m,k in orig['hidden_features']:
 v=[j for j in range(n) if m>>j&1]
 for d,k2 in ((1,k),(2,-2*k),(3,4*k)):
  for js in itertools.combinations(v,d):
   h=sum(1<<j for j in js);p[h]=(p.get(h,0)+k2)%8
cert=verify_sparse_phase(n,[(m,k) for m,k in p.items() if k],q['gates'],global_phase=3,circuit_global_phase=3)
print('Pareto alternative independently checked',cert['coefficient_count'],flush=True)
r=json.load(open(P/'independent-replay.json'));r['pareto_certificate']=cert;(P/'independent-replay.json').write_text(json.dumps(r,indent=2)+'\n')
# Fresh controls: independently expand source parity masks to original Z8
# monomials (not using selected gate capture) or exhaustively replay native
# generated gate programs using Boolean list evaluator.
f={x['id']:x for x in json.load(open(P/'fresh-fixture.json'))['rows']};fresh=[]
for q in json.load(open(P/'fresh-receipt.json'))['rows']:
 x=f[q['id']];n=x['n'];g=q['selected_gates'];p={}
 if 'parities' in x:
  for m,k in x['parities']:
   v=[j for j in range(n) if m>>j&1]
   for d,k2 in ((1,k),(2,-2*k),(3,4*k)):
    for js in itertools.combinations(v,d):
     h=sum(1<<j for j in js);p[h]=(p.get(h,0)+k2)%8
  cert=verify_sparse_phase(n,[(m,k) for m,k in p.items() if k],g,global_phase=0,circuit_global_phase=0);fresh.append({'id':x['id'],'certificate':cert})
 else:
  for i in range(1<<n):
   if simulate(g,i,n,0)!=simulate(x['gates'],i,n,0):raise ArithmeticError('fresh native original mismatch')
  fresh.append({'id':x['id'],'basis_checks':1<<n})
r=json.load(open(P/'independent-replay.json'));r['fresh_rows']=fresh;(P/'independent-replay.json').write_text(json.dumps(r,indent=2)+'\n');print('fresh symbolic coefficients',sum(x.get('certificate',{}).get('coefficient_count',0) for x in fresh),'fresh basis checks',sum(x.get('basis_checks',0) for x in fresh),flush=True)

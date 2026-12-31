"""Source-bound mixed hybrid matrix, gauge and recursive extraction proof."""
from pathlib import Path
import json,hashlib,sys,math,itertools,struct,random
P=Path(__file__).parent;R=P.parents[1];RB=R/'qos-nexus-qec/rate-bound/output';RG=R/'qos-nexus-qec/geometry'
sys.path.insert(0,str(RG))
from matrices import check,rank,compose,parity
from accounting import stats,combine
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def sig(v,rows):return sum(parity(v,x)<<i for i,x in enumerate(rows))
def xor(xs):
 v=0
 for x in xs:v^=x
 return v
def masks(n,t):
 for w in range(t+1):
  for p in itertools.combinations(range(n),w):yield sum(1<<j for j in p)
def gauge(c):
 out=dict(c);visits=0
 for l,s in [('lx','sx'),('lz','sz')]:
  if c['name'].startswith('H'):continue  # already complete Hamming gauge
  space=c[s];steps=[0]+space+[a^b for a,b in itertools.combinations(space,2)];new=[]
  for x in c[l]:
   y=x
   for _ in range(len(space)):
    z=min((y^w for w in steps),key=lambda q:(q.bit_count(),q));visits+=len(steps)
    if z.bit_count()>=y.bit_count():break
    y=z
   assert rank(space+[x^y])==len(space);new.append(y)
  out[l]=new
 out['independent_checks']=check(out);return out,visits
def run():
 selected=load(P/'lane-transfer.json')['selected'];fallback=load(P/'search.json')['best'][0];strict=load(P/'search.json')['strict_gtc'][0]
 names=set(selected['sequence']+fallback['sequence']+strict['sequence']);base={};pins={};certs={}
 g=load(RG/'gauged-matrices.json')['base']
 for name in sorted(names):
  if name in g:
   c=g[name];check(c);base[name]=c;pins[name]=dict(source='qos-nexus-qec/geometry/gauged-matrices.json',sha256=sha(RG/'gauged-matrices.json'));continue
  path=RB/(name+'-matrix.json');d=load(path);H=[int(x,16)for x in d['H']];t=d['t']
  c=dict(name=name,n=d['n'],k=d['k'],sx=H,sz=H,lx=[int(x,16)for x in d['logical_X']],lz=[int(x,16)for x in d['logical_Z']],distance_lower=[2*t+1]*2);c['independent_checks']=check(c)
  cert=load(RB/(name+'-distance.json'));w=sum(1<<q for q in cert['witness_indices_zero_based'])
  assert cert['passed']and cert['duplicate_syndromes']==0 and cert['all_packed_syndromes_replayed']==sum(math.comb(c['n'],j)for j in range(t+1))and w.bit_count()==2*t+1 and not sig(w,H)and rank(H+[w])==len(H)+1
  certs[name]=dict(actual_prior_syndromes=cert['all_packed_syndromes_replayed'],exact_distance_witness=w)
  pins[name]=dict(source=str(path.relative_to(R)),sha256=sha(path),distance_receipt_sha256=sha(RB/(name+'-distance.json')))
  base[name]=c
 # GTC and Hamming previously gauged. Apply exact quotient pair descent
 # to selected BCH logical representatives, preserving all lane labels.
 gauged={};visits=0
 for name,c in base.items():
  if name.startswith('n'):z,v=gauge(c);visits+=v;gauged[name]=z
  else:gauged[name]=c
 profiles=[]
 for label,p in [('selected_lane_transfer',selected),('whole_block_hamming_bch',fallback),('strict_gtc',strict)]:
  for variant,bb in [('source',base),('gauge',gauged)]:
   current=None;steps=[]
   for name in p['sequence']:
    s=stats(bb[name]);current=s if current is None else combine(current,s);steps.append(dict(base=name,**current))
   assert current['n']==p['block_n']and current['k']==p['block_k']and current['distance_lower']==p['distance_lower']
   blocks=p['blocks'];assert blocks*current['n']==p['data']and blocks*(current['rankX']+current['rankZ'])==p['ancilla']
   profiles.append(dict(label=label,variant=variant,sequence=p['sequence'],levels=steps,blocks=blocks,data=p['data'],ancilla=p['ancilla'],total=p['total'],joint_scaled=p['joint_scaled'],full_round_ideal_CNOTs=blocks*(current['check_weight_X']+current['check_weight_Z']),max_check_weight=max(current['max_check_X'],current['max_check_Z'])))
 # Actual explicit 31*63=1953-data selected prefix, exact check matrix
 # commutation and logical pair identities. Avoid large output artifact.
 c=compose(gauged['n31-t2'],gauged['n63-t3']);prefix=dict(n=c['n'],k=c['k'],checks=c['independent_checks'],serialized_full_matrix_sha256=hashlib.sha256(json.dumps(c,sort_keys=True,separators=(',',':')).encode()).hexdigest())
 # Source actual n31-t2 native decoder table, independent enumeration.
 i=gauged['n31-t2'];h=gauged['H8'];rows=i['sx'];table={}
 for e in masks(i['n'],2):
  s=sig(e,rows);assert s not in table;table[s]=e
 raw=(RB/'n31-t2-table.bin').read_bytes();n,t,entries=struct.unpack_from('<III',raw);assert (n,t,entries)==(31,2,len(table))
 for j in range(entries):
  s,packed=struct.unpack_from('<II',raw,12+8*j);v=0
  while packed:
   q=(packed&127)-1;assert q>=0;v|=1<<q;packed>>=7
  assert table[s]==v
 # Actual correlated failure test on a cross-family prefix n31×H8,
 # all 11 logical lanes adversarially co-fail in one inner block.
 rng=random.Random(286091);cases=0;lane_decodes=0
 for axis in (0,1):
  li=i['lz'if axis==0 else'lx'];ops=i['lx'if axis==0 else'lz'];lh=h['lz'if axis==0 else'lx']
  hrows=h['sx'];htab={sig(x,hrows):x for x in masks(h['n'],1)}
  assert len(htab)==h['n']+1
  for trial in range(64):
   bad=rng.randrange(h['n']);lane=[0]*i['k']
   for j in range(h['n']):
    if j==bad:mask=(1<<i['k'])-1 if trial==0 else rng.randrange(1,1<<i['k']);e=xor(x for k,x in enumerate(ops)if mask>>k&1)
    else:e=sum(1<<k for k in rng.sample(range(i['n']),rng.randrange(3)))
    v=e^table[sig(e,rows)];y=sig(v,li);assert y==(mask if j==bad else 0)
    for k in range(i['k']):lane[k]|=(y>>k&1)<<j
   for v in lane:
    w=v^htab[sig(v,hrows)];assert sig(w,lh)==0;lane_decodes+=1
   cases+=1
 out=dict(passed=True,source_matrix_pins=pins,distance_certificates=certs,actual_gauge_visits=visits,base_matrices=gauged,profiles=profiles,explicit_selected_prefix=prefix,actual_first_level_native_table_rows_independently_replayed=entries,actual_BCH_Hamming_correlated_child_error_cases=cases,actual_outer_logical_lane_decodes=lane_decodes,scope='Actual exact source mask/pair checks, prior native distance certificates, independently rebuilt selected first-layer syndrome table, explicit two-layer matrix proof and actual cross-family correlated child decoder tests; no new full-width quantum shots.')
 (P/'certify.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print([(x['label'],x['variant'],x['total'],x['full_round_ideal_CNOTs'],x['max_check_weight'])for x in profiles]);print(prefix,cases,lane_decodes)
if __name__=='__main__':run()

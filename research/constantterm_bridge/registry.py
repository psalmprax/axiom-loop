"""Exact source-bound ConstantTerm headline and comparator obligation registry.

This is an inventory of an external formal challenge, not a local replay of
its 99.7GB elaborated proof export. No theorem is promoted by its name,
comparator coverage, a bounded experiment, or a lexical source match.
"""
from __future__ import annotations
import hashlib,itertools,json,math,random,re
from pathlib import Path
from bisect import bisect_right

COMMIT='2e2c0bfdd88e'
CHALLENGE_SHA='7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d'
COMPARATOR_SHA='ed38cb3f4b485b1110c11b77529d609d00f75b31283bc1e75ced2452e8e7b18e'
EXTERNAL_VERIFICATION={'provider':'Andrew V. Sutherland, MIT','source':'https://math.mit.edu/~drew/gln/','published_update':'2026-12-30T15:40:00Z','passed_checks':6,'no_verdict_checks':2,'rejected_checks':0,'challenge_theorems':3858,'headline_theorems':29,'scope':'externally reported independent verification of authors formal challenge statements, not semantic equivalence to classical conjectures; not locally repeated'}
GROUPS={
 'shtuka':('points_are_zeros_definition','shtukas_definition','periodRings'),
 'representation':('functoriality_all_representations','arthurForm','genericTempered','base_change_induction_strong_artin'),
 'reciprocity':('words','cusp_forms_equiv_irreducible_representations','galois_to_automorphic','automorphic_to_galois','artin_type_implies_artin'),
 'analytic':('ramanujan_selberg','ramanujan','riemann_hypothesis_standard_and_pairs','riemann_hypothesis_automorphic_and_sato_tate','grandRiemann','eigenvalue_one_quarter_implies_artin','eigenvalueOneQuarter'),
 'motives':('purity_and_riemann_hypothesis','arithmetic_representations_de_rham','weight_monodromy_theorem','weights_zero_one_iff_abelian_varieties','hasse_weil_smooth_proper','riemannForMotives','automorphyOfMotives'),
 'covers':('section_conjecture_theorem','p_curvature_theorem','cusp_forms_are_covers')}
ALIAS={
 'ramanujan':('ramanujan_selberg',),
 'riemannForMotives':('purity_and_riemann_hypothesis','galois_to_automorphic','hasse_weil_smooth_proper'),
 'automorphyOfMotives':('galois_to_automorphic','hasse_weil_smooth_proper'),
 'grandRiemann':('riemann_hypothesis_standard_and_pairs','riemann_hypothesis_automorphic_and_sato_tate'),
 'eigenvalueOneQuarter':('eigenvalue_one_quarter_implies_artin','artin_type_implies_artin')}

def sha(x):return hashlib.sha256(x).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()

def index(challenge:Path,comparator:Path):
 c=challenge.read_bytes();m=comparator.read_bytes()
 if sha(c)!=CHALLENGE_SHA or sha(m)!=COMPARATOR_SHA:raise ValueError('external source pin mismatch')
 # The fixed pinned version has three Results namespace blocks and no
 # arbitrary syntax execution. Parse exact declaration byte ranges only.
 blocks=list(re.finditer(rb'(?m)^namespace Results\n(.*?)^end Results$',c,re.S|re.M))
 if len(blocks)!=3:raise ValueError('unexpected Results namespaces')
 found=[]
 for b in blocks:
  raw=b[1];origin=b.start(1)
  matches=list(re.finditer(rb'(?m)^theorem ([A-Za-z_][A-Za-z0-9_]*)\s*:.*?:= sorry(?=\s*$|\n)',raw,re.S|re.M))
  cursor=0
  for d in matches:
   if raw[cursor:d.start()].strip():raise ValueError('unparsed headline namespace content')
   start=origin+d.start();end=origin+d.end();name=d[1].decode();body=c[start:end];refs=re.findall(rb'type_of%\s+@([A-Za-z_][A-Za-z0-9_]*)',body)
   found.append({'name':'Results.'+name,'line':c.count(b'\n',0,start)+1,'byte_offset':start,'byte_length':end-start,'statement_sha256':sha(body),'statement_with_eol_sha256':sha(c[start:c.find(b'\n',end)+1]),'alias_dependencies':['Results.'+x.decode()for x in refs if x.decode()in ALIAS.get(name,())]})
   cursor=d.end()
  if raw[cursor:].strip():raise ValueError('unparsed headline tail')
 names=[x['name']for x in found];d=json.loads(m);tn=d['theorem_names']
 if len(names)!=29 or len(set(names))!=29 or tn[:29]!=names or len(tn)!=3858 or len(set(tn))!=3858:raise ValueError('comparator/headline coverage mismatch')
 if d['permitted_axioms']!=['propext','Classical.choice','Quot.sound'] and set(d['permitted_axioms'])!={'propext','Classical.choice','Quot.sound'}:raise ValueError('permitted axioms mismatch')
 owners={}
 for group,entries in GROUPS.items():
  for name in entries:
   key='Results.'+name
   if key in owners:raise ValueError('duplicate ownership')
   owners[key]=group
 if set(owners)!=set(names):raise ValueError('incomplete owner partition')
 for x in found:
  short=x['name'].split('.',1)[1];expected=['Results.'+y for y in ALIAS.get(short,())]
  if x['alias_dependencies']!=expected:raise ValueError('alias dependency mismatch')
  x['owner']=owners[x['name']];x['kind']='alias-conjunction'if expected else 'headline-conjunction'
 # Comparator obligation order is preserved for exact rank/partition.
 auxiliary=tn[29:];prefix={}
 for k in auxiliary:
  p=k.split('.',1)[0];prefix[p]=prefix.get(p,0)+1
 return {'schema':'constantterm-headline-registry/1','source_commit':COMMIT,'challenge_sha256':CHALLENGE_SHA,'comparator_sha256':COMPARATOR_SHA,'challenge_lines':c.count(b'\n'),'headlines':found,'total_comparator_names':len(tn),'headline_count':29,'primary_conjunctions':24,'alias_conjunctions':5,'auxiliary_count':len(auxiliary),'auxiliary_name_sha256':sha(canon(auxiliary)), 'auxiliary_names':auxiliary,'auxiliary_namespace_counts':prefix,'permitted_axioms':d['permitted_axioms'],'external_verification':EXTERNAL_VERIFICATION}

# Exact colexicographic rank for five distinct omitted comparator obligations.
# This is a mutually exclusive adverse-coverage case space, not mathematical
# proof search or executed agents. C(n,k) cardinality and rank proof are exact.
def subset_rank(ids,n,k=5):
 if len(ids)!=k or any(type(i)is not int or not 0<=i<n for i in ids)or list(ids)!=sorted(set(ids)):raise ValueError('invalid subset')
 return sum(math.comb(x,i)for i,x in enumerate(ids,1))
def subset_unrank(rank,n,k=5):
 if type(rank)is not int or not 0<=rank<math.comb(n,k):raise ValueError('rank outside domain')
 out=[];upper=n-1
 for i in range(k,0,-1):
  lo=i-1;hi=upper
  while lo<hi:
   mid=(lo+hi+1)//2
   if math.comb(mid,i)<=rank:lo=mid
   else:hi=mid-1
  out.append(lo);rank-=math.comb(lo,i);upper=lo-1
 assert rank==0
 return tuple(reversed(out))
def bounds(total,shards,worker):
 if not 0<=worker<shards or total<shards or shards<=0:raise ValueError('invalid shard')
 return (worker*total//shards,(worker+1)*total//shards)
def owner(total,shards,rank):
 if not 0<=rank<total or total<shards or shards<=0:raise ValueError('invalid rank')
 return ((rank+1)*shards-1)//total

def require_exact_coverage(expected,actual):
 if len(actual)!=len(set(actual))or set(actual)!=set(expected):raise ValueError('missing, duplicate or unrecognized comparator obligations')
 return True

def partition_study(registry):
 n=registry['total_comparator_names'];names=[h['name']for h in registry['headlines']]+registry['auxiliary_names'];total=math.comb(n,5);shards=10_000_000_000_000
 rng=random.Random(20261231133038);rankchecks=100_000;boundchecks=100_000
 for i in range(rankchecks):
  r=rng.randrange(total);s=subset_unrank(r,n);assert subset_rank(s,n)==r
 for i in range(boundchecks):
  w=rng.randrange(shards);a,b=bounds(total,shards,w);assert a<b and owner(total,shards,a)==owner(total,shards,b-1)==w
  if w+1<shards:assert bounds(total,shards,w+1)[0]==b
 # Actual representative tamper executions. All omissions fail by exact set
 # equality independent of rank count; enumeration of trillions unnecessary.
 controls=0
 for i in range(512):
  omit=set(subset_unrank(rng.randrange(total),n));bad=[x for k,x in enumerate(names)if k not in omit]
  try:require_exact_coverage(names,bad)
  except ValueError:controls+=1
  else:raise AssertionError('missing obligations admitted')
 assert require_exact_coverage(names,names)
 for bad in (names[:-1]+[names[0]],names[:-1]+['not-an-obligation']):
  try:require_exact_coverage(names,bad)
  except ValueError:controls+=1
  else:raise AssertionError('corruption admitted')
 return {'passed':True,'analytical_five_omission_patterns':total,'analytical_shards':shards,'actual_rank_roundtrips':rankchecks,'actual_boundary_controls':boundchecks,'actual_coverage_tamper_refusals':controls,'scope':'Exact rank/unrank of five-omission adverse coverage patterns; not proof search or individual agents. All nonempty omissions fail equality algebraically.'}


def run_study(repos):
 reg=index(Path(repos['challenge']),Path(repos['comparator']));result=partition_study(reg)
 out=Path(repos['study_output']);out.mkdir(parents=True,exist_ok=True);(out/'headlines.json').write_bytes(canon(reg));(out/'partition.json').write_bytes(canon(result));return {'passed':True,'scope':'Exact external challenge obligation inventory and mutually exclusive head/omission verification partition, not local re-derivation of external proofs.','headlines':29,'comparator_names':3858,'partition':result,'registry_sha256':sha(canon(reg))}

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('challenge');p.add_argument('comparator');p.add_argument('out');a=p.parse_args();print(json.dumps(run_study({'challenge':a.challenge,'comparator':a.comparator,'study_output':a.out}),sort_keys=True))

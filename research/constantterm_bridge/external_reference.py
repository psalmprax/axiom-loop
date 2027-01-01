"""Read-only source-level witness that every headline has an external proof wrapper.

Checks exact statement text and source hashes at the independently audited
ConstantTerm commit. Does NOT elaborate Lean, check dependency closure, or
validate that the formal statement means its classical mathematical name.
"""
from pathlib import Path
import hashlib,json,re
from .registry import index,sha,canon
FILES={
 'All':('5e06307a29007d5d3f038dfef0f72e837328d366117ba50e7fd69474e2d4022d','045bd272daf70bcd20cc291c62c420de16fd23b3'),
 'Main':('599bf0ba865b92d95304347f4a60b05341647eb760510a9b2c9b4d1a0bef1cca','2656a8af4d243dc204415bd633aab71118518c4c'),
 'Definitions':('ad876bfd99454992b0796607c7d9cbe0b6a5a7845fb533d580872ce585e5178e','538fedee4bd42961ccac35ed9d5303ee883b03bc'),
 'Beyond':('3123248fccb7d39abd9b45f56c510debce686fa55212b295001c4a68e28dc6d0','037987e9b317d168ae7cc07abd02d4ddd1f058bc')}

def git_blob(data):return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()

def audit(root):
 root=Path(root);r=index(root/'Challenge.lean',root/'comparator.json');challenge=(root/'Challenge.lean').read_bytes();modules={}
 for name,(h,g) in FILES.items():
  p=root/('Results-'+name+'.lean');data=p.read_bytes()
  if sha(data)!=h or git_blob(data)!=g:raise ValueError('external wrapper source pin changed')
  modules[name]=data
 if not all(('import Results.'+name).encode() in modules['All']for name in ('Main','Definitions','Beyond')):raise ValueError('main module missing headline parents')
 rows=[]
 for x in r['headlines']:
  name=x['name'].split('.',1)[1];start=x['byte_offset'];decl=challenge[start:start+x['byte_length']]
  if not decl.endswith(b':= sorry'):raise ValueError('challenge marker changed')
  head=decl[:-len(b' sorry')]
  hits=[]
  for module,b in modules.items():
   hits.extend((module,m.start())for m in re.finditer(rb'(?m)^theorem '+re.escape(name.encode())+rb'\s*:',b))
  if len(hits)!=1:raise ValueError('external declaration missing/ambiguous')
  module,i=hits[0];b=modules[module]
  if b[i:i+len(head)]!=head:raise ValueError('proof wrapper statement text differs')
  m=re.search(rb'(?m)^(?:theorem |end Results)',b[i+len(head):]);j=i+len(head)+(m.start()if m else len(b)-i-len(head));body=b[i+len(head):j].strip()
  if not body or re.search(rb'\bsorry\b|\badmit\b',body):raise ValueError('missing direct proof body')
  if x['alias_dependencies'] and any(('@'+d.split('.')[-1]).encode()not in body for d in x['alias_dependencies']):raise ValueError('alias wrapper mismatch')
  rows.append({'name':x['name'],'external_module':'Results.'+module,'line':b.count(b'\n',0,i)+1,'statement_text_identical':True,'direct_proof_body_sha256':sha(body),'no_direct_sorry_marker':True,'body_bytes':len(body),'alias_dependencies':x['alias_dependencies']})
 return {'passed':True,'scope':'29 direct proof wrapper statement headers text-identical with pinned challenge; direct body markers checked only; dependency graph and compiled proof export not rechecked. Independent external kernel comparison separately reported.','external_commit':r['source_commit'],'source_files':{k:{'sha256':v[0],'git_blob_sha1':v[1]}for k,v in FILES.items()},'headline_wrapper_count':len(rows),'rows':rows,'external_checker':r['external_verification'],'locally_checked_full_lean_proofs':0,'classical_semantic_equivalence_verified':0}

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('out',type=Path);a=p.parse_args();r=audit(a.input);a.out.write_bytes(canon(r));print(r['headline_wrapper_count'],r['scope'])

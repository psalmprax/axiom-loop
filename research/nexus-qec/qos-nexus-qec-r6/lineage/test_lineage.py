"""Synthetic source-revision controls, no quantum performance claim."""
import json,tempfile
from pathlib import Path
from lineage import *
R=P.parent;E=R/'optimizer/engine.py';A=R/'audit/verdict.py';F=R/'audit/fixture_adapter.py'
def run():
 with tempfile.TemporaryDirectory(dir=P) as tmp:
  t=Path(tmp);parent=t/'parent';engine=load(E,h(E));e=engine.Engine(F,parent)
  try:r=e.run(30,3)
  finally:e.close()
  assert r['state']=='admitted'
  audit=load(A,h(A));v=audit.verify(parent,r['identity'],r['checkpoint_sha256']);vp=t/'verdict.json';vp.write_bytes(canonical(v))
  child=t/'child.py';child.write_text(f"""import importlib.util
p={str(F)!r};s=importlib.util.spec_from_file_location('synthetic_parent',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
canonical_config=m.canonical_config
baseline_from_parent=m.canonical_config
generate=m.generate
evaluate=m.evaluate
verify=m.verify
def source_paths():return [p]
def seed_panel(c,panel):return list(panel)
""")
  args=[parent,r['identity'],r['checkpoint_sha256'],h(parent/'receipt.json'),vp,h(vp),A,h(A),child,h(child),[202701070001,202701070011],[202701079901]]
  x=plan(*args);pp=t/'plan.json';pp.write_bytes(canonical(x))
  y=launch(pp,h(pp),t/'positive',E,h(E),2,1);assert y['passed'] and y['child_fresh_baseline_evaluations']==2 and y['parent_old_candidates_replayed']==0
  print('synthetic source revision positive PASS')
  cases=[]
  for idx,val,name in [(2,'0'*64,'checkpoint'),(3,'0'*64,'receipt'),(5,'0'*64,'verdict'),(10,[202701030701,202701070011],'reused seed')]:
   bad=args.copy();bad[idx]=val
   try:plan(*bad)
   except (ValueError,AssertionError):cases.append(name)
   else:raise AssertionError(name)
  old=child.read_text();child.write_text(old+'\n# source changed\n')
  try:launch(pp,h(pp),t/'changed',E,h(E),2,1)
  except (ValueError,AssertionError):cases.append('child source drift')
  else:raise AssertionError('drift')
  child.write_text(old+'''\ndef seed_panel(c,panel):return list(panel)+[202701030701]\n''');bad=args.copy();bad[9]=h(child)
  try:plan(*bad)
  except (ValueError,AssertionError):cases.append('derived seed collision')
  else:raise AssertionError('derived seed')
  child.write_text(old+'''\ndef evaluate(c,s,o):\n r=m.evaluate(c,s,o);r['scope']='changed contract';return r\n''');bad=args.copy();bad[9]=h(child)
  badplan=plan(*bad);bp=t/'bad-plan.json';bp.write_bytes(canonical(badplan))
  try:launch(bp,h(bp),t/'bad-contract',E,h(E),2,1)
  except (ValueError,AssertionError):cases.append('contract drift')
  else:raise AssertionError('contract')
  print('negative controls refused:',', '.join(cases));assert len(cases)==7
  return {'passed':True,'synthetic_positive':1,'negative_controls':cases,'parent_old_candidates_replayed':0,'scope':'synthetic adapter lineage only'}
if __name__=='__main__':
 r=run();(P/'synthetic-tests.json').write_bytes(canonical(r)+b'\n')

"""Explicit child adapter revision: retains real geometry evaluator, changes anchor baseline."""
import importlib.util,sys
from pathlib import Path
P=Path(__file__).resolve().parent;OLD=P.parent/'geometry/adapter.py'
spec=importlib.util.spec_from_file_location('lineage_geometry_parent',OLD);m=importlib.util.module_from_spec(spec);sys.path.insert(0,str(OLD.parent));sys.modules[spec.name]=m
try:spec.loader.exec_module(m)
finally:sys.path.pop(0)
def canonical_config(c):
 c=dict(c)
 if c.get('kind')=='twisted_periodic':
  assert set(c)=={'kind','w','h','s','rounds','shots'} and all(type(c[k])is int for k in ('w','h','s','rounds','shots'))
 elif c.get('kind')=='planar_pair':
  assert set(c)=={'kind','d','rounds','shots'} and all(type(c[k])is int for k in ('d','rounds','shots'))
 else:raise ValueError('geometry config')
 assert c['rounds']==8 and c['shots']==16000
 return c
def baseline_from_parent(c):return canonical_config(c)
def generate(i,c):return m.generate(i,c)
def evaluate(c,s,o):return m.evaluate(c,s,o)
def verify(c,s,r,o):return m.verify(c,s,r,o)
def source_paths():return [P/'geometry_child.py',*m.source_paths()]
def seed_panel(c,panel):
 blocks=1 if c['kind']=='twisted_periodic' else 2
 return [(x+i*1009+j*2003+k*4001)%(2**63-1)for x in panel for i in range(2)for j in range(2)for k in range(blocks)]

"""Fresh hardened checker replay of unchanged actual benchmark outputs.
No false claim that optimizer was re-timed under metadata hardening.
"""
from pathlib import Path
import json,time,hashlib
from parallel_pass import *
P=Path(__file__).parent
def run():
 receipt=json.loads((P/'receipt.json').read_text());base=ROOT/'qos-r3/program/results/stable10m';out=[]
 for r in receipt['actual_template_runs']:
  h=r['source_template'];f=base/(h+'.json');c=json.loads(f.read_text());require(digest(c)==h,'frozen source mismatch')
  require(r['serial']['candidate_sha256']==r['parallel']['candidate_sha256']==h,'non-identity requires full candidate replay')
  t=time.monotonic();plan=partition(c)
  rows=[dict(owner=j['owner'],source_sha256=j['source_sha256'],gates=j['gates'],policy='identity')for j in plan['jobs']]
  result=verify_merge(c,plan,rows);require(result['circuit']==c and result['proof']['passed']and result['source_coverage']==len(c['gates']),'hardened replay mismatch')
  out.append(dict(source=h,owners=len(rows),actual_gates_checked=result['source_coverage'],candidate_sha256=digest(result['circuit']),proof=result['proof'],seconds=round(time.monotonic()-t,6)))
 result=dict(passed=True,scope='Fresh final metadata-hardened source/ownership/merge replay of identity outputs; prior measured optimization times predate metadata-only hardening; no new timed optimization in this replay.',checker_sha256=hashlib.sha256((P/'parallel_pass.py').read_bytes()).hexdigest(),benchmark_receipt_sha256=hashlib.sha256((P/'receipt.json').read_bytes()).hexdigest(),actual_replays=out)
 (P/'reverify.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':run()

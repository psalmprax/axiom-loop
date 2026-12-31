"""Independent actual output replay; no tensor or chart generator imports."""
from pathlib import Path
import sys,json,hashlib,time,subprocess,tempfile
P=Path(__file__).parent;R=P.parents[1];old=R/'qos-r2/tensor';sys.path.insert(0,str(R/'qos100k/audit'))
from tensor10m_audit import SplitMix,biased
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run():
 t=time.monotonic();tests=[]
 for name,n,m,seed in [('sample10m.bin',10000000,'all',20261231155123),('sample100k.bin',100000,'none',20261231155123),('sample100k-single.bin',100000,'single',20261231155123),('sample100k-fresh.bin',100000,'single',9)]:
  rng=SplitMix(seed);out=bytearray(n);nonuniform=0
  for i in range(n):
   if (m=='all'and i>=3 and i%3==0)or(m=='single'and i==n//2+1):
    out[i]=biased(rng,1 if out[i-1]==out[i-2]else -1);nonuniform+=1
   else:out[i]=rng.bit()
  raw=(P/name).read_bytes();assert raw==out==(old/name).read_bytes()
  # Every physical tensor ID is compared with independently materialized frozen R2 array.
  state=(P/(name+'.state_ids')).read_bytes();assert state==(old/(name+'.state_ids')).read_bytes()and len(state)==n
  tests.append(dict(width=n,mode=m,seed=seed,measurement_bytes_verified=n,state_id_bytes_verified=n,measurement_sha256=hashlib.sha256(raw).hexdigest(),state_sha256=hashlib.sha256(state).hexdigest(),nonuniform=nonuniform,random_bits=rng.bits))
 # Fail closed on false orbit/width/mode and corrupted right recurrence.
 with tempfile.TemporaryDirectory()as d:
  d=Path(d);exe=P/'orbit_stream';tab=old/'tables.txt';layout=old/'layout.txt'
  badchart=d/'badchart.txt';badchart.write_text('1 4 2\n')
  badtab=d/'badtable.txt';badtab.write_text(tab.read_text().replace('4 1 1 2\n','4 1 2 2\n'))
  negatives=[]
  for label,width,mode,table,chart in [('reverse_orbit',100000,'none',tab,badchart),('unsupported_width',100001,'none',tab,P/'chart.txt'),('unknown_mode',100000,'bad',tab,P/'chart.txt'),('bad_right_recurrence',100000,'none',badtab,P/'chart.txt')]:
   f=d/(label+'.bin');r=subprocess.run([str(exe),str(table),str(width),'9',str(f),mode,str(layout),str(chart)],capture_output=True,text=True)
   assert r.returncode==2 and 'REFUSED' in r.stderr and not f.exists(),(label,r.returncode,r.stderr)
   negatives.append(dict(label=label,refused=True,reason=r.stderr.strip()))
 result=dict(passed=True,scope='Independent phase conditional oracle regenerates each actual measurement byte; exact state-ID byte equality to frozen rank2; four native negative controls.',actual=tests,negative_controls=negatives,actual_total_measurement_bytes=sum(x['measurement_bytes_verified']for x in tests),actual_total_state_bytes=sum(x['state_id_bytes_verified']for x in tests),seconds=round(time.monotonic()-t,6),oracle_source_sha256=sha(R/'qos100k/audit/tensor10m_audit.py'))
 (P/'independent.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':run()

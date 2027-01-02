"""Replay every exact independent ABI fixture against linked freestanding Rust."""
import json,sys,subprocess,hashlib
from pathlib import Path
src,driver,out=map(Path,sys.argv[1:4])
panel=json.loads(src.read_text())
rows=panel['records']
payload=''.join(' '.join(map(str,[r['case']['kind'],r['case']['train'],len(r['case']['values']),*r['case']['values']]))+'\n' for r in rows)
p=subprocess.run([str(driver.resolve())],input=payload,text=True,capture_output=True,check=True)
lines=p.stdout.splitlines();assert len(lines)==len(rows)
admitted=0
for r,line in zip(rows,lines):
    rc,replay,bad,*fields=map(int,line.split())
    expected=(r['rc'],r['observed'])
    assert (rc,fields)==expected,(r['case']['label'],line,expected)
    good=int(rc==0 and fields[1]==1)
    assert replay==good and bad==0,(r['case']['label'],line)
    admitted+=good
summary={'cases':len(rows),'fields':len(rows)*12,'admitted_replayed':admitted,'mutated_refused':admitted,
 'oracle_panel_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'driver_sha256':hashlib.sha256(driver.read_bytes()).hexdigest()}
out.write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))

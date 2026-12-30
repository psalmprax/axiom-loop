"""Actual pinned reference replay via independent local scalar trace certificates."""
from pathlib import Path
import sys,json
P=Path(__file__).parent
sys.path[:0]=[str(P.parents[1]/'bridge1000/integration'),str(P.parent/'engine')]
import replay_repositories as old
from local_trace import certify,verify_certificate
old.certify=certify;old.verify=verify_certificate
rows={}
for name,run in [('AXIOM-GTC',old.gtc),('SCIENTIA-X',old.scientia),('AXIOM-LOOP',old.loop),('APEDP',old.apedp),('MAG-GRAV',old.mag)]:
 rows[name]=run();print(name,len(rows[name]),'passed')
out={'scope':'previous exact pinned reference and guard tests now use local trace certificates; chart transports use original exact bridge','counts':{k:len(v)for k,v in rows.items()},'total':sum(map(len,rows.values())),'rows':rows}
(P/'repo-trace-replay.json').write_text(json.dumps(out,indent=2)+'\n')

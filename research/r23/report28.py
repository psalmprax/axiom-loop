import json
from statistics import mean
import sys
rows = [json.loads(s) for s in open(sys.argv[1])]
assert len(rows)==48 and len({(r[0],r[1]) for r in rows})==48
for key in ('manila','jakarta','nairobi','all'):
    group = [r for r in rows if key in (r[0],'all')]
    print(key,sum(r[2] for r in group),sum(r[3] for r in group),
          [mean(r[i] for r in group) for i in range(4,10)],
          sum(r[6]<r[4]-1e-12 for r in group),sum(r[6]>r[4]+1e-12 for r in group))

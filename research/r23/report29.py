import json
from statistics import mean
import sys
rows = [json.loads(s) for s in open(sys.argv[1])]
assert len(rows)==36 and len({(r[0],r[1]) for r in rows})==36
for key in ('manila','jakarta','nairobi','all'):
    group = [r for r in rows if key in (r[0],'all')]
    for j in range(3):
        pairs = [r[3][j] for r in group]
        print(key,j,sum(r[2] for r in group),[mean(v) for v in zip(*pairs)],
              [(sum(row[0]-row[k]>1e-12 for row in pairs),sum(row[k]-row[0]>1e-12 for row in pairs)) for k in range(1,len(pairs[0]))])

import sys,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'swarm/consuming'))
from consume_direct import *
f=(Path(__file__).parent/'swarm/geometry/public18.txt').read_text().splitlines();chart=Chart(6,tuple(tuple(map(int,x.split()))+(0,)for x in f[1:-1]),tuple(map(int,f[-1].split())))
chart,o=order(chart,seed=1);print('order',o,flush=True)
st,c,status=synthesize(chart,cap=14,beam=24,max_h=12,limit_s=90,seed=17)
r={'status':status,'counts':c,'order':o,'chart':dict(n=chart.n,gates=chart.gates,outputs=chart.outputs)}
if st:r['state']=dict(vals=st.vals,plan=st.plan,ccx=st.ccx,phase=st.phase,peak=st.peak)
print(status,st and (st.ccx,st.peak,st.phase),flush=True);Path(sys.argv[1]).write_text(json.dumps(r,indent=2))

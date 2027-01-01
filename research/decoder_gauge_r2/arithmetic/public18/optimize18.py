import sys,json,time
from pathlib import Path
from axiom_loop.geometry.affine_chart import Chart
from axiom_loop.geometry.consuming_frontier import optimize,order,objective
f=(Path(__file__).parent/'swarm/geometry/public18.txt').read_text().splitlines();chart=Chart(6,tuple(tuple(map(int,x.split()))+(0,)for x in f[1:-1]),tuple(map(int,f[-1].split())))
chart,stat=order(chart,seed=1);print('ordered',stat,flush=True)
chart,opt=optimize(chart,seed=5518,sweeps=5,random_masks=32);print('optimized',opt,flush=True)
(Path(__file__).parent/'optimized18.json').write_text(json.dumps({'order':stat,'optimization':opt,'chart':dict(n=chart.n,gates=chart.gates,outputs=chart.outputs)},indent=2))

from pathlib import Path
import sys,json,time
P=Path(__file__).parent;R=P.parents[1];G=R/'qos-nexus/repos/axiom-gtc/src';sys.path.insert(0,str(G))
from axiom_gtc.sparse_geometry_qec import distance_certificate
from axiom_gtc.highrate_css64 import highrate_css64
from axiom_gtc.parity_k16_css64 import parity_k16_css64
from axiom_gtc.parity_highrate_css64 import parity_highrate_css64
from axiom_gtc.parity_ten_css64 import parity_ten_css64
from axiom_gtc.parity_twelve_css64 import parity_twelve_css64
from axiom_gtc.parity_wide_css64 import parity_wide_css64
from axiom_gtc.rank_exchange_css64 import rank_exchange_css64
from axiom_gtc.parity_adaptive_css64 import parity_adaptive_css64
from axiom_gtc.external_bicycle_qec import bb_reference
def main():
 rows=[]
 for name,maker in [('highrate',highrate_css64),('k16',parity_k16_css64),('parity',parity_highrate_css64),('ten',parity_ten_css64),('twelve',parity_twelve_css64),('wide',parity_wide_css64),('exchange',rank_exchange_css64),('adaptive',parity_adaptive_css64),('BB72',lambda:bb_reference(72)[0])]:
  c=maker();t=time.monotonic();cx=distance_certificate(c.sx,c.sz,c.n,half=4 if name=='k16'else 3);cz=distance_certificate(c.sz,c.sx,c.n,half=4 if name=='k16'else 3)
  r=dict(name=name,n=c.n,k=c.k,sx=list(c.sx),sz=list(c.sz),lx=list(c.lx),lz=list(c.lz),distance_X=cx,distance_Z=cz)
  rows.append(r);print(name,c.n,c.k,cx['lower']or cx['upper'],cz['lower']or cz['upper'],'sec',time.monotonic()-t,flush=True)
 (P/'gtc-probe.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()

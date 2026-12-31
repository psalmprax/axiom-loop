"""Actual persistent QOS observable job on 100k coherent non-Clifford wires."""
from .benchmark import circuits,transfer,N,rss_kib
from .observables import Service,VERSION
from pathlib import Path
import sys,json,time
def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    _,g=circuits(N);qs=[{'x':[0],'z':[]},{'x':list(range(1,N,3)),'z':[]},{'x':list(range(N)),'z':[]},{'x':[],'z':list(range(N))}]
    req={'version':VERSION,'qubits':N,'gates':[list(x)for x in g],'queries':qs}
    s=Service(out/'qos-observables.sqlite3');j=s.submit('benchmark',req);t=time.perf_counter();r=s.run('benchmark',j);seconds=time.perf_counter()-t
    d=Service(out/'qos-observables.sqlite3').receipt('benchmark',j,replay=True)
    for row,q in zip(r['rows'],qs):assert (row['numerator'],row['denominator_exponent'])==transfer(N,q['x'],q['z'])
    d.update(independent_transfer_matches=True,execution_seconds=seconds,peak_rss_kib=rss_kib())
    (out/'os-observable-receipt.json').write_text(json.dumps(d,indent=2));print(json.dumps(d,indent=2))
if __name__=='__main__':main(sys.argv[1])

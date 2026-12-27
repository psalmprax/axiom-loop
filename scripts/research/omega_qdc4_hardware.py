"""Actual CPU fault propagation benchmark; no GPU/QPU emulation claims."""
import argparse,json,platform,time,statistics,os
from pathlib import Path
import numpy as np
from omega.omega_qdc_fault_execution import extraction,simulate_batch
from apedp_dyn.omega_qdc_fault_execution import scalar,fault_ambiguity

def study(codes):
    rows=[]
    for c in codes['rows']:
        n=c['n']
        for arm in ('baseline','graph'):
            a=c[arm];g=extraction(n,a['checks'],2)
            loc=[(j,q,k) for j,(op,*qs) in enumerate(g) if op!='MEASURE' for q in qs for k in (1,2,3)]
            scalar_rows=[scalar(n,g,*l) for l in loc];arr=np.array(loc);v=simulate_batch(n,g,*arr.T)
            if list(zip(*v))!=scalar_rows:raise ValueError('fault propagation mismatch')
            # Actual CPU timing on identical deterministic faults. Repeat to
            # reduce noisy measurement, include all returned arrays.
            workload=np.tile(arr,(max(1,32768//len(arr)),1));num=len(workload);times=[]
            for _ in range(7):
                t=time.perf_counter_ns();z=simulate_batch(n,g,*workload.T);times.append(time.perf_counter_ns()-t)
            t=time.perf_counter_ns();rr=[scalar(n,g,*l) for l in workload[:1024]];ref=time.perf_counter_ns()-t
            if list(zip(*(x[:1024] for x in z)))!=rr:raise ValueError('batch prefix mismatch')
            row={'n':n,'arm':arm,'gates':g,'fault_locations':len(loc),'exact_fault_rows':scalar_rows,'with_ideal_final_syndrome':fault_ambiguity(n,a['checks'],a['lx'],a['lz'],scalar_rows,True),'observed_only':fault_ambiguity(n,a['checks'],a['lx'],a['lz'],scalar_rows,False),'batch_shots':num,'batch_ns':times,'median_shots_s':num*1e9/statistics.median(times),'scalar_1024_ns':ref}
            print(n,arm,len(loc),row['with_ideal_final_syndrome'],row['observed_only'],round(row['median_shots_s']),flush=True);rows.append(row)
    model=next((x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),platform.processor())
    return {'cpu_model':model,'platform':platform.platform(),'numpy':np.__version__,'logical_qpu_executed':False,'gpu_device_nodes':sorted(str(p) for p in Path('/dev').glob('nvidia*')),'rows':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('codes',type=Path);p.add_argument('out',type=Path);a=p.parse_args();a.out.write_text(json.dumps(study(json.loads(a.codes.read_text())),separators=(',',':'))+'\n')

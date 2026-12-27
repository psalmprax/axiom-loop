"""Fresh bounded QAD-10/11/12/14 followups; no reuse of protected holdouts."""
import argparse,json,time,random,platform
from pathlib import Path
from axiom_loop.research.omega_qdc_angles_r4 import synthesize_rz
from apedp_dyn.omega_qdc_angle import verify_rz
from apedp_dyn.omega_qdc_decode import verify_decoder
from omega_qdc4_rsi import study_one
from omega_qdc4_codes import search,std,graph_pair
from axiom_loop.research.omega_qdc_scalable import discover_code
from omega_qdc4_hardware import study as fault_study
def angles():
    rows=[]
    for a,b in [(1,5),(5,13),(9,29)]:
        r=synthesize_rz(a,b,depths=(8,9,10),external=False)
        s=r['selected'];proof=verify_rz(a,b,s['gates'])
        if proof!=s['certificate']:raise RuntimeError('angle replay')
        rows.append(r);print('angle',a,b,proof['error_upper_ppb'],proof['t_count'],flush=True)
    return rows
def codes():
    # New noise model; charge graph discovery timing explicitly, report
    # unequal overall CPU budgets; do not claim matched total search cost.
    rows=[];ch=[9800,50,10,140]
    for n in (5,6,7):
        t=time.process_time_ns();b,br=search(n,[('standard',std(n))],ch,192,402+n);baseline_ns=time.process_time_ns()-t
        t=time.process_time_ns();c=discover_code(n,seed=81817+n,budget=1024);pool=c['candidates'];random.Random(611+n).shuffle(pool);pool=pool[:12];discovery_ns=time.process_time_ns()-t
        if not pool:raise RuntimeError('no codes')
        t=time.process_time_ns();g,gr=search(n,[(str(i),graph_pair(x)) for i,x in enumerate(pool)],ch,192,301+n);search_ns=time.process_time_ns()-t
        for r in (b,g):
            if verify_decoder(n,r['checks'],r['lx'],r['lz'],ch,exhaustive=True)!=r['certificate']:raise RuntimeError('code replay')
        rows.append({'n':n,'baseline':b,'graph':g,'baseline_attempts':len(br),'graph_attempts':len(gr),'graph_discovery_ns':discovery_ns,'graph_search_ns':search_ns,'baseline_ns':baseline_ns,'graph_trials':c['trials']})
        print('code',n,b['certificate']['failure'],g['certificate']['failure'],flush=True)
    return {'channel_IXZY':ch,'rows':rows}
def rsi():
    # Same preregistration-free family generator, new evaluation seeds.
    rows=[study_one(1600,s) for s in (11971,48219,97411)]
    sums={k:{m:sum(r['arms'][k][m] for r in rows) for m in ('total_cpu_ns','training_cpu_ns','replay_cpu_ns','ccx','ccz','gates','trials')} for k in rows[0]['arms']}
    return {'rows':rows,'totals':sums,'strict_equal_cpu':False}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('panel',choices=['angles','codes','rsi']);p.add_argument('output',type=Path);a=p.parse_args()
    d={'angles':angles,'codes':codes,'rsi':rsi}[a.panel]();a.output.write_text(json.dumps(d,separators=(',',':'))+'\n')

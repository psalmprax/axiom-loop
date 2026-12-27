"""Reproducible nonlinear, mixed trace, full compiler portfolio and angle panels."""
import argparse,json,random,gzip,time
from pathlib import Path
from axiom_loop.research.omega_qdc_r4 import symbolic_compile,replay_symbolic,compile_portfolio,replay_portfolio
from axiom_loop.research.omega_qdc_angles_r4 import synthesize_rz,synthesize_pauli
from apedp_dyn.omega_qdc_trace import mixed_trace_equal
from apedp_dyn.omega_qdc_angle import verify_pauli_rotations
from apedp_dyn.omega_qdc_scalable import inverse
from axiom_gtc.omega_qdc_unitary import native

def make_cases(seed,count):
    rng=random.Random(seed);out=[]
    for j in range(count):
        n=(12,16,24,32,64,96,128)[j%7];k=4+j%4;family=['shared','random','carry'][j%3];polys=[]
        if family=='shared':
            f=sum(1<<q for q in rng.sample(range(n),3))
            bits=[i for i in range(n) if not f>>i&1]
            for i in range(k):
                polys.append([f|sum(1<<q for q in rng.sample(bits,2)) for _ in range(10)]+[1<<rng.randrange(n)])
        elif family=='random':
            for i in range(k):polys.append([sum(1<<q for q in rng.sample(range(n),rng.randint(2,5))) for _ in range(10)])
        else:
            # Carry recurrence c_(i+1)=a_i*b_i XOR (a_i XOR b_i)*c_i.
            # Emit selected carry polynomials directly from mathematical recurrence.
            carry=set();seq=[]
            for i in range(min(n//2,8)):
                a=1<<i;b=1<<(n//2+i);tt={a|b}
                for c in carry:tt^={c|a};tt^={c|b}
                carry=tt;seq.append(sorted(carry))
            polys=[seq[min(i,len(seq)-1)] for i in range(k)]
        p={'schema':'axiom.qdc.symbolic/v1','inputs':n,'outputs':polys,'phase':polys[0][:3]}
        out.append((family,p))
    return out

def symbolic_panel():
    rows=[]
    for i,(fam,p) in enumerate(make_cases(734771,21)):
        r=symbolic_compile(p,seed=i);replay_symbolic(r);b=r['baseline']['certificate'];s=r['selected']['certificate'];print(fam,p['inputs'],b['ccx'],s['ccx'],b['width'],s['width'],flush=True)
        rows.append({'family':fam,'receipt':r,'baseline':b,'selected':s})
    return rows

def trace_panel():
    rows=[]
    # Distinct mixed circuits: local noncommuting blocks permuted across
    # disconnected supports; R3 pullback may also verify some.
    for n in (16,32,64,128,256):
        blocks=[]
        for i in range(0,n-1,2):
            sub=[('H',i),('T',i),('CX',i,i+1),('H',i+1),('T',i+1),('H',i),('CX',i,i+1),('TDG',i+1)]
            blocks.append(sub)
        a=[g for b in blocks for g in b];b=[g for block in blocks[::-1] for g in block]
        p=mixed_trace_equal(n,a,b);rejected=False
        try:mixed_trace_equal(n,a,b+[('T',0)])
        except ValueError:rejected=True
        if not rejected:raise ValueError('mutation accepted')
        print(n,p['trace']['components'][:3],p['trace']['work'],flush=True)
        rows.append({'width':n,'source':a,'candidate':b,'certificate':p,'mutation_rejected':rejected})
    return rows

def portfolio_panel(evidence):
    with gzip.open(evidence,'rt') as f:legacy=json.load(f)
    rows=[]
    for x in legacy['rows']:
        p=x['internal']['problem'];r=compile_portfolio(p);replay_portfolio(r);rows.append({'case':x['case'],'receipt':r,'selected':r['selected']['resources']})
        print(x['case'],r['selected']['engine'],r['selected']['resources']['t'],flush=True)
    return rows

def high_precision_product(rows):
    rotations=[('XXII',1,7),('IYZI',2,9),('ZIIZ',3,11),('XYZI',4,13)]
    blocks=[r['selected']['gates'] for r in rows[:4]]
    p=verify_pauli_rotations(4,rotations,blocks,10000)
    return {'status':'CERTIFIED','qubits':4,'rotations':rotations,'blocks':blocks,'selected':p,'epsilon_ppb':10000}

def angles_panel():
    rows=[]
    for a,b in [(1,7),(2,9),(3,11),(4,13),(5,17),(7,19),(11,23),(17,31)]:
        r=synthesize_rz(a,b,depths=(8,9,10),external=False);print(a,b,r['best_error'],r['selected']['certificate']['t_count'],flush=True);rows.append(r)
    p=synthesize_pauli(4,[('XXII',1,7),('IYZI',2,9),('ZIIZ',3,11),('XYZI',4,13)],depths=(8,9,10),epsilon_ppb=400000)
    print('Pauli',p['status'],p.get('selected',{}).get('error_upper_ppb'),flush=True)
    return {'single':rows,'multi':p,'multi_high_precision':high_precision_product(rows)}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('panel',choices=['symbolic','trace','portfolio','angles']);p.add_argument('out',type=Path);p.add_argument('--evidence',type=Path,default=Path('docs/evidence/qdc-r3-external.json.gz'));a=p.parse_args()
    d=portfolio_panel(a.evidence) if a.panel=='portfolio' else {'symbolic':symbolic_panel,'trace':trace_panel,'angles':angles_panel}[a.panel]()
    a.out.write_text(json.dumps(d,separators=(',',':'))+'\n')

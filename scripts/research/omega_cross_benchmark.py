"""Exact chemistry value-table synthesis and fixed-point inverse-sqrt panel.
Neither numerical approximation nor classical DAG alone qualifies as a
competition circuit. No phase/measurement contract silently discarded.
"""
import sys,json,time,random,math,tempfile
from pathlib import Path
import numpy as np
from scientia_x.omega_shannon_xag import synthesize
from apedp_dyn.omega_xag_certificate import verify
def inverse_panel():
    Q=30;S=1<<Q;bound=2**-24;rows=[]
    for bins,degree in [(8,4),(8,5),(16,3),(16,4),(32,3),(32,4)]:
        centers=1+(np.arange(bins)+.5)/bins
        c=np.rint(centers*S).astype(np.int64)
        cf=np.array([np.rint(((-1)**k)*math.comb(2*k,k)/4**k/np.sqrt(centers)*S).astype(np.int64) for k in range(degree+1)])
        mx=0.;bad=0;worst=0
        for e in range(22):
            a=1<<e;z=min((1<<(e+1))-1,3133452)
            if a>z:break
            x=np.arange(a,z+1,dtype=np.int64);u=x<<(Q-e)
            j=((u-S)*bins)//S
            t=((u-c[j])*S+c[j]//2)//c[j]
            y=cf[-1,j].copy()
            for k in range(degree-1,-1,-1):y=cf[k,j]+((y*t+(S//2))>>Q)
            if e&1:y=(y*round(S/math.sqrt(2))+S//2)>>Q
            err=np.abs(y.astype(np.float64)/S/2**(e//2)*np.sqrt(x)-1)
            k=int(np.argmax(err))
            if err[k]>mx:mx=float(err[k]);worst=int(x[k])
            bad+=int(np.count_nonzero(err>bound))
        # Analytic Taylor tail bound on normalized expansion, with separate
        # allowance needed for fixed-point arithmetic and gate synthesis.
        rho=1/(2*bins+1);tail=rho**(degree+1)/(1-rho)
        rows.append({'bins':bins,'degree':degree,'coefficient_words':bins*(degree+1),'fixed_point_fraction_bits':Q,'all_legal_inputs':3133452,'max_relative_error':mx,'worst_input':worst,'violations':bad,'analytic_unrounded_series_tail_bound':tail,'compiled':False})
    return rows
def chemistry(root):
    import kickmix as km
    sys.path.insert(0,str(root/'r2'))
    from loader_opt_affine import parse
    from collections import defaultdict
    def zero_payload(lines,width):
        N=2048;mask=(1<<N)-1;inputs=[sum(((x>>q)&1)<<x for x in range(N)) for q in range(11)]
        v=inputs+[0]*(width-11);phase=defaultdict(int);bits={};hmr=0
        for l in lines:
            o,q,w=parse(l)
            if o in ("REGISTER","APPEND_TO_REGISTER"):continue
            if o in ("X","CX","CCX","SWAP","HMR") and "if" in w:raise ValueError("conditional data operation")
            if o=="X":v[q[0]]^=mask
            elif o=="CX":v[q[1]]^=v[q[0]]
            elif o=="CCX":v[q[2]]^=v[q[0]]&v[q[1]]
            elif o=="SWAP":v[q[0]],v[q[1]]=v[q[1]],v[q[0]]
            elif o=="HMR":bits[w[2]]=hmr;phase[hmr]^=v[q[0]];hmr+=1;v[q[0]]=0
            elif o in ("Z","CZ","CCZ","NEG"):
                z=mask
                for a in q:z&=v[a]
                phase[bits[w[-1]] if "if" in w else -1]^=z
            else:raise ValueError(l)
        if v[:11]!=inputs or any(v[46:]):raise ValueError("source not restored")
        return v[11:46],{k:z for k,z in phase.items() if z},hmr
    rows=[]
    for p in sorted((root/'r2'/'chem-opt').glob('angle_k_*.kmb')):
        c=km.Circuit.from_file(str(p),format='kmb')
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'source.kmx';c.to_file(str(f),format='kmx')
            tables,phase,hmr=zero_payload(f.read_text().splitlines(),c.num_qubits)
        orders=[list(range(11)),list(reversed(range(11)))]
        for seed in range(6):
            r=random.Random(seed);z=list(range(11));r.shuffle(z);orders.append(z)
        best=min((synthesize(tables,11,o) for o in orders),key=lambda x:x['and_count'])
        cert=verify(11,tables,best)
        rows.append({'file':p.name,'source_toffoli':c.operation_statistics().num_toffoli_like,'source_width':c.num_qubits,'scope':'zero-initialized payload; classical values only; not arbitrary payload equivalence','source_nonzero_phase_components':len(phase),'source_hmr':hmr,'orders':len(orders),'best_order':best['order'],**cert})
    return rows
if __name__=='__main__':
    root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]);t=time.monotonic()
    r={'status':'CROSS_BENCHMARK_RESEARCH_NOT_CIRCUIT_PROMOTION','inverse_sqrt':inverse_panel(),'chemistry':chemistry(root),'seconds':time.monotonic()-t}
    out.write_text(json.dumps(r,indent=2)+'\n');print({k:v if k!='chemistry' else {'files':len(v),'best_and_total':sum(x['and_count'] for x in v),'source_toffoli_total':sum(x['source_toffoli'] for x in v)} for k,v in r.items()})

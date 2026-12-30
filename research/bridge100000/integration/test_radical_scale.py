"""Scaled exact radical statevector replay using direct local bit-index update."""
import json,sys
from pathlib import Path
from radical_bridge import scalar,enc,add,mul,Z,ONE,born
from radical_trace import certify_trace
from test_radical import spec,gate,enc_sym
P=Path(__file__).parent
def direct(n,gs,inp):
    v=[Z]*(1<<n);v[sum(x<<(n-1-i)for i,x in enumerate(inp))]=ONE
    for g in gs:
        _,*qs=g;U=gate(g);tab=[[scalar(enc_sym(U[i,j]))for j in range(U.cols)]for i in range(U.rows)]
        z=[Z]*(1<<n)
        for j,a in enumerate(v):
            if a==Z:continue
            local=sum(((j>>(n-1-q))&1)<<(len(qs)-1-i)for i,q in enumerate(qs))
            for o in range(1<<len(qs)):
                if tab[o][local]==Z:continue
                k=j
                for i,q in enumerate(qs):
                    m=1<<(n-1-q);k=(k|m)if o>>(len(qs)-1-i)&1 else k&~m
                z[k]=add(z[k],mul(tab[o][local],a))
        v=z
    return list(map(enc,v))
def main():
    rows=[]
    for n in (6,7,8):
        g=[]
        for q in range(n):g.extend([('H',q),('T',q)])
        for q in range(n-1):g.extend([('CX',q,q+1),('Z',q)])
        g.extend([('H',n-1),('Tdg',0)])
        inp=tuple(i%2 for i in range(n));s=spec(n,g,inp);c=certify_trace(s);assert c['output']['values']==direct(n,g,inp)
        b=born(c['output']);assert b['total_before_normalization']==['1','0']
        rows.append({'n':n,'gates':len(g),'global_factor_assignments':2**len(s['variables']),'max_local_assignments':c['maximum_local_assignments'],'output_amplitudes':2**n,'local_scalar_ops':c['local_scalar_ops'],'spec':s,'certificate':c,'exact_direct_statevector':True})
        print(n,rows[-1]['global_factor_assignments'],rows[-1]['max_local_assignments'],flush=True)
    (P/'radical-scale-receipt.json').write_text(json.dumps({'cases':len(rows),'rows':rows},indent=2)+'\n')
if __name__=='__main__':main()

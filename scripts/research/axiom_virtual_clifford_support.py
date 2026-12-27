"""Independent stabilizer-derived nonzero probes on frozen Clifford cases.

This is a supplementary deterministic witness, not route tuning or an edit of
the preregistered basis-query panel. Z-only stabilizer constraints determine
an affine support; all nonzero Clifford basis probabilities are uniform.
"""
import argparse,json,time
from pathlib import Path
from apedp_dyn.omega_qdc_scalable import tableau,clifford_zero_amplitude
from axiom_loop.quantum.virtual_portfolio import execute,canonical_prob
from axiom_virtual_portfolio_benchmark import algorithm_cases


def mul(a,b):
    x,z,s=a;y,w,t=b;xp=x^y;zp=z^w
    i=((x&z).bit_count()+(y&w).bit_count()-(xp&zp).bit_count()+2*(z&y).bit_count())%4
    if i%2:raise ValueError('noncommuting stabilizers')
    return xp,zp,s^t^(i//2)


def nonzero_support(n,gates):
    # The independent exact signed tableau gives U Z_i U^dagger; every row
    # stabilizes U|0>. Eliminate X by commuting stabilizer products.
    rows=tableau(n,gates)[n:];piv={};zrows=[]
    for row in rows:
        while row[0]:
            k=row[0].bit_length()-1
            if k not in piv:piv[k]=row;break
            row=mul(row,piv[k])
        if not row[0]:zrows.append(row)
    eq={}
    for _,z,s in zrows:
        while z:
            k=z.bit_length()-1
            if k not in eq:eq[k]=(z,s);break
            old,b=eq[k];z^=old;s^=b
        if not z and s:raise ValueError('inconsistent support')
    if len(eq)+len(piv)!=n:raise ValueError('stabilizer rank')
    x=0
    for k,(z,s) in sorted(eq.items()):x|=(s^((z&x).bit_count()&1))<<k
    for _,z,s in zrows:
        if (z&x).bit_count()&1!=s:raise ValueError('basis violates support')
    return x,len(piv),len(eq)


def run():
    rows=[]
    for c in algorithm_cases():
        if not c['id'].startswith('connected-clifford-'):continue
        p=c['spec'];n=p['n'];g=p['circuit'];x,k,z=nonzero_support(n,g);q={**p,'queries':{'basis_probabilities':[x]}}
        t=time.perf_counter_ns();r=execute(q);elapsed=time.perf_counter_ns()-t
        want=canonical_prob((1,0,0,0),k)
        if r['status']!='EXACT' or r['probabilities']!=[want]:raise ArithmeticError('stabilizer nonzero witness mismatch')
        # Independent exact quadratic path sum checks amplitude phase/power
        # where within its supported budget. No numeric matching is admission.
        try:power,phase=clifford_zero_amplitude(n,g+[('X',i) for i in range(n) if x>>i&1]);assert power==-k;reference={'status':'EXACT_QUADRATIC_PATH_SUM','power':power,'phase':phase}
        except (ValueError,TypeError) as e:reference={'status':'BOUNDED_STOP','reason':str(e)}
        rows.append({'case':c['id'],'n':n,'basis':x,'support_log2':k,'z_constraint_rank':z,'probability':want,'selected_backend':r['backend_counts'],'portfolio_ns':elapsed,'quadratic_reference':reference})
    return {'scope':'supplement algebraically derived nonzero Clifford basis witnesses; frozen benchmark unchanged','rows':rows}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();d=run();a.out.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n');print(d)

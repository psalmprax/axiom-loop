"""Experimental shared arithmetic representation interface.
Original mathematical contracts and independent APEDP receipts bind every
transition. No claim that this finite object implements the absolute shtuka.
"""
from apedp_dyn.omega_adelic_trace import network,verify as verify_trace
from apedp_dyn.omega_qdc_scalable import validate,inverse
from apedp_dyn.omega_adelic_arithmetic import verify_frobenius_multiply,verify_support
from apedp_dyn.omega_field_isotopy_certificate import product
from apedp_dyn.omega_qdc_symbolic import verify_symbolic
from axiom_gtc.omega_adelic import elimination_order,optimize_frobenius_multiply
from axiom_gtc.omega_adelic_support import recover
from axiom_gtc.omega_tower_field import term_xor

def certify_mixed(n,a,b,*,cap=14,work_cap=5_000_000):
    a=validate(n,a);b=validate(n,b);c,h,f=network(n,a+inverse(b))
    if c>4096 or h>1024:raise ValueError('network bounds')
    order=elimination_order(c,[s for s,_ in f])
    return verify_trace(n,a,b,order,cap=cap,work_cap=work_cap)

def compile_frobenius_multiply(polynomial,power):
    r=optimize_frobenius_multiply(polynomial,power);proof=verify_frobenius_multiply(r)
    n=polynomial.bit_length()-1;outputs=[[] for _ in range(n)]
    for i in range(n):
        x=1<<i
        for _ in range(power):x=product(x,x,polynomial)
        for j in range(n):
            z=product(x,1<<j,polynomial)
            for k in range(n):
                if z>>k&1:outputs[k].append((1<<i)|(1<<(n+j)))
    spec={'schema':'axiom.qdc.symbolic/v1','inputs':2*n,'outputs':outputs,'phase':[]}
    def emit(ts):
        g=[]
        for a,b,c in ts:
            g.extend((op,*qs) for op,qs,_,_ in term_xor(a,b,c,list(range(n)),list(range(n,2*n)),list(range(2*n,3*n))))
        return g
    fused=emit(r['fused_terms']);certificate=verify_symbolic(spec,3*n,fused)
    # Strong direct baseline with explicit squaring, multiplication, restore.
    g=[('CX',*x) for x in r['squaring']['poly_fused']]
    baseline=g+emit(r['baseline_terms'])+g[::-1]
    bp=verify_symbolic(spec,3*n,baseline)
    if certificate['cx']!=r['fused_cnot'] or bp['cx']!=r['baseline_cnot']:raise ValueError('gate count mismatch')
    return {'schema':'axiom.q.adelic.frobenius/v1','problem':spec,'arithmetic':r,'basis_certificate':proof,'gates':fused,'certificate':certificate,'baseline':baseline,'baseline_certificate':bp}

def recover_support(p,s,t):
    result=recover(p,s,t);return {'schema':'axiom.q.adelic.support/v1','polynomial':p,'syndrome':list(s),'t':t,'result':result,'certificate':verify_support(p,s,t,result)}

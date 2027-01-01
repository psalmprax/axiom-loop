"""Independent numerical dense gate application, not Pauli rules."""
import numpy as np,random
def dense(n,gates):
    a=np.zeros(1<<n,complex);a[0]=1
    H=np.array([[1.,1.],[1.,-1.]])/np.sqrt(2)
    single={"H":H,"T":np.diag([1,np.exp(1j*np.pi/4)]),"TDG":np.diag([1,np.exp(-1j*np.pi/4)]),
            "X":np.array([[0,1],[1,0]]),"Y":np.array([[0,-1j],[1j,0]]),"Z":np.diag([1,-1]),"S":np.diag([1,1j]),"SDG":np.diag([1,-1j])}
    for op,*q in gates:
        out=np.zeros_like(a)
        for i,v in enumerate(a):
            if op in single:
                for t in (0,1):out[(i&~(1<<q[0]))|(t<<q[0])]+=single[op][t,i>>q[0]&1]*v
            elif op in ("CX","CNOT","CCX"):
                out[i^(1<<q[-1]) if all(i>>j&1 for j in q[:-1]) else i]+=v
            elif op in ("CZ","CCZ"):out[i]+=(-v if all(i>>j&1 for j in q) else v)
            elif op=="SWAP":out[i^((1<<q[0])|(1<<q[1])) if (i>>q[0]^i>>q[1])&1 else i]+=v
            else:raise ValueError(op)
        a=out
    return a
def expect(a,x,z):
    p=(x&z).bit_count()&3
    return sum(a[i^x].conjugate()*(1j)**((p+2*((z&i).bit_count()&1))&3)*v for i,v in enumerate(a))
def random_check():
    from heisenberg import evaluate_one,ARITY,preflight
    from axiom_gtc.exact_frame_simulator import ExactFrameSimulator
    rng=random.Random(995202);checks=0;worst=0.
    for n in (3,4,5):
        for i in range(24):
            gates=[(g,*rng.sample(range(n),ARITY[g]))for g in [rng.choice(list(ARITY))for _ in range(21)]]
            a=dense(n,gates);s=ExactFrameSimulator(n).run(gates)
            for _ in range(12):
                x,z=rng.randrange(1<<n),rng.randrange(1<<n)
                b,r=evaluate_one(n,gates,(x,z));assert b==s.pauli_expectation(x,z)
                assert r["nonlinear_expansions"]<=preflight(n,gates,[(x,z)])
                delta=abs(complex(b)-expect(a,x,z));worst=max(worst,delta);checks+=1
                assert delta<1e-12
    return {"random_dense_pauli_checks":checks,"maximum_absolute_difference":format(worst,'.17g')}

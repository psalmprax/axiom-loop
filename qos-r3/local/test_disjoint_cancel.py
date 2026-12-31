import random
from disjoint_cancel import reduce

def execute(gates,n,x):
    for op,*w in gates:
        if op=="SWAP":
            if ((x>>w[0])^(x>>w[1]))&1:x^=(1<<w[0])|(1<<w[1])
        elif op in {"CX","CCX","X"}:
            if all(x>>q&1 for q in w[:-1]):x^=1<<w[-1]
        else: raise ValueError(op)
    return x

def test_random_exact():
    rng=random.Random(92173)
    for n in range(3,9):
        for _ in range(32):
            g=[]
            for j in range(35):
                op,m=rng.choice([("X",1),("CX",2),("CCX",3),("SWAP",2)])
                g.append([op,*rng.sample(range(n),m)])
                if j%7==0:g.extend([g[-1].copy()])
            c={"version":"qos.circuit.v1","qubits":n,"gates":g,"measure":list(range(n))}
            q=reduce(c)["circuit"]
            assert len(q["gates"])<=len(g) and q["measure"]==c["measure"]
            assert all(execute(g,n,x)==execute(q["gates"],n,x) for x in range(1<<n))
def test_interleaving_and_alias():
    c={"version":"qos.circuit.v1","qubits":7,"gates":[["CCX",0,1,2],["CX",4,5],["CCX",1,0,2],["SWAP",3,6],["CX",4,5],["SWAP",6,3]],"measure":[6,0]}
    assert reduce(c)["circuit"]["gates"]==[]
    c["gates"]=[["CCX",0,1,2],["CX",2,3],["CCX",0,1,2]]
    assert reduce(c)["circuit"]["gates"]==c["gates"]
def test_nonclassical_barriers_not_removed():
    c={"version":"qos.circuit.v1","qubits":3,"gates":[["X",0],["H",0],["X",0],["H",1],["H",1]],"measure":[0,1]}
    assert reduce(c)["circuit"]["gates"]==c["gates"]

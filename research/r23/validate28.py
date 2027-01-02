from math import exp
import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_aer.noise import depolarizing_error, amplitude_damping_error
from replay28 import cases,devices
from timed import failure_batch, schedule, validate

for invalid in ((0,0,0),(1,float('nan'),0),(1,0,1.1)):
    try:
        validate([invalid]*2)
    except ValueError:
        continue
    raise AssertionError(invalid)

# Qubit 2 idles for a single gate. Its survival is exp(-duration/T1).
entry = ((0,1,2),((0,1),))
params = [(1.,0.,0.)]*3
cal = {(0,1):(0.,1000.)}
assert abs(failure_batch(params,cal,entry,[4])[0]-(1-exp(-1)))<1e-12
assert failure_batch(params,cal,entry,[4],local_io=True)[0]==0
edges = {(0,1):(0.,10.),(2,3):(0.,20.),(1,2):(0.,30.)}
for late in (False,True):
    events,span = schedule(4,list(edges),edges,late,True)
    assert span==50 and sum(t for op,i,t in events if op=='idle')==(0 if late else 10)

sim = AerSimulator(method='density_matrix',max_parallel_threads=1)
for index,(name,params,cal) in enumerate(devices()):
    n = len(params)
    source,words,old,new,late,sync,sync_late = next(cases(index,params,cal))
    for item,flag,local in [(old,False,False),(old,False,True),(new,late,True),(new,not late,True),(sync,sync_late,False)]:
        layout,gates = item
        word = words[0]
        expected = word
        for a,b in source:
            expected ^= ((expected>>a)&1)<<b
        q = QuantumCircuit(n)
        for i,j in enumerate(layout):
            if word>>i&1:
                q.x(j)
        for op,a,b in schedule(n,gates,cal,flag,local)[0]:
            if op=='idle':
                q.append(amplitude_damping_error(1-exp(-b/(1000*params[a][0]))).to_instruction(),[a])
            else:
                q.cx(a,b)
                q.append(depolarizing_error(4*cal[a,b][0]/3,2).to_instruction(),[a,b])
        q.save_probabilities()
        p = sim.run(q,shots=1).result().data(0)['probabilities']
        # Probability of the desired logical outcome given each physical string.
        success = 0.
        for x,mass in enumerate(p):
            for i,j in enumerate(layout):
                _,p10,p01 = params[j]
                one = 1-p01 if x>>j&1 else p10
                mass *= one if expected>>i&1 else 1-one
            success += mass
        diff = abs(1-success-failure_batch(params,cal,item,[word],flag,local)[0])
        print(name,flag,local,diff)
        assert diff<1e-10

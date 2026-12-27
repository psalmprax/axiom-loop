import copy
import pytest
from axiom_loop.research.omega_qdc import compile_architecture,export_architecture
from axiom_loop.research.omega_qdc_r4 import replay_symbolic,replay_portfolio

def test_symbolic_dispatch_and_receipt():
    p={'schema':'axiom.qdc.symbolic/v1','inputs':12,'outputs':[[15,23,39,71],[15,23,39,71]],'phase':[3]}
    r=compile_architecture(p);assert r['selected']['certificate']['ccx']<r['baseline']['certificate']['ccx']
    assert replay_symbolic(r) and 'OPENQASM 3.0' in export_architecture(r)
    q=copy.deepcopy(r);q['selected']['gates']=q['selected']['gates'][:-1]
    with pytest.raises(ValueError):replay_symbolic(q)
def test_portfolio_dispatch_no_optional_dependency():
    p={'schema':'axiom.qdc.scalable/v1','mode':'source','qubits':16,'gates':[['H',0],['H',0],['T',1],['CX',1,2]]}
    r=compile_architecture(p,portfolio=True,engines=('internal',))
    assert replay_portfolio(r) and 'OPENQASM 3.0' in export_architecture(r)
    q=copy.deepcopy(r);q['selected']['resources']['t']+=1
    with pytest.raises(ValueError):replay_portfolio(q)

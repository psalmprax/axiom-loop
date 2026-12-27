import copy,json
import pytest
from axiom_loop.research.omega_qdc import compile_architecture,export_architecture
from axiom_loop.research.omega_qdc_scalable import replay,discover_code,hardware_plan

def spec(m,**kw):return {'schema':'axiom.qdc.scalable/v1','mode':m,**kw}
def test_problem_first_wide_and_mixed_full_coverage():
    p=spec('affine_phase',qubits=16,rows=[1<<i for i in range(16)],offset=0,phases=[[i,1] for i in range(1,16)],global_phase=0)
    r=compile_architecture(p);assert r['selected']['resources']['t']==0<r['baseline']['resources']['t']==15;assert replay(json.loads(json.dumps(r)))
    assert export_architecture(r).startswith('OPENQASM 3.0')
    g=[('H',0),('H',1),('CX',0,1),('H',0),('H',1),('T',2),('TDG',2)]
    r=compile_architecture(spec('source',qubits=32,gates=g));assert r['selected']['resources']['gates']==1;assert replay(r)
    bad=copy.deepcopy(r);bad['selected']['segments']=[]
    with pytest.raises(ValueError):replay(bad)

def test_measurement_hardware_capability_and_code():
    p=spec('instrument',data=2,width=3,gates=[('CCX',0,1,2),('HMR',2,9),('IF',9,'CZ',0,1)],random_capability=True)
    r=compile_architecture(p);assert r['selected']['width']==2 and replay(r)
    r=compile_architecture({**p,'random_capability':False});assert r['selected']['width']==3 and replay(r)
    c=discover_code(5,seed=182,budget=1500);assert c['selected']['certificate']['distance']==3

def test_angle_tolerance_fails_closed():
    r=compile_architecture(spec('rz',numerator=1,denominator=7,epsilon_ppb=100000000),angle_depth=5);assert r['status']=='CERTIFIED' and replay(r)
    r=compile_architecture(spec('rz',numerator=1,denominator=7,epsilon_ppb=1),angle_depth=3);assert r['status']=='NO_CERTIFIED_FEASIBLE_CIRCUIT'

def test_depth_cap_and_hardware_codesign():
    from axiom_loop.research.omega_qdc_scalable import co_design
    p=spec('affine_phase',qubits=8,rows=[1<<i for i in range(8)],offset=0,phases=[[i,1] for i in range(1,16)],global_phase=0)
    r=compile_architecture(p,bounds={'t':0,'depth':0});assert replay(r)
    p={'edges':[(0,1)],'durations':{'T':3,'CX':2},'factories':1,'factory_period':4,'factory_location_cost':20,'factory_patches':10,'physical_error_ppm':1000,'threshold_ppm':10000,'risk_ppb':100000,'max_distance':31}
    r=co_design(2,[('T',0),('T',1),('CX',0,1)],[p,{**p,'factories':2}]);assert r['selected']
    assert co_design(2,[('T',0)], [p],max_physical_qubits=1)['status']=='NO_MODEL_FEASIBLE_PROFILE'

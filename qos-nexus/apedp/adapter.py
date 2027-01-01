"""APEDP exact reversible-region verification of actual QOS artifact pairs.

No QOS optimizer, ANF checker, proof cache or numerical simulator imported.
The bridge constructs and independently validates disjoint support projection,
then delegates exact local phase-and-value equality to the pinned APEDP API.
"""
import argparse,collections,gzip,hashlib,importlib,json,sys,subprocess,time
from pathlib import Path
P=Path(__file__).resolve().parent
REPO=P.parent/'repos/science'
ROOT=P.parents[1]
COMMIT='c21bfb37d480104425bac447fd7571a894779f3b'
PINS={'apedp_dyn/__init__.py':'2df3df26c50344a5dd394cfc9ce1a149bb9978be2fa942f8d27446a045d84582',
'apedp_dyn/_lazy.py':'35dc1abdb15de31e46f5799cdcb926721f2e797f8e39be937d667b79ba903b49',
'apedp_dyn/axiom_ir_certificate.py':'eeeb66c59a98e1e72046d76637a3b2ebed5c74d1117377ce85edf2169ba2e992',
'apedp_dyn/omega_field_isotopy_certificate.py':'d0e9c2798d0007e37780ab388ac2697fda5ffdc96daba594010280c78d8bafc8'}
ARITY={'X':1,'CX':2,'CCX':3,'SWAP':2,'Z':1,'CZ':2,'CCZ':3}
class Refusal(ValueError):pass
def require(x,msg):
    if not x:raise Refusal(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def load(path):
    path=Path(path);open_=gzip.open if path.suffix=='.gz'else open
    def pairs(xs):
        d={}
        for k,v in xs:require(k not in d,'duplicate JSON field');d[k]=v
        return d
    with open_(path,'rt')as f:return json.load(f,object_pairs_hook=pairs,parse_constant=lambda a:(_ for _ in()).throw(Refusal('nonfinite number')))
def pinned_verifier():
    require(subprocess.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()==COMMIT,'APEDP commit mismatch')
    for f,h in PINS.items():
        path=REPO/f;require(path.is_file()and not path.is_symlink()and hashlib.sha256(path.read_bytes()).hexdigest()==h,'APEDP pinned source mismatch '+f)
    if str(REPO)not in sys.path:sys.path.insert(0,str(REPO))
    mod=importlib.import_module('apedp_dyn.axiom_ir_certificate')
    require(Path(mod.__file__).resolve()==(REPO/'apedp_dyn/axiom_ir_certificate.py').resolve(),'APEDP import provenance mismatch')
    return mod.verify_rev
def validate(c):
    require(type(c)is dict and set(c)=={'version','qubits','gates','measure'}and c['version']=='qos.circuit.v1','unsupported QOS schema')
    n=c['qubits'];g=c['gates'];m=c['measure']
    require(type(n)is int and 1<=n<=100000 and type(g)is list and len(g)<=3000000,'width/gate bound')
    require(type(m)is list and all(type(q)is int and 0<=q<n for q in m)and len(set(m))==len(m),'measurement order')
    for x in g:
        require(type(x)is list and bool(x)and type(x[0])is str and x[0]in ARITY and len(x)==ARITY[x[0]]+1,'unsupported gate (no H, measurement/reset, opaque or approximation)')
        require(all(type(q)is int and 0<=q<n for q in x[1:])and len(set(x[1:]))==len(x)-1,'invalid/aliased operand')
    return c
def metric(c):return dict(gates=len(c['gates']),toffoli_like=sum(g[0]in('CCX','CCZ')for g in c['gates']))
def groups(a,b):
    # Independent union support graph: explicit adjacency BFS (not QOS DSU).
    n=a['qubits'];adj=[set()for _ in range(n)]
    for c in (a,b):
        for _,*ws in c['gates']:
            p=ws[0]
            for q in ws[1:]:adj[p].add(q);adj[q].add(p)
    owner=[-1]*n;components=[]
    for q in range(n):
        if owner[q]!=-1:continue
        k=len(components);todo=[q];owner[q]=k;wires=[]
        while todo:
            u=todo.pop();wires.append(u)
            for v in adj[u]:
                if owner[v]<0:owner[v]=k;todo.append(v)
        components.append([sorted(wires),[],[]])
    for i,c in enumerate((a,b),1):
        for g in c['gates']:
            k=owner[g[1]]
            require(all(owner[q]==k for q in g[1:]),'cross-component gate')
            components[k][i].append(g)
    require(sum(len(x[1])for x in components)==len(a['gates'])and sum(len(x[2])for x in components)==len(b['gates']),'gate ownership mismatch')
    require(sum(len(x[0])for x in components)==n,'wire coverage mismatch')
    return components
def localize(wires,gates):
    idx={q:i for i,q in enumerate(wires)}
    return [[g[0],*[idx[q]for q in g[1:]]]for g in gates]
def run_rev(verifier,wires,a,b):
    left=localize(wires,a);right=localize(wires,b);n=len(wires)
    require(1<=n<=128,'APEDP width bound')
    pay=dict(schema='axiom.rev.region/v1',interface_width=n,scratch_slots=0,reference=left,gates=right,resources=dict(width=n,scratch=0,peak_live_scratch=0,ccx=sum(g[0]=='CCX'for g in right),cx=sum(g[0]=='CX'for g in right)))
    actual=verifier(pay)
    require(actual['status']=='EXACT_REV_REGION_UNITARY_AND_LIFETIMES'and actual['payload_sha256']==digest(pay),'independent APEDP checker result mismatch')
    require(sum(actual['resources']['gate_counts'].values())==len(b),'APEDP gate coverage mismatch')
    return dict(local_width=n,reference_gate_count=len(a),candidate_gate_count=len(b),proof_payload_sha256=actual['payload_sha256'],status=actual['status'])
def persistent_controls(wires,a,b):
    # Over-width specialization only on an unchanged control that never
    # appears in phase gates or target positions. Restrict on both value
    # branches, no assumption of fixed control for the original circuit.
    options=set(wires)
    for op,*q in a+b:
        if op in ('CX','CCX'):options.discard(q[-1])
        elif op=='X':options.discard(q[0])
        else:options.difference_update(q)
    return sorted(options)
def specialize(gates,w,value):
    out=[]
    for g in gates:
        if w not in g[1:]:out.append(g);continue
        require(g[0]in('CX','CCX')and w in g[1:-1],'unsupported specialization')
        if value:
            q=[x for x in g[1:]if x!=w];out.append(['X'if g[0]=='CX'else'CX',*q])
    return out
def certify(source,candidate,*,source_sha,candidate_sha):
    t=time.monotonic();verifier=pinned_verifier();validate(source);validate(candidate)
    require(type(source_sha)is str and digest(source)==source_sha and type(candidate_sha)is str and digest(candidate)==candidate_sha,'canonical artifact hash mismatch')
    require(source['qubits']==candidate['qubits']and source['measure']==candidate['measure'],'width/measurement changed')
    rows=[];phase_calls=0
    comps=groups(source,candidate)
    for w,a,b in comps:
        if len(w)<=128:
            calls=[run_rev(verifier,w,a,b)];splits=[]
        else:
            require(len(w)==129,'APEDP over-width component unsupported')
            controls=persistent_controls(w,a,b);require(bool(controls),'no sound persistent-control width decomposition')
            v=controls[0];ws=[q for q in w if q!=v]
            calls=[run_rev(verifier,ws,specialize(a,v,x),specialize(b,v,x))for x in(0,1)]
            splits=[dict(wire=v,values=[0,1],unchanged_control=True)]
        phase_calls+=len(calls)
        rows.append(dict(wires_sha256=digest(w),min_wire=w[0],width=len(w),source_gates=len(a),candidate_gates=len(b),source_projection_sha256=digest(a),candidate_projection_sha256=digest(b),control_branch_decomposition=splits,verifier_calls=calls))
    return dict(passed=True,schema='qos.nexus.apedp.rev.v1',apedp_commit=COMMIT,apedp_source_pins=PINS,source_sha256=source_sha,candidate_sha256=candidate_sha,source_metric=metric(source),candidate_metric=metric(candidate),width=source['qubits'],measure_sha256=digest(source['measure']),support_components=len(rows),applied_apedp_calls=phase_calls,maximum_component_width=max(r['width']for r in rows),components_split_on_persistent_control=sum(bool(r['control_branch_decomposition'])for r in rows),wire_coverage=sum(r['width']for r in rows),verified_source_gate_coverage=sum(r['source_gates']for r in rows),verified_candidate_gate_coverage=sum(r['candidate_gates']for r in rows),rows=rows,elapsed_ms=round((time.monotonic()-t)*1000),scope='exact arbitrary computational basis values and +/-1 phases, hence coherent/entangled inputs; APEDP local verification; disjoint support composition only; no H/measurement/reset, approximations or universal minimum')
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--candidate',required=True,type=Path);p.add_argument('--source-sha',required=True);p.add_argument('--candidate-sha',required=True);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    r=certify(load(a.source),load(a.candidate),source_sha=a.source_sha,candidate_sha=a.candidate_sha)
    a.out.write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items()if k!='rows'}))
if __name__=='__main__':main()

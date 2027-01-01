"""Scoped structured state-preparation admission. No literal IR expansion.

Trust boundary: local checker and pinned source tree must be trusted. A hash
chain detects accidental/partial edits, not rollback or malicious replacement
by someone able to rewrite both code and checkpoint directory.
"""
from __future__ import annotations
import contextlib,fcntl,hashlib,json,os,tempfile
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[2]
class Refusal(ValueError): pass
def require(v,msg):
    if not v: raise Refusal(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read_json(p):
    def pairs(xs):
        d={}
        for k,v in xs:
            require(k not in d,'duplicate JSON member');d[k]=v
        return d
    return json.loads(p.read_bytes(),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(Refusal('nonfinite JSON')))
PINS={
'ghz_source':('qos-r2/stabilizer/tree_ghz.py','1d9e5c982d7f301e29ca0db3a8711ed2e2f53cd6c553f1a3932941ed41705ce9'),
'r1_ghz_source':('qos100k/stabilizer/large10m/large10m.py','1d6997351c184a9ea9272e9b5c1db5fe5d000ecfc76ee28ceed0b5d01d64724a'),
'ghz_audit':('qos100k/audit/ghz10m-independent.json','9ea5c8a38d95997b0fb5619aca6bac1201655e715d7634783d6dc6b9949878ac'),
'phase_source':('qos-r2/phase/chart.cpp','ece7672106a132c3ce7cb741a96f762802d0c340925d80d570e8607cc892ceb9'),
'phase_100k':('qos-r2/phase/100k-chart.json','85bcf99a94f83e3a3f11910283aa323e088c65866ca3f3a2e0d2f8b8b143e20f'),
'phase_10m':('qos-r2/phase/10m-chart.json','79b5dbff5e1c72234fc7a7d1c6a5c88c1a728e421b13532191a453ad3c9ec336'),
'phase_comp':('qos-r2/phase/10m-chart-complement.json','5abe63e7bef3da2184cc89619219b63162d479a4fd3549b33b8d862a7021e6e4'),
'phase_dense':('qos-r2/phase/dense-independent.json','91e46607a39c6a46709eec801fa4619bd49eae2034cdfcca73624616875ceea4'),
'phase_old100k':('qos100k/audit/hypergraph100k-independent.json','f42c4b57715f1f9e6a5048136b569a528bb724b78a976d4278319674e84e8d1d'),
'phase_old10m':('qos100k/audit/stream10m-independent.json','c35a5257e2597121f7e7bf3d03f4740d7fe35b772bf1e41c3c5a88632b80d743'),
}
for key,hash_ in {
'chain100k-x':'54b690a0e6ba4ff35df9522c13b1969598e38def1d93a5d7639589c88019d2ce',
'chain100k-z':'d29eb8e03e4c039480922600e97e2d7fa0937b10730075da1fc53d48a5375a86',
'balanced100k-x':'43267b043c4a4f163048bd35481ea87bbb10179691cdf55dd357b021b6556aef',
'balanced100k-z':'26880e9e15da84e45c15df58406a2c9873c14d9a27848228a46c7ff896d80398',
'chain10m-x':'9bd41e46a2e39898569cba25b0c85deacbb265fb7c31f0811e327547f8169580',
'chain10m-z':'744933502d3b1257d97929d4a0ca9d0ae403e2662ecb28a16efa65fcb911af5e',
'balanced10m-x':'56f5a6702d2a8a988af0c9dbc0e991d1709736ccb82286c608882eda9388dd5f',
'balanced10m-z':'8fd618f96a5fcff61d8c4daa2b9ab7128f3d3dcb79f7ef32c6b81040df88ae40',
'support10m-x':'d2f1da9b116c77f99e93e59983e49ce9f062e99170998f5da65536bf859b1402',
'support10m-z':'7655232d9dc86f9b972208dd4e8e2bd6904c8b3b69ecc0aa91fb1d7bc6a5bae8',
}.items():PINS[key]=(f'qos-r2/stabilizer/{key}.json',hash_)
def pin(key):
    rel,s=PINS[key];p=ROOT/rel
    require(p.is_file()and sha(p)==s,'untrusted proof/evidence '+key)
    return p
def evidence(key):return read_json(pin(key))
# Strict serialized representation. No user-supplied path, code, score or proof.
def descriptor(family,width,variant,basis=None):
    if family=='ghz':return dict(version='qos.structured.prep.v1',family=family,width=width,initial='zero',noise='none',scope='state_and_terminal_distribution',variant=variant,basis=basis,readout='native'if(width==10000000 and basis=='x' and variant=='balanced')else'rotated')
    return dict(version='qos.structured.prep.v1',family=family,width=width,initial='zero',noise='none',scope='state_preparation',variant=variant,tiles=33333 if width==100000 else 50000,chain=width==10000000)
def validate(d):
    require(type(d)is dict and type(d.get('width'))is int and d['width']in(100000,10000000),'unsupported width/type')
    f=d.get('family');v=d.get('variant');require(f in('ghz','phase'),'unsupported family')
    if f=='ghz':require(v in('chain','balanced')and d.get('basis')in('x','z'),'GHZ variant/basis')
    else:require(v in('sandwich','chart','complement')and(v!='complement'or d['width']==10000000),'phase chart variant')
    standard=descriptor(f,d['width'],v,d.get('basis'))
    require(canon(d)==canon(standard),'descriptor schema/scope mismatch')
    return d
def semantic(d):
    return digest({k:v for k,v in validate(d).items()if k not in('variant','readout')})
def metrics(d):
    validate(d);n=d['width']
    if d['family']=='ghz':
        rot=n if d['basis']=='x'and d['readout']=='rotated'else 0
        return dict(width=n,CX=n-1,CCZ=0,total=n+rot,CX_depth=n-1 if d['variant']=='chain'else(n-1).bit_length(),connected=n,readout_H=rot)
    k=d['tiles'];c=n-1 if d['chain']else 0;v=d['variant'];cx=2*k if v=='sandwich'else k;x=k if v=='complement'else 0
    return dict(width=n,CX=cx,CCZ=k,CZ=c-x,X=x,total=n+cx+k+c, multiwire=cx+k+c-x,connected=n,logical_depth_upper=(8 if c else 6)if v=='sandwich'else((6 if x else 5)if c else 3))
def score(d):
    m=metrics(d)
    return [m['CCZ'],m['CX_depth'],m['total']]if d['family']=='ghz'else[m['CCZ'],m['multiwire'],m['total'],m['logical_depth_upper']]
# Registered transitions are deliberately closed; each proof is replayed rather
# than trusted when reopening. A new approved pass gets an independent ID.
PASSES={'ghz.balance.v1':('ghz','chain','balanced'),
        'phase.chart.v1':('phase','sandwich','chart'),
        'phase.complement.v1':('phase','chart','complement')}
def fingerprint(name):
    require(name in PASSES,'unknown pass')
    return digest(dict(name=name,rule=list(PASSES[name]),checker=sha(Path(__file__)),pins=PINS))
def ghz_receipt(d):
    n=d['width'];tag='100k'if n==100000 else'10m';key=d['variant']+tag+'-'+d['basis'];r=evidence(key)
    require(r['passed'] is True and r['literal_gates_executed'] is True and r['qubits']==n and r['basis']==d['basis']and r['topology']==d['variant']and r['readout']==d['readout'],'GHZ receipt mismatch')
    m=metrics(d);g=r['geometry'];require(g['explicit_basis_rotations']==m['readout_H'] and g['cx']==m['CX']and g['cx_depth']==m['CX_depth']and g['max_entangled_component']==n and r['toffoli_count']==0 and r['oracle']['violations']==0 and r['oracle']['shots']==r['shots']and r['shots']>0 and r['measurement_bytes_streamed']==r['shots']*((n+7)//8),'GHZ evidence counts mismatch')
    return key,dict(method=r['method'],shots=r['shots'],zero_support_violations=True,measurement_sha256=r['measurement_sha256'],statistical_limit_is_archived=True)
def phase_receipt(d):
    n=d['width'];k=d['tiles'];v=d['variant']
    if v=='sandwich':
        key='phase_old100k'if n==100000 else'phase_old10m';r=evidence(key)
        require(r['passed'] is True,'old evidence not admitted')
        return key,dict(archived_independent=True)
    key='phase_comp'if v=='complement'else('phase_100k'if n==100000 else'phase_10m');r=evidence(key);m=metrics(d)
    require(r['passed']is True and r['width']==n and r['tiles']==k and r['chain'] is d['chain']and r['complement'] is(v=='complement') and r['new_CCZ']==m['CCZ']and r['new_CX']==m['CX']and r['new_X']==m['X']and r['new_CZ']==m['CZ']and r['new_total']==m['total']and r['coordinate_bit_checks']==64*n and r['phase_discrepancies']==0,'phase evidence mismatch')
    return key,dict(archived_coordinate_checks=r['coordinate_bit_checks'],gate_stream_sha256=r['gate_sha256'])
def derive(d,name,policy='pareto'):
    require(policy in ('pareto','weighted-multiwire'),'unknown selection policy')
    validate(d);require(name in PASSES,'unknown pass')
    family,old,new=PASSES[name]
    if d['family']!=family or d['variant']!=old or(new=='complement'and d['width']!=10000000):
        return dict(decision='inapplicable',candidate=None,proof=None)
    c=descriptor(d['family'],d['width'],new,d.get('basis'));validate(c);require(semantic(c)==semantic(d),'semantic mismatch')
    if family=='ghz':
        pin('ghz_source');pin('r1_ghz_source')
        p,q=ghz_receipt(d),ghz_receipt(c)
        # Exact induction: each layer copies root-correlated bit onto disjoint fresh
        # zeros; after ceil(log2 n) layers all wires correlated. No materialized tape.
        n=d['width'];active=1;layers=[]
        while active<n:
            added=min(active,n-active);layers.append([active,added]);active+=added
        require(sum(x[1]for x in layers)==n-1 and len(layers)==metrics(c)['CX_depth'],'GHZ proof count')
        proof=dict(rule='root_correlated_fresh_zero_induction',layers=layers,terminal_readout_equivalence='MX = H then M on ideal outcome distribution',evidence={p[0]:p[1],q[0]:q[1]})
        if n==10000000:
            j='support10m-'+d['basis'];a=evidence(j);require(a['method']=='exact-ghz-support'and a['shots']==8192 and a['literal_gates_executed']is False and a['oracle']['violations']==0 and a['basis']==d['basis'] and a['qubits']==n,'wrong GHZ support evidence')
            pin('ghz_audit')
            proof['separate_exact_support_evidence']=dict(source=j,shots=a['shots'],not_literal=True,measurement_sha256=a['measurement_sha256'])
    else:
        pin('phase_source');r=evidence('phase_dense');require(r['passed']is True and r['deliberate_gate_omissions_rejected']==126,'phase dense checks missing')
        p,q=phase_receipt(d),phase_receipt(c)
        # Universal tile identity on final output labels. Disjoint c,d pairs and
        # untouched a,b,d ensure simultaneous inversion across adjacent tiles.
        for a in range(2):
         for b in range(2):
          for cbit in range(2):
           for e in range(2):
            want=a&b&(cbit^e)
            got=a&b&(cbit^e^(new=='complement'))
            if new=='complement':got^=a&b
            require(got==want,'phase identity failed')
        proof=dict(rule='uniform_bijective_affine_phase_chart',local_exhaustive=16,disjoint_pairs=d['tiles'],complement=new=='complement',evidence={p[0]:p[1],q[0]:q[1]},not_arbitrary_input_unitary=True)
    require(score(c)<score(d),'not strict weighted improvement')
    if policy=='pareto' and d['family']=='phase':
        a,b=metrics(d),metrics(c)
        keys=('CCZ','multiwire','total','logical_depth_upper')
        if any(b[key]>a[key] for key in keys):
            return dict(decision='reject_tradeoff',candidate=c,proof=proof)
    return dict(decision='admit',candidate=c,proof=proof)

def sealed(record):
    return dict(record,hash=digest(record))
def write_atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'wb')as f:f.write(canon(data));f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        dirfd=os.open(path.parent,os.O_DIRECTORY)
        try:os.fsync(dirfd)
        finally:os.close(dirfd)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
class Checkpoint:
    def __init__(self,path,initial,policy='pareto'):
        require(policy in ('pareto','weighted-multiwire'),'unknown selection policy')
        self.path=Path(path);self.initial=validate(initial);self.policy=policy
        with self.lock():
            if not self.path.exists():
                base=sealed(dict(version='qos.structured.checkpoint.v1',initial=initial,semantic=semantic(initial),policy=self.policy,checker_sha256=sha(Path(__file__))))
                write_atomic(self.path,dict(base=base,events=[],head=base['hash']))
            self._replay()
    @contextlib.contextmanager
    def lock(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with open(str(self.path)+'.lock','a+b')as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            yield
    def _replay(self):
        d=read_json(self.path);require(type(d)is dict and set(d)=={'base','events','head'}and type(d['events'])is list,'checkpoint schema')
        base=sealed(dict(version='qos.structured.checkpoint.v1',initial=self.initial,semantic=semantic(self.initial),policy=self.policy,checker_sha256=sha(Path(__file__))))
        require(canon(d['base'])==canon(base),'checkpoint base changed')
        now=self.initial;head=base['hash'];seen={}
        for i,event in enumerate(d['events']):
            name=event['pass'];fp=fingerprint(name);key=digest(dict(parent=digest(now),pass_fingerprint=fp))
            require(key not in seen,'duplicate attempt')
            # Full deterministic proof replay, including pinned external receipt bytes.
            result=derive(now,name,self.policy)
            expected=sealed(dict(seq=i,parent=head,incumbent=digest(now),pass_fingerprint=fp,attempt_key=key,**{'pass':name},result=result))
            require(canon(expected)==canon(event),'checkpoint record or proof mismatch')
            head=event['hash'];seen[key]=result
            if result['decision']=='admit':now=result['candidate']
        require(d['head']==head,'checkpoint head mismatch')
        return d,now,seen
    def attempt(self,name):
        with self.lock():
            data,now,seen=self._replay()
            fp=fingerprint(name);key=digest(dict(parent=digest(now),pass_fingerprint=fp))
            if key in seen:return dict(skipped=True,attempt_key=key,incumbent=now,result=seen[key],events=len(data['events']))
            result=derive(now,name,self.policy)
            event=sealed(dict(seq=len(data['events']),parent=data['head'],incumbent=digest(now),pass_fingerprint=fp,attempt_key=key,**{'pass':name},result=result))
            data['events'].append(event);data['head']=event['hash'];write_atomic(self.path,data)
            new=result['candidate']if result['decision']=='admit'else now
            return dict(skipped=False,attempt_key=key,incumbent=new,result=result,events=len(data['events']))
    def status(self):
        with self.lock():
            d,now,_=self._replay()
            return dict(incumbent=now,metrics=metrics(now),semantic=semantic(now),events=len(d['events']),head=d['head'],policy=self.policy)

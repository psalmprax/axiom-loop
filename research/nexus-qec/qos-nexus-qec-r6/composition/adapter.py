"""Deterministic conditional terminal composition adapter; strict plateau preserved."""
import json,functools
from fractions import Fraction as F
from pathlib import Path
from search import ROOT,D,S,N,sha,load,search
SCOPE='R5 exact conditional terminal X/Z basis-bit channel composition, independently noisy optimized native d13 inner blocks; ideal outer preparation and classical outer decoding; no outer physical gate or arbitrary quantum live-state guarantee'
def baseline_config():return {'counts':[1,203,0,1,2,1]}
def generate(round_index,incumbent_config):
    if round_index:return []
    q=search(True);p,ref=load()
    return [{'counts':q['selected_counts']}]
def source_paths():
    return [Path(__file__).parent/'search.py', D/'certificate.json',D/'refined-certificate.json',*(D.glob('n*-matrix.json')),*(D.glob('n*-decoder.txt')),*(ROOT.glob('qos-nexus-qec-r5/certificate/optimized-?13.json')),*(ROOT.glob('qos-nexus-qec-r5/certificate/optimized-graph-?13.json'))]
def arithmetic(config):
    counts=config['counts'];assert len(counts)==6 and all(type(v)is int and v>=0 for v in counts)
    p,_=load();blocks=sum(v*x['blocks'] for v,x in zip(counts,p));cap=sum(v*x['capacity'] for v,x in zip(counts,p));q=sum(v*x['q'] for v,x in zip(counts,p));assert cap>=N and q<=10**77
    return dict(counts=counts,scope=SCOPE,inner_blocks=blocks,capacity=cap,physical_inner_slots=337*blocks,unpriced_outer_encoding_checks=blocks-cap,risk_upper=str(F(q,S)))
def evaluate(config,seed,output_dir):
    row=arithmetic(config);out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    (out/'detail.json').write_text(json.dumps(row,indent=2)+'\n')
    return dict(scope=SCOPE,risk_upper=row['risk_upper'],resources={k:row[k] for k in ('inner_blocks','physical_inner_slots','unpriced_outer_encoding_checks')},artifacts={'detail.json':sha(out/'detail.json')})
@functools.lru_cache(None)
def tail(q,n,t):
    # Independent efficient exact recurrence for binomial terms, not R5's
    # repeated fresh exponent calculation. All terms integers before division.
    z=S-q;den=S**n;term=z**n;low=term
    for j in range(t):
        term,r=divmod(term*(n-j)*q,(j+1)*z);assert not r
        low+=term
    return ((den-low)*S+den-1)//den
@functools.lru_cache(None)
def audited_profiles():
    src=json.loads((D/'certificate.json').read_text());q={}
    for b in 'xz':
        v=src['inner_pins'][b];a=ROOT/f'qos-nexus-qec-r5/certificate/optimized-{b}13.json';g=ROOT/f'qos-nexus-qec-r5/certificate/optimized-graph-{b}13.json'
        assert sha(a)==v['bound_sha256'] and sha(g)==v['graph_sha256']
        raw=json.loads(a.read_text());assert F(raw['per_memory_upper'])==F(**v['bound'])
        f=F(**v['bound']);q[b]=(f.numerator*S+f.denominator-1)//f.denominator
    profiles={}
    for row in src['tiles']:
        tags=tuple(c['tag'] for c in row['components'])
        if tags in profiles:continue
        cur=q.copy();n=k=1
        for c in row['components']:
            assert sha(D/f"{c['tag']}-matrix.json")==c['matrix_sha256'] and sha(D/f"{c['tag']}-decoder.txt")==c['decoder_sha256']
            for b in 'xz':
                assert F(cur[b],S)==F(**c['upper_in'][b])
                cur[b]=tail(cur[b],c['n'],c['t'])
                assert F(cur[b],S)==F(**c['upper_out'][b])
            n*=c['n'];k*=c['k']
        assert n==row['inner_blocks'] and k==row['capacity'] and all(F(cur[b],S)==F(**row['basis_upper'][b]) for b in 'xz')
        profiles[tags]=(n,k,sum(cur.values()))
    return [profiles[k] for k in sorted(profiles,key=lambda t:(len(t),t))]
def verify(config,seed,result,output_dir):
    try:
        row=json.loads((Path(output_dir)/'detail.json').read_text());c=config['counts'];p=audited_profiles()
        blocks=sum(v*r[0] for v,r in zip(c,p));capacity=sum(v*r[1] for v,r in zip(c,p));q=sum(v*r[2] for v,r in zip(c,p))
        assert len(c)==6 and all(type(v)is int and v>=0 for v in c) and capacity>=N and q<=10**77
        expected=dict(counts=c,scope=SCOPE,inner_blocks=blocks,capacity=capacity,physical_inner_slots=337*blocks,unpriced_outer_encoding_checks=blocks-capacity,risk_upper=str(F(q,S)))
        return row==expected and result==dict(scope=SCOPE,risk_upper=expected['risk_upper'],resources={k:expected[k] for k in ('inner_blocks','physical_inner_slots','unpriced_outer_encoding_checks')},artifacts={'detail.json':sha(Path(output_dir)/'detail.json')})
    except (ValueError,TypeError,KeyError,AssertionError,OSError):return False

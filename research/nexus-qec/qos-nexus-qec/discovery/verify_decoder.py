"""Independent exact d3 posterior certificate replay (does not call proposal/proof code)."""
import json,sys,hashlib,itertools,collections,math
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'qos-r2/qec'))
from graph_bound import make_circuit
from tie_replay import weighted_decoder
import numpy as np
def validate(receipt):
    r=json.loads(Path(receipt).read_text())
    if r.get('problem_id')!='6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116' or len(r.get('rows',[]))!=2 or {row['basis'] for row in r['rows']}!={'x','z'}:
        raise ValueError('unsupported proof scope')
    for relative,pin in r['source_pins'].items():
        p=(ROOT/relative).resolve()
        if not p.is_relative_to(ROOT) or hashlib.sha256(p.read_bytes()).hexdigest()!=pin:raise ValueError('source pin mismatch')
    rows=[]
    for row in r['rows']:
        basis=row['basis'];c=make_circuit(basis,3);dem=c.detector_error_model(decompose_errors=False)
        N=c.num_detectors;assert N==24
        assert hashlib.sha256(str(c).encode()).hexdigest()==row['circuit_sha256']
        assert hashlib.sha256(str(dem).encode()).hexdigest()==row['dem_sha256']
        # Reconstruct from actual Stim DEM signature, no graph_from_dem use.
        raw=collections.defaultdict(int)
        for inst in dem.flattened():
            if inst.type!='error':continue
            sig=0
            for t in inst.targets_copy():
                sig^=1<<(N if t.is_logical_observable_id() else t.val)
            p=inst.args_copy()[0]
            options=[k for k in range(1,9) if abs(float((1-Fraction(998,1000)**k)/2)-p)<1e-14]
            assert len(options)==1
            raw[sig]+=options[0]
        sigs=sorted(raw);total_vars=len(sigs)
        probs={k:(1-Fraction(998,1000)**k)/2 for k in set(raw.values())}
        # Degree-truncated exact independent probability generating polynomial.
        dist=[Fraction(1),Fraction(0),Fraction(0),Fraction(0),Fraction(0)]
        for sig in sigs:
            p=probs[raw[sig]]
            dist=[(1-p)*dist[j]+(p*dist[j-1] if j else 0) for j in range(5)]
        tail=1-sum(dist);assert tail==Fraction(row['tail_probability'])
        total_raw=sum(raw.values());D=1000**total_raw
        expected={x['syndrome']:x for x in row['certificates']}
        assert len(expected)==row['certified_syndromes']
        # Independently use rational odds times common empty-fault mass.
        empty=math.prod(1-probs[raw[s]] for s in sigs)
        odds={k:p/(1-p) for k,p in probs.items()}
        mass_cache={}
        sums=collections.defaultdict(int);count=0
        for w in range(5):
            for subset in itertools.combinations(sigs,w):
                key=0
                for s in subset:key^=s
                n=key&((1<<N)-1)
                if n in expected:
                    types=tuple(sorted(raw[s] for s in subset))
                    if types not in mass_cache:
                        p=empty*math.prod(odds[k] for k in types)
                        mass_cache[types]=int(p*D);assert Fraction(mass_cache[types],D)==p
                    sums[key]+=mass_cache[types]
                count+=1
        assert count==row['enumerated_fault_subsets']
        for s,record in expected.items():
            l=record['logical'];delta=sums[s|(l<<N)]-sums[s|((l^1)<<N)]
            if type(l)!=int or l not in (0,1) or delta!=int(record['margin_numerator']) or Fraction(delta,D)<=tail:raise ValueError('unproved posterior certificate')
        # Independently ensure every logical bit inversion invalid by sign.
        assert all(Fraction(-int(x['margin_numerator']),D)<=tail for x in expected.values())
        rows.append({'basis':basis,'detectors':N,'merged_faults':total_vars,'enumerated_subsets':count,'independent_checked':len(expected),'inverted_refused':len(expected)})
    return {'passed':True,'scope':'independent DEM reconstruction, Fraction generating polynomial and odds enumeration; d3 only','rows':rows,'receipt_sha256':hashlib.sha256(Path(receipt).read_bytes()).hexdigest()}
if __name__=='__main__':
    p=Path(__file__).parent
    out=validate(p/'receipt.json')
    (p/'independent.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out))

"""AXIOM-NEXUS track F: exact, declared-unit, bounded-error generic metrology.

No experiment or physical device is implied; cases are synthetic length-gauge data.
The producer is MAG's unmodified reference-transfer solver; the independent
checker enumerates all rank-three vertices of a rational linear polytope.
APEDP's evidence ledger controls the admission tier, separately from arithmetic.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import combinations
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import hashlib
import sys
import subprocess
from typing import Any

SOURCES = {
    'mag-grav': ('5db5b2cf60a8163d654f2ae66f63d21e70e7e4fc', 'metrology/reference_transfer.py'),
    'science': ('c21bfb37d480104425bac447fd7571a894779f3b', 'apedp/evidence.py'),
}
UNITS = {'mm': Q(1), 'cm': Q(10), 'm': Q(1000), 'um': Q(1,1000)}

@dataclass(frozen=True)
class Reading:
    estimate: Q
    hard_error_bound: Q
    unit: str
    def to_mm(self) -> dict[str, str]:
        if self.unit not in UNITS:
            raise ValueError('unsupported or incompatible length unit')
        if self.hard_error_bound < 0:
            raise ValueError('negative hard bound')
        return {'estimate': str(self.estimate * UNITS[self.unit]),
                'hard_error_bound': str(self.hard_error_bound * UNITS[self.unit])}

@dataclass(frozen=True)
class TransferProblem:
    specimen: tuple[Reading, ...]
    reference: tuple[Reading, ...]
    transfer: Q | None
    unit: str = 'mm'
    def document(self) -> dict[str, Any]:
        if self.unit not in UNITS:
            raise ValueError('incompatible transfer unit')
        if self.transfer is not None and self.transfer < 0:
            raise ValueError('negative shared transfer bound')
        out = {'specimen': [r.to_mm() for r in self.specimen],
               'reference': [r.to_mm() for r in self.reference]}
        if self.transfer is not None:
            out['shared_transfer_bound'] = str(self.transfer * UNITS[self.unit])
        return out

def load_source(slug: str, repos: dict):
    default = Path(__file__).parent.parent / 'repositories' / slug
    item = repos.get(slug, default)
    if isinstance(item, dict):
        item = item.get('path', item.get('root', default))
    root = Path(item)
    pin, rel = SOURCES[slug]
    head = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    if head != pin:
        raise ValueError(f'wrong source pin: {slug} {head}')
    path = root / rel
    observed = path.read_bytes()
    original = subprocess.check_output(['git', '-C', str(root), 'show', f'{pin}:{rel}'])
    if observed != original:
        raise ValueError(f'local source modified: {slug}:{rel}')
    name = f'_nexus_metrology_{slug.replace("-", "_")}'
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError('source module unavailable')
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module, {'repo': slug, 'commit': pin, 'path': rel, 'sha256': hashlib.sha256(observed).hexdigest()}

Row = tuple[Q, Q, Q, Q]

def constraints(doc: dict) -> list[Row]:
    rows: list[Row] = []
    for key, coeff in [('specimen', (1,1,0)), ('reference',(0,1,1))]:
        for item in doc[key]:
            v,e = Q(item['estimate']),Q(item['hard_error_bound'])
            rows += [tuple(map(Q,(*coeff,v+e))), tuple(map(Q,(*(-i for i in coeff),e-v)))]
    d=Q(doc['shared_transfer_bound'])
    rows += [(Q(0), Q(0), Q(1), d),(Q(0),Q(0),Q(-1),d)]
    return rows

def intersect3(abc: tuple[Row, Row, Row]) -> tuple[Q,Q,Q] | None:
    m = [list(r) for r in abc]
    for i in range(3):
        pivot = next((j for j in range(i,3) if m[j][i]), None)
        if pivot is None: return None
        m[i],m[pivot] = m[pivot],m[i]
        v = m[i][i]
        m[i] = [x/v for x in m[i]]
        for k in range(3):
            if k != i:
                c = m[k][i]
                m[k] = [u-c*v for u,v in zip(m[k],m[i])]
    return tuple(r[3] for r in m)

def oracle(doc: dict) -> tuple[Q,Q] | None:
    """Independent exact LP by exhaustive vertices, not producer slab formula.

    If both channel families and transfer bound are present, the constraint
    system is bounded in 3D (the three normals span R^3), including degenerate
    point or face cases. Any nonempty bounded polytope attains linear extrema
    at vertices. No empirical tolerance.
    """
    if not doc.get('specimen') or not doc.get('reference') or 'shared_transfer_bound' not in doc:
        return None
    rows=constraints(doc)
    vertices=[]
    for abc in combinations(rows, 3):
        x=intersect3(abc)
        if x is not None and all(sum(a*b for a,b in zip(row[:3],x)) <= row[3] for row in rows):
            vertices.append(x[0])
    return (min(vertices),max(vertices)) if vertices else None

def verify(producer, doc: dict, result: dict) -> bool:
    interval=oracle(doc)
    if interval is None or result.get('decision')!='bounded_under_declared_assumptions':
        return False
    try:
        got=tuple(Q(v) for v in result['effect_interval'])
        witnesses=result['endpoint_witnesses']
        return (got == interval and len(witnesses)==2
                and all(Q(w['effect']) == endpoint and producer.verify_witness(doc,w)
                        and all(sum(a*Q(w[n]) for a,n in zip(row[:3],('effect','bias','transfer')))<=row[3]
                                for row in constraints(doc))
                        for w,endpoint in zip(witnesses,got)))
    except (ValueError, KeyError, TypeError):
        return False

def r(x, e, unit='mm') -> Reading:
    return Reading(Q(str(x)),Q(str(e)),unit)

def p(s,ref,d,unit='mm') -> TransferProblem:
    return TransferProblem(tuple(s),tuple(ref), None if d is None else Q(str(d)),unit)

BASE = p([r(12,1),r('12.5','0.5')],[r(2,'0.5'),r('2.25','0.25')],'0.25')

# 16 mutually-exclusive cases; numeric results are independently solved by oracle
# and fixed hand-derived expectations, not re-used producer output.
CASES={
 85: (BASE, 'verified', ['37/4','45/4']),
 86: (p([r('1.2','0.1','cm'),r('12500','500','um')],[r('0.002','0.0005','m'),r('0.225','0.025','cm')], '250','um'), 'verified', ['37/4','45/4']),
 87: (p([r(-3,0)],[r(2,0)],0),'verified',['-5','-5']),
 88: (p([r(1,'1/3')],[r('1/2','1/6')],'1/7'),'verified',['-1/7','8/7']),
 89: (p([r(10,1),r(15,1)],[r(2,1)],0),'incompatible_specimen_channels',None),
 90: (p([r(10,1)],[r(0,1),r(5,1)],0),'incompatible_reference_channels',None),
 91: (p([r(10,1)],[],0),'effect_not_identified',None),
 92: (p([r(10,1)],[r(1,1)],None),'effect_not_identified',None),
 93: (p([],[r(1,1)],0),'missing_specimen_channel',None),
 94: (p([r(10,-1)],[r(2,1)],0),'invalid_declaration',None),
 95: (p([r(10,1,'kg')],[r(2,1)],0),'invalid_declaration',None),
 96: (BASE,'tampered_endpoint_rejected',None),
 97: (BASE,'tampered_interval_rejected',None),
 98: (BASE,'holdout_compatible',None),
 99: (BASE,'holdout_incompatible',None),
 100: (BASE,'end_to_end_empirical_clearance',None),
}

def linked_envelopes(unit_id: int, inputs: dict, result: dict, checks: dict,
                     source_a: dict, source_b: dict, verdict: dict) -> dict:
    """Content-bound contract. APEDP supplies evidence gate, not our vertex LP."""
    try:
        from axiom_loop.nexus import contract as c
    except ModuleNotFoundError:
        sys.path.insert(0, str(Path(__file__).parent.parent / 'contract'))
        from axiom_loop.nexus import contract as c
    def source(s):
        return {'repository':'psalmprax/'+s['repo'],'revision':s['commit'],
                'path':s['path'],'sha256':s['sha256']}
    producer, verifier = source(source_a), source(source_b)
    def scalar(x):
        f=Q(x); return c.rational(f.numerator,f.denominator)
    def encode_doc(doc):
        return {key: [{'estimate':scalar(row['estimate']),
                       'hard_error_bound':scalar(row['hard_error_bound'])} for row in doc[key]]
                for key in ('specimen','reference')} | {'shared_transfer_bound':scalar(doc['shared_transfer_bound'])}
    def encode_result(res):
        return {'decision':res['decision'],'effect_interval':[scalar(x) for x in res['effect_interval']],
                'endpoint_witnesses':[{k:scalar(v) for k,v in w.items()} for w in res['endpoint_witnesses']]}
    payload = {'normalized_unit':'mm','calibration':encode_doc(inputs),'fixture_id':unit_id}
    outcome = {'calibration':encode_result(result)}
    if 'holdout' in result:
        payload['holdout']=encode_doc(result['holdout']['input'])
        outcome['holdout']=encode_result(result['holdout']['result'])
    if unit_id==100:
        payload['nominal_length_mm']=scalar(result['nominal_length_mm'])
    problem = c.make_problem(domain='physical', inputs=payload,
        objective='Bound generic length offset with additive biased specimen and independently referenced transfer',
        assumptions=['Synthetic declared hard-error bounds, not a physical experiment',
                     'Specimen = effect + bias; reference = bias + transfer',
                     'All quantities converted exactly to millimeters; transfer is shared within each fixture',
                     'Independent holdout, where supplied, shares latent effect but has its own bias and transfer'],
        units={v:[1,0,0,0,0,0,0] for v in ('effect','bias','transfer','length','error_bound')},
        constraints=['Declared nonnegative hard bounds','Exact rational arithmetic','No physical calibration claim'],
        provenance=[producer,verifier])
    candidate = c.make_candidate(problem,producer=producer,result=outcome,provenance=[producer])
    bounds=oracle(inputs)
    if bounds is None: raise AssertionError('positive contract has no oracle result')
    evidence = [{'name':'independent_vertex_LP_and_endpoint_witnesses',
                 'passed':checks['independent_exact_lp_and_endpoint_witnesses'],
                 'evidence':{'oracle_interval':[scalar(x) for x in bounds],
                             'method':'track F independent exact rational vertex LP, all endpoint inequalities checked; APEDP handles evidence gate'}}]
    if 'holdout' in result:
        hb=oracle(result['holdout']['input'])
        if hb is None: raise AssertionError('positive holdout must be bounded')
        evidence.append({'name':'independent_holdout_consistency','passed':checks['holdout_exact'] and checks['holdout_overlap'],
                         'evidence':{'oracle_interval':[scalar(x) for x in hb],'scope':'synthetic holdout only'}})
    if unit_id==100:
        evidence.append({'name':'nominal_length_prediction_and_empirical_ceiling','passed':checks['length_prediction'] and checks['empirical_ceiling'] and checks['unmeasured_physics_unresolved'],
                         'evidence':{'prediction_interval_mm':[scalar(x) for x in result['predicted_length_interval_mm']],
                                     'synthetic_clearance':result['clearance'],'physical_clearance':result['physical_clearance']}})
    else:
        evidence.append({'name':'APEDP_clearance_ceiling','passed':verdict['tier']=='EMPIRICAL',
                         'evidence':{'scope':'synthetic fixture only', 'tier':verdict['tier']}})
    receipt=c.make_receipt(problem,candidate,verifier=verifier,status='pass',checks=evidence,provenance=[verifier])
    c.validate_receipt(receipt,problem,candidate)
    return {'problem':problem,'candidate':candidate,'receipt':receipt}

def run_case(unit_id:int,repos:dict)->dict:
    if unit_id not in CASES: raise ValueError('unit_id must be 85..100')
    mag,a=load_source('mag-grav',repos)
    ep,b=load_source('science',repos)
    problem,expect,expected_interval=CASES[unit_id]
    inputs={}
    result={}
    checks={}
    ledger=ep.EvidenceLedger()
    try:
        inputs=problem.document()
        result=mag.solve(inputs)
        status=result['decision']
        if status=='bounded_under_declared_assumptions':
            checks['independent_exact_lp_and_endpoint_witnesses']=verify(mag,inputs,result)
            if not checks['independent_exact_lp_and_endpoint_witnesses']: raise AssertionError('producer/oracle mismatch')
            status='verified'
            ledger.add(ep.EvidenceTier.PROVED,'exact bounded interval under declared model')
            if unit_id==96:
                bad={**result,'endpoint_witnesses':[dict(w) for w in result['endpoint_witnesses']]}
                bad['endpoint_witnesses'][0]['bias']=str(Q(bad['endpoint_witnesses'][0]['bias'])+1)
                checks['tamper_refused']=not verify(mag,inputs,bad)
                status='tampered_endpoint_rejected' if checks['tamper_refused'] else 'tamper_accepted'
            elif unit_id==97:
                bad={**result,'effect_interval':['0','1']}
                checks['tamper_refused']=not verify(mag,inputs,bad)
                status='tampered_interval_rejected' if checks['tamper_refused'] else 'tamper_accepted'
            elif unit_id in (98,99,100):
                # Separate synthetic holdout fixture with its own known calibration:
                # same latent geometric offset; a new specimen/reference bias.
                h=p([r('17.5','0.5')],[r('7.25','0.25')], '0.25') if unit_id!=99 else p([r(32,0)],[r(7,0)],0)
                hd=h.document(); hr=mag.solve(hd); hi=oracle(hd); ci=oracle(inputs)
                checks['holdout_exact']=verify(mag,hd,hr)
                if hi is None or ci is None: raise AssertionError('unexpected unbounded fixture')
                overlap=max(ci[0],hi[0])<=min(ci[1],hi[1])
                checks['holdout_overlap']=overlap
                result['holdout']={'input':hd,'result':hr,'overlap':overlap}
                if overlap: ledger.add(ep.EvidenceTier.EMPIRICAL,'synthetic holdout interval consistency')
                else: ledger.add(ep.EvidenceTier.PROVED,'disjoint calibrated intervals under model')
                if not overlap: status='holdout_incompatible'
                else: status='holdout_compatible'
                if unit_id==100:
                    # Scope of empirical clearance: fixture generated by independent
                    # held-out channel, no claim of real-world calibrated evidence.
                    result['nominal_length_mm']='100'
                    result['predicted_length_interval_mm']=[str(Q(100)+max(ci[0],hi[0])),str(Q(100)+min(ci[1],hi[1]))]
                    checks['length_prediction']=result['predicted_length_interval_mm']==['437/4','445/4']
                    result['clearance']=ledger.for_clearance().to_dict()
                    ledger.add(ep.EvidenceTier.UNRESOLVED,'real physical calibration not performed')
                    result['physical_clearance']=ledger.for_clearance().to_dict()
                    checks['empirical_ceiling']=result['clearance']['tier']=='EMPIRICAL'
                    checks['unmeasured_physics_unresolved']=result['physical_clearance']['tier']=='UNRESOLVED'
                    status='end_to_end_empirical_clearance' if all(checks.values()) else 'failed'
        else:
            checks['independent_no_bounded_solution']=oracle(inputs) is None
            ledger.add(ep.EvidenceTier.UNRESOLVED,'not admitted as quantitative evidence')
    except ValueError as exc:
        status='invalid_declaration'
        result={'reason':str(exc)}
        checks['invalid_declaration_refused']=True
        ledger.add(ep.EvidenceTier.UNRESOLVED,'invalid input')
    got=result.get('effect_interval')
    passed=status==expect and (expected_interval is None or got==expected_interval)
    if unit_id in (89,90,91,92,93): passed &= checks.get('independent_no_bounded_solution',False)
    if unit_id in (98,99): passed &= checks.get('holdout_exact',False)
    if status in ('tampered_endpoint_rejected','tampered_interval_rejected','holdout_incompatible'):
        verdict=ledger.for_refutation('candidate or model assumption contradicted').to_dict()
    elif status in ('verified','holdout_compatible','end_to_end_empirical_clearance'):
        verdict=ledger.for_clearance('bounded synthetic fixture, not physical validation').to_dict()
    else:
        verdict=ledger.for_absence('quantitative clearance refused').to_dict()
    row={'unit_id':unit_id,'passed':bool(passed),
            'observed':{'decision':status,'result':result,'checks':checks,'input':inputs,
                        'evidence_verdict':verdict},
            'expected':{'decision':expect,'interval_mm':expected_interval},
            'scope':'Synthetic generic length metrology; hard bounds, additive reference transfer, separate holdout; no empirical physical/device claim.',
            'sources':[a,b]}
    if passed and unit_id in (85,86,87,88,98,100):
        row.update(linked_envelopes(unit_id,inputs,result,checks,a,b,verdict))
    return row

if __name__=='__main__':
    import json
    out=[run_case(i,{}) for i in range(85,101)]
    print(json.dumps(out,indent=2,sort_keys=True))
    if not all(row['passed'] for row in out): raise SystemExit(1)

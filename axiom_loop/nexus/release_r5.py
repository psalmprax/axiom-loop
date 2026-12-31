"""Dependent R5 STEM-to-semantic transfer, plus proof of linked receipt closure."""
from __future__ import annotations
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import hashlib,json
from . import semantic as sx, semantic_r4 as r4, semantic_r5 as r5
from .contract import validate_receipt,canonical_bytes,content_id,rational
from .orchestrator import file_sha,source_record
from .transfer_r4 import expression,poly


def check_rows(repos,full):
    sources=full['sources']
    sci=sx._repo(repos,'non-neural-program-search'); verifier=sx._scientia(sci)
    source=sx._source(sci,'non-neural-program-search','src/scientia_x/verification.py')
    source2=next(x for x in sources if x.get('repository')=='psalmprax/axiom-gtc')
    counts={k:0 for k in ('linked','admitted','refused_retained','positive_r4','positive_r5','truth_equal','hole_rejected','unit_rejected','certificates')}
    evidence=[]
    names=('x','y','z'); roles=('a','b','c')
    for panel in ('development','independent_holdout'):
        for row in full[panel]['rows']:
            actual=row['r5']
            if actual['canonical_form'] is None:
                if actual['admitted']:raise ValueError('admitted without candidate')
                counts['refused_retained']+=1;continue
            p,a,r=(row[x] for x in ('problem','candidate','receipt'))
            valid=validate_receipt(r,p,a)
            if (valid['status']=='pass')!=actual['admitted']:raise ValueError('physical evidence changed')
            for obj in (p,a,r):
                for prov in obj['provenance']:source_record(prov,repos)
            source_record(a['producer'],repos);source_record(r['verifier'],repos)
            n,d,h=actual['canonical_form'];tn,td=row['truth_after_proposal']
            if a['result']['canonical_numerator_denominator_exclusion']!=[[[e,rational(Q(v).numerator,Q(v).denominator)]for e,v in q]for q in (n,d,h)]:raise ValueError('detached expression')
            if row['dimension'] not in ('length','mass'):raise ValueError('unknown dimension')
            unit=(1,0,0,0,0,0,0)if row['dimension']=='length'else (0,1,0,0,0,0,0)
            if p['units']['contrast']!=list(unit)or p['inputs']['normalized_output_unit']!=('mm'if row['dimension']=='length'else'g'):raise ValueError('detached unit')
            vars=list(zip(names,roles)); base=sx._poly_problem(vars,expression(n,d,h,names,unit),source2,output_unit=unit)
            truth=sx._poly_problem(vars,expression(tn,td,None,names,unit),source,output_unit=unit)
            positive=deepcopy(base); hole=deepcopy(base)
            # x^4+2x^2+2x+1200010 has no real roots; R5 independently checks a Sturm chain.
            f=poly([([4,0,0],'1'),([2,0,0],'2'),([1,0,0],'2'),([0,0,0],'1200010')],names)
            positive['inputs']['expression']=sx._bin('mul',base['inputs']['expression'],sx._bin('div',f,f))
            point={'a':Q(3,7),'b':Q(1),'c':Q(1)}
            for val,interval in zip(point.values(),p['inputs']['declared_domain'],strict=True):
                if not sx._fraction(interval[0])<=val<=sx._fraction(interval[1]):raise ValueError('hole outside domain')
            if r4._literal(base,point) is None:raise ValueError('base candidate excluded valid point')
            f=sx._bin('sub',sx._var('x'),sx._const(Q(3,7)))
            hole['inputs']['expression']=sx._bin('mul',base['inputs']['expression'],sx._bin('div',f,f))
            if r4._literal(hole,point) is not None:raise ValueError('hole not preserved')
            other=(0,1,0,0,0,0,0)if unit[0]else (1,0,0,0,0,0,0)
            wrong=sx._poly_problem(vars,expression(n,d,h,names,other),source2,output_unit=other)
            decisions={'truth':r5.compare(base,truth),'positive_r4':r4.compare(base,positive),'positive_r5':r5.compare(base,positive),'hole':r5.compare(base,hole),'units':r5.compare(base,wrong)}
            for obj in (base,truth,positive,hole):
                if not r5.verify_certificate(obj,r5.certify(obj),scientia_checker=verifier):raise ValueError('independent source replay failed')
                counts['certificates']+=1
            counts['linked']+=1;counts['admitted']+=actual['admitted'];counts['refused_retained']+=not actual['admitted']
            for key,decision,want in (('truth_equal','truth','EXACT_EQUIVALENT'),('positive_r4','positive_r4','EXACT_EQUIVALENT'),('positive_r5','positive_r5','EXACT_EQUIVALENT'),('hole_rejected','hole','NOT_EQUIVALENT_IN_CONTRACT'),('unit_rejected','units','NOT_EQUIVALENT_IN_CONTRACT')):
                counts[key]+=decisions[decision]['status']==want
            evidence.append({'panel':panel,'name':row['name'],'measurement_admitted':actual['admitted'],'problem_id':content_id(p),'candidate_id':content_id(a),'receipt_id':content_id(r),'decisions':decisions,'hole_point':{k:rational(v.numerator,v.denominator)for k,v in point.items()},'measurement_domain':p['inputs']['declared_domain'],'measurement_units':p['units']})
    return counts,evidence,sources+[source]


def run_study(repos):
    out=Path(repos['r5_results_dir']); parents={i:json.loads((out/f'study-{i}.json').read_bytes())for i in (501,506)}
    if not all(p['result']['passed']for p in parents.values()):raise ValueError('unaccepted dependency')
    result=parents[506]['result']; artifact=out/'study-artifacts/stem_r5'/result['artifact']
    if file_sha(artifact)!=result['artifact_sha256']:raise ValueError('STEM artifact does not match parent commitment')
    counts,rows,sources=check_rows(repos,json.loads(artifact.read_bytes()))
    n=counts['linked']
    ok=n>0 and counts['positive_r5']==counts['hole_rejected']==counts['unit_rejected']==counts['truth_equal']==n and counts['positive_r5']>counts['positive_r4'] and counts['certificates']==4*n
    p=Path(repos['study_output'])/'transfer-receipt.json'; p.write_bytes(canonical_bytes({'rows':rows,'counts':counts}))
    return {'passed':ok,'scope':'Bounded actual synthetic trivariate calibration laws transferred into rational-domain certificates; no measurement or benchmark promotion.','sources':sources,'counts':counts,'artifact_sha256':file_sha(p),'parent_evidence_ids':sorted(p['evidence_id']for p in parents.values())}

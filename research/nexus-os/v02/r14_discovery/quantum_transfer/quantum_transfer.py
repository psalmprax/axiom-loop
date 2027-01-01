"""Equation-discovery transfer using actual R14 freestanding-linked R13 services.

Algorithm observations are obtained from the unchanged baseline and opt services
via the native ABI first. Equation fitting consumes only a training-derived
integer representation and a disjoint held-out suffix. Dense exact arithmetic
and analytical labels independently verify all admitted relationships.
"""
from pathlib import Path
from fractions import Fraction
from math import gcd
import argparse, hashlib, json, random, subprocess, sys
from functools import reduce

HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--driver",type=Path,required=True)
parser.add_argument("--archive",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
params=parser.parse_args()
DRIVER=params.driver.resolve()
ARCHIVE=params.archive.resolve()
OUT=params.output.resolve()
CAP=1_000_000
PPB=1_000_000_000
SEED=202701011539

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def batch(lines):
    proc=subprocess.run([str(DRIVER)],input='\n'.join(lines)+'\n',
                        capture_output=True,text=True,check=True)
    results=[tuple(map(int,x.split())) for x in proc.stdout.splitlines()]
    assert len(results)==len(lines),(len(results),len(lines),proc.stderr)
    return results

def run_algorithms(specs):
    inputs=['A algorithm '+('opt-' if opt else '')+family+' '+' '.join(map(str,args))
            for family,args in specs for opt in (False,True)]
    output=batch(inputs)
    values=[]
    kinds={'grover':(3,10,16),'qpe':(2,9,9),'qft':(1,8,8)}
    for (family,args),base,opt in zip(specs,output[::2],output[1::2]):
        k1,k2,n=kinds[family]
        assert base[:5]==(0,1,k1,n,0),(family,args,base)
        assert opt[:5]==(0,1,k2,n,0),(family,args,opt)
        assert base[5:]==opt[5:],(family,args,base,opt)
        assert len(base[5:])==16
        values.append(base[5:])
    return values, output

def nearest_ppb(f):
    n=f.numerator*PPB; d=f.denominator
    return (2*n+d)//(2*d)

def grover_exact(n,marks,rounds=10):
    # Independent dense Fraction normalized-ratio amplitudes. Unit norms are
    # calculated as sum (relative amplitudes**2)/N, without integer scaling
    # to N^r as in the actual R13 implementation.
    a=[Fraction(1) for i in range(n)]
    marked=set(marks)
    probs=[]
    for r in range(rounds+1):
        assert sum(x*x for x in a)==n
        probs.append(sum(a[i]**2 for i in marked)/n)
        if r==rounds:break
        phase=[-x if i in marked else x for i,x in enumerate(a)]
        mean=sum(phase)/n
        a=[2*mean-x for x in phase]
    return probs

def training_normalization(observations,train,center):
    """Select all scaling parameters solely from training observations."""
    d=train if center else 1
    m=sum(observations[:train]) if center else 0
    s=reduce(gcd,(abs(d*v-m) for v in observations[:train]),0)
    if s==0:
        return None,dict(train_sum=m,denominator=d,training_gcd=s,reason='zero_scale')
    # A holdout value that does not admit the training scale is a refusal,
    # never a reason to alter scale or fit.
    if any((d*v-m)%s for v in observations):
        return None,dict(train_sum=m,denominator=d,training_gcd=s,reason='nonintegral')
    result=[(d*v-m)//s for v in observations]
    if any(abs(v)>CAP for v in result):
        return None,dict(train_sum=m,denominator=d,training_gcd=s,reason='outside_native_bound')
    return result,dict(train_sum=m,denominator=d,training_gcd=s,reason=None)

def mline(kind,train,y):
    return f"M {kind} {train} {len(y)} "+' '.join(map(str,y))

# Mutually distinct legal mark placements (prefix and seeded permutation);
# every K at each width, all 11 legal round values.
rng=random.Random(SEED)
specs=[]; meta=[]
for width in range(1,7):
    n=2**width
    for k in range(1,n+1):
        prefix=tuple(range(k))
        cases=[prefix]
        if k<n:
            shuffled=tuple(sorted(rng.sample(range(n),k)))
            if shuffled==prefix:
                shuffled=tuple(list(range(k-1))+[n-1])
            assert shuffled!=prefix
            cases.append(shuffled)
        for marks in cases:
            meta.append({'family':'grover','width':width,'marks':marks,'train':6,
                         'offset':len(specs),'nobs':11})
            specs.extend(('grover',(width,r,k,*marks)) for r in range(11))
# Matched dyadic QPE trajectories: eigenphase numerator changes at constant
# signed step, fresh held-out bins. Includes descending and nonunit step.
for width in range(3,9):
    den=2**width
    for step in (1,-1,2,-2,3,-3):
        if 7*abs(step)>=den:continue
        start=den-1 if step<0 else 0
        meta.append({'family':'qpe','width':width,'start':start,'step':step,'train':5,
                     'offset':len(specs),'nobs':8})
        specs.extend(('qpe',(width,start+step*j,den)) for j in range(8))
# Exact QFT Born-probability invariance across distinct probes.
for width in range(2,9):
    den=2**width
    count=min(8,den)
    for basis in (0,den-1):
        for inverse in (0,1):
            probes=rng.sample(range(den),count)
            meta.append({'family':'qft','width':width,'basis':basis,'inverse':inverse,
                         'probes':probes,'train':2 if count==4 else 5,
                         'offset':len(specs),'nobs':count})
            specs.extend(('qft',(width,basis,inverse,j)) for j in probes)

values,raw=run_algorithms(specs)
math_requests=[]; preprocessor_refusals=[]; positive=[]; oracle_grover=0
for info in meta:
    family=info['family']; width=info['width']; n=2**width; t=info['train']
    obs=values[info['offset']:info['offset']+info['nobs']]
    if family=='grover':
        k=len(info['marks'])
        exact=grover_exact(n,info['marks'])
        observed=[v[4] for v in obs]
        assert list(map(nearest_ppb,exact))==observed
        oracle_grover+=len(observed)
        # Compare the known, exact centered recurrence on the true rational
        # probabilities for all nonconstant and constant trajectories.
        # This is an independent result, not a feature supplied to the engine.
        p=Fraction(k,n)
        coeff=2-16*p*(1-p)
        z=[v-Fraction(1,2) for v in exact]
        if k!=n:
            for j in range(2,len(z)):
                assert z[j]==coeff*z[j-1]-z[j-2],(width,k,j)
        periodic=k*4 in (n,3*n)
        constant=k*2==n or k==n
        expected=periodic or constant
        kind=2 if not constant else 1
        norm,scaling=training_normalization(observed,t,center=not constant)
        if periodic:
            # Training mean is exactly 1/2 without assuming the Grover model.
            assert Fraction(scaling['train_sum'],scaling['denominator'])==Fraction(PPB,2)
            assert scaling['training_gcd']==t*PPB//4
            assert norm==([-1,2,-1]*4)[:11] if k*4==n else norm==([1,-2,1]*4)[:11]
            # Require exact ppb, not rounded fit.
            assert [Fraction(v,PPB) for v in observed]==exact
        elif constant:
            assert norm==[1]*11
            assert [Fraction(v,PPB) for v in observed]==exact
        else:
            assert not expected
        expected_coeff=[-1,-1] if periodic else ([1] if constant else None)
        info['oracle_exact_ppb']=[nearest_ppb(x) for x in exact]
        info['known_rational_probability_recurrence_coefficient']=str(coeff)
        info['expected_admission']=expected
    elif family=='qpe':
        observed=[v[0] for v in obs]
        expected_values=[info['start']+info['step']*j for j in range(info['nobs'])]
        assert observed==expected_values and all(v[1]==PPB and v[2]==PPB for v in obs)
        norm=observed;scaling={'reason':None,'mode':'native_bin_indices'}
        expected=True;kind=1;expected_coeff=[info['start'],info['step']]
        info['expected_admission']=True
    else:
        observed=[v[2] for v in obs]
        assert PPB%n==0
        assert observed==[PPB//n]*info['nobs']
        assert all(v[3]==PPB for v in obs)
        norm,scaling=training_normalization(observed,t,center=False)
        assert norm==[1]*info['nobs']
        expected=True;kind=1;expected_coeff=[1]
        info['expected_admission']=True
    info['observations']=observed;info['scaling']=scaling;info['kind']=kind
    info['expected_coefficients']=expected_coeff
    info['normalized_observations']=norm
    if norm is None:
        assert not expected
        preprocessor_refusals.append(info)
        continue
    idx=len(math_requests)
    math_requests.append(mline(kind,t,norm))
    info['request_index']=idx
    if expected:
        # Corrupt each individual holdout with +1. Never transform the
        # training again, and require every false relation to abstain.
        info['negative_request_indices']=[]
        for j in range(t,len(norm)):
            bad=norm.copy();bad[j]+=1
            info['negative_request_indices'].append(len(math_requests))
            math_requests.append(mline(kind,t,bad))
        positive.append(info)
math_outputs=batch(math_requests)

admitted=abstained=mutated_data_refused=corrupt_receipts_refused=0
fresh_predictions=0
by_family={}
for info in meta:
    if 'request_index' not in info:continue
    r=math_outputs[info['request_index']]
    info['receipt']=r
    rc,replay,bad,*fields=r
    assert rc==0
    assert bad==0
    assert fields[0]==info['kind']
    f=by_family.setdefault(info['family'],dict(admitted=0,abstained=0,heldout=0))
    if not info['expected_admission']:
        assert fields[1]==2 and replay==0,(info,r)
        abstained+=1;f['abstained']+=1
        continue
    admitted+=1;corrupt_receipts_refused+=1;f['admitted']+=1
    expected_coeff=info['expected_coefficients']
    assert replay==1 and fields[1]==1 and fields[2]==len(expected_coeff),info
    assert fields[5]==1 and fields[6:6+len(expected_coeff)]==expected_coeff,(info,r)
    assert all(v==0 for v in fields[6+len(expected_coeff):]),(info,r)
    t=info['train']; norm=info['normalized_observations']
    # Strict free-running forecast: do not feed true heldout observations
    # into the recurrence (nor the fitted polynomial). Unscale from frozen
    # training parameters and compare against heldout algorithm output.
    c=fields[6:6+fields[2]]
    forecast=norm[:t]
    for j in range(t,len(norm)):
        if info['kind']==2:
            forecast.append(sum(a*forecast[j-1-k] for k,a in enumerate(c))//fields[5])
        else:
            from math import comb
            forecast.append(sum(a*comb(j,k) for k,a in enumerate(c)))
        assert forecast[-1]==norm[j]
        sc=info['scaling']
        if 'training_gcd' in sc:
            restored=Fraction(forecast[-1]*sc['training_gcd']+sc['train_sum'],sc['denominator'])
        else:
            restored=Fraction(forecast[-1])
        assert restored==info['observations'][j],(info,j)
        fresh_predictions+=1;f['heldout']+=1
    info['strict_free_running_forecast']=forecast
    for j in info['negative_request_indices']:
        bad=math_outputs[j]
        assert bad[:3]==(0,0,0) and bad[4]==2,(info,bad)
        mutated_data_refused+=1
    info['mutated_receipts']=[math_outputs[j] for j in info['negative_request_indices']]

summary={
    'seed':SEED,'actual_source':'NEXUS-QOS freestanding x86_64-unknown-none services.a, R13 baseline/opt + R14 discovery',
    'archive_sha256':digest(ARCHIVE),'driver_sha256':digest(DRIVER),
    'algorithm_trajectories':len(meta),'matched_algorithm_pairs':len(specs),
    'actual_algorithm_calls':len(raw),'all_16_field_comparisons':16*len(specs),
    'independent_exact_dense_grover_probability_checks':oracle_grover,
    'discovery_admissions':admitted,'native_abstentions':abstained,
    'training_scale_preprocessor_refusals':len(preprocessor_refusals),
    'preprocessor_refusal_reasons':{r:sum(i['scaling']['reason']==r for i in preprocessor_refusals)
             for r in ('zero_scale','nonintegral','outside_native_bound')},
    'strict_free_running_heldout_predictions':fresh_predictions,
    'mutated_holdout_cases_refused':mutated_data_refused,
    'mutated_receipts_refused':corrupt_receipts_refused,
    'actual_math_service_calls':len(math_requests),'by_family':by_family,
    'limitations':'Exact bounded software simulation and finite-data arithmetic. Grover recurrence, QPE bin rule and QFT uniformity are known mathematics, not new discoveries or quantum advantage. Generic Grover fractions may be unrepresentable in the training-derived bounded integer chart after ppb quantization; they abstain, rather than refit or claim universality.'
}
OUT.write_text(json.dumps({'summary':summary,'trajectories':meta,'algorithm_specs':specs,
                           'raw_algorithm_receipts':raw,'math_inputs':math_requests,
                           'raw_math_receipts':math_outputs},indent=2)+'\n')
print(json.dumps(summary,indent=2))

"""Independent exact reference and bounded physical-circuit submodel replay.
Uses integer Fourier characters, not the native decoder's span/convolution.
Actual archived R14 circuits: selected physical categorical locations only;
all other faults disabled; first ten detectors projected as in integration.
No device reliability, full-circuit logical error, or arbitrary-width claim.
"""
from __future__ import annotations
import argparse
import ctypes as C
import hashlib
import itertools
import json
from fractions import Fraction
from math import comb, prod
from pathlib import Path
import random
import statistics
import time

class Wide(C.Structure):
    _fields_=[('lo',C.c_uint64),('hi',C.c_uint64)]
    def integer(self): return int(self.lo)+(int(self.hi)<<64)
class Location(C.Structure):
    _fields_=[('offset',C.c_uint32),('len',C.c_uint32),('denominator',C.c_uint64)]
class Alternative(C.Structure):
    _fields_=[('mask',C.c_uint32),('reserved',C.c_uint32),('weight',C.c_uint64)]
class Result(C.Structure):
    _fields_=[('denominator',Wide),('failure',Wide),('support',C.c_uint32),('transitions',C.c_uint32),('state_visits',C.c_uint32),('grouped_terms',C.c_uint32)]

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load(path):
    lib=C.CDLL(str(Path(path).resolve()))
    for name in ('nx_qec_exact','nx_qec_exact_dense','nx_qec_exact_span'):
        f=getattr(lib,name)
        f.argtypes=[C.c_uint32,C.c_uint32,C.POINTER(Location),C.c_uint32,C.POINTER(Alternative),C.c_uint32,C.POINTER(Wide),C.c_uint32,C.POINTER(C.c_uint8),C.c_uint32,C.POINTER(Result)]
        f.restype=C.c_int32
    assert C.sizeof(Location)==16 and C.sizeof(Alternative)==16 and C.sizeof(Wide)==16 and C.sizeof(Result)==48
    return lib

def buffers(d,k,locations):
    n=1<<(d+k);ns=1<<d
    ls=[];aa=[]
    for den,alts in locations:
        ls.append(Location(len(aa),len(alts),den))
        aa.extend(Alternative(mask,0,w) for mask,w in alts)
    l=(Location*len(ls))(*ls)
    # Non-null pointer even when no explicit alternative.
    a=(Alternative*max(1,len(aa)))(*aa)
    scratch=(Wide*(2*n))();decision=(C.c_uint8*ns)();out=Result()
    return (d,k,l,len(ls),a,len(aa),scratch,len(scratch),decision,len(decision),C.pointer(out)),scratch,decision,out

def decode(lib,d,k,locations,optimized=True):
    args,s,dec,r=buffers(d,k,locations)
    fn=lib.nx_qec_exact_span if optimized=="span" else lib.nx_qec_exact if optimized else lib.nx_qec_exact_dense
    status=fn(*args)
    if status:return status,None
    n=1<<(d+k)
    return status,dict(mass=[x.integer() for x in s[:n]],decision=list(dec),den=r.denominator.integer(),failure=r.failure.integer(),support=r.support,transitions=r.transitions,state_visits=r.state_visits,grouped_terms=r.grouped_terms)

def fourier_reference(d,k,locations):
    """Independent character product: Eχ(C⊕D)=Eχ(C)Eχ(D)."""
    size=1<<(d+k);ns=1<<d;nl=1<<k
    transformed=[]
    for character in range(size):
        moment=1
        for den,alts in locations:
            # Identity weight is implicit; negative parity subtracts twice its mass.
            moment*=den-2*sum(w for mask,w in alts if (mask&character).bit_count()&1)
        transformed.append(moment)
    # Inverse Walsh by butterflies; integer division exact.
    step=1
    while step<size:
        for start in range(0,size,2*step):
            for i in range(start,start+step):
                a,b=transformed[i],transformed[i+step]
                transformed[i],transformed[i+step]=a+b,a-b
        step*=2
    assert all(v>=0 and v%size==0 for v in transformed)
    mass=[v//size for v in transformed];den=prod(x[0] for x in locations)
    assert sum(mass)==den
    decision=[];success=0
    for s in range(ns):
        v=[mass[s+l*ns] for l in range(nl)];m=max(v)
        decision.append(v.index(m));success+=m
    return mass,decision,den,den-success

def compare(lib,d,k,locations):
    ref=fourier_reference(d,k,locations)
    outputs=[]
    for flag in (False,"span",True):
        status,out=decode(lib,d,k,locations,flag);assert status==0,status
        assert (out['mass'],out['decision'],out['den'],out['failure'])==ref
        assert out['support']==sum(bool(v) for v in ref[0]);outputs.append(out)
    outputs[2]["pure_span_visits"]=outputs[1]["state_visits"]
    return [outputs[0],outputs[2]]

def timing(lib,d,k,locations,iterations=100):
    # Interleave orders; ctypes allocation excluded and same buffers reused.
    records={False:[],"span":[],True:[]}
    for batch in range(7):
        for flag in (False,"span",True) if batch%2==0 else (True,"span",False):
            fn=lib.nx_qec_exact_span if flag=="span" else lib.nx_qec_exact if flag else lib.nx_qec_exact_dense
            args,*_=buffers(d,k,locations);assert fn(*args)==0
            t=time.perf_counter_ns()
            for _ in range(iterations): assert fn(*args)==0
            records[flag].append((time.perf_counter_ns()-t)/iterations)
    dense=statistics.median(records[False]);span=statistics.median(records["span"]);opt=statistics.median(records[True])
    return {'iterations_per_batch':iterations,'batches':7,'dense_median_ns':dense,'pure_span_median_ns':span,'adaptive_median_ns':opt,'dense_over_span_speed':dense/span,'dense_over_adaptive_speed':dense/opt,'span_over_adaptive_speed':span/opt,'raw_dense_ns':records[False],'raw_span_ns':records['span'],'raw_adaptive_ns':records[True]}

def repetition(n,pden=16):
    return [(pden,[(((1<<(i-1)) if i else 0)^((1<<i) if i<n-1 else 0)^((1<<(n-1)) if i==0 else 0),1)]) for i in range(n)]

def physics_cases(source, seed, excluded=()):
    import stim
    import numpy as np
    src=stim.Circuit.from_file(str(source)).flattened();N=src.num_detectors;M=src.num_observables
    assert N==24 and M==1
    allowed=('X_ERROR','Z_ERROR','DEPOLARIZE1','DEPOLARIZE2')
    locations=[]
    for i,op in enumerate(src):
        if op.name not in allowed:continue
        p=Fraction(str(op.gate_args_copy()[0]));qs=[t.value for t in op.targets_copy()]
        stride=2 if op.name=='DEPOLARIZE2' else 1
        opts=[v for v in itertools.product('IXYZ',repeat=2) if v!=('I','I')] if stride==2 else [(x,) for x in 'XYZ'] if op.name=='DEPOLARIZE1' else [(op.name[0],)]
        for j in range(0,len(qs),stride): locations.append((i,j,qs[j:j+stride],opts,p,op.name))
    # Fixed independent selection by ordinal positions and seeded disjoint holdout;
    # no posterior or logical-risk label inspected in selection.
    selected=[(2*j+1)*len(locations)//16 for j in range(8)]
    rng=random.Random(seed)
    held=rng.sample([j for j in range(len(locations)) if j not in selected and j not in excluded],8)
    def pauli(t):return ('X' if t.is_x_target else 'Y' if t.is_y_target else 'Z',t.value)
    explained={}
    for err in src.explain_detector_error_model_errors():
        mask=0
        for term in err.dem_error_terms:
            t=term.dem_target
            if t.is_relative_detector_id(): mask^=1<<t.val
            elif t.is_logical_observable_id(): mask^=1<<(N+t.val)
            else: raise ValueError('unsupported DEM signature')
        for loc in err.circuit_error_locations:
            assert len(loc.stack_frames)==1 and loc.flipped_measurement is None
            key=(loc.stack_frames[0].instruction_offset,loc.instruction_targets.target_range_start,tuple(sorted(pauli(q.gate_target) for q in loc.flipped_pauli_product)))
            assert key not in explained or explained[key]==mask
            explained[key]=mask
    constructor={'X':stim.target_x,'Y':stim.target_y,'Z':stim.target_z}
    def build(indices):
        out=[];catalog=[];checks=0
        for idx in indices:
            i,j,qs,opts,p,op=locations[idx]; per=p/len(opts);den=per.denominator;w=per.numerator
            alts=[];details=[]
            for option in opts:
                tg=[constructor[v](q) for q,v in zip(qs,option,strict=True) if v!='I']
                key=(i,j,tuple(sorted(pauli(q) for q in tg)))
                expected=explained.get(key,0)
                # Independently inject each exact physical Pauli into noiseless
                # circuit at its original operation position; no other noise.
                inj=src[:i].without_noise();inj.append('E',tg,1.0);inj+=src[i+1:].without_noise()
                ds,obs=inj.compile_detector_sampler(seed=seed).sample(3,separate_observables=True)
                assert np.all(ds==ds[0]) and np.all(obs==obs[0])
                actual=sum(int(v)<<j for j,v in enumerate(ds[0]))|(int(obs[0,0])<<N)
                assert actual==expected,(key,actual,expected)
                projected=(actual&1023)|((actual>>N)<<10)
                alts.append((projected,w));details.append({'pauli':list(option),'full_mask':actual,'projected_mask':projected,'weight':w});checks+=1
            out.append((den,alts));catalog.append({'catalogue_index':idx,'instruction':i,'target_offset':j,'targets':qs,'op':op,'denominator':den,'alternatives':details})
        assert prod(x[0] for x in out)<1<<128
        return out,catalog,checks
    return {'source_sha256':sha(source),'source_detectors':N,'projected_detectors':list(range(10)),'all_circuit_locations':len(locations),'selection_rule':'ordinal midpoints and fixed seed disjoint sample, no signature selection','selection_seed':seed,'excluded_prior_holdout_indices':sorted(excluded),'panels':[build(selected),build(held)]}

def hostile(lib):
    # Valid shape d=2,k=1 (8 states), one location.
    normal=[(10,[(5,1)])]
    cases={
      'sum_gt_den':[(2,[(1,2),(2,1)])], 'mask_outside':[(2,[(8,1)])],
      'zero_denominator':[(0,[])], 'denominator_overflow':[((1<<64)-1,[])]*3,
      'empty_locations':[],
    }
    observed={}
    for name,loc in cases.items():
        s,_=decode(lib,2,1,loc);assert s<0,(name,s);observed[name]=s
    for name,modify in (
        ('offset',lambda a: setattr(a[2][0],'offset',1)),
        ('reserved',lambda a:setattr(a[4][0],'reserved',1)),
    ):
        args,*_=buffers(2,1,normal);modify(args);s=lib.nx_qec_exact(*args);assert s<0;observed[name]=s
    for name,index,value in [('short_scratch',7,15),('short_decisions',9,3),('null_result',10,None),('invalid_width',0,20)]:
        args,*_=buffers(2,1,normal);a=list(args);a[index]=value;s=lib.nx_qec_exact(*a);assert s<0;observed[name]=s
    args,scratch,*_=buffers(2,1,normal);a=list(args);a[8]=C.cast(scratch,C.POINTER(C.c_uint8));s=lib.nx_qec_exact(*a);assert s<0;observed['overlap']=s
    # Product fits 128 bits, but exact-transition cap is intentionally exceeded.
    work=[(2,[(1<<i,1)]) for i in range(12)]+[(64,[(m,1) for m in range(64)])]*19
    s,_=decode(lib,8,4,work);assert s==-3;observed['work_cap']=s
    # Extreme valid categorical channels: fully forced, duplicate zero-mask,
    # no-fault-only location and exact tie at syndrome zero.
    compare(lib,0,1,[(2,[(0,1),(1,1)]),(1,[]),(1,[(1,1)])])
    return observed

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--library',required=True,type=Path);ap.add_argument('--source-root',required=True,type=Path);ap.add_argument('--loop-source',required=True,type=Path);ap.add_argument('--apedp-source',type=Path);ap.add_argument('--out',required=True,type=Path);ap.add_argument('--seed',type=int,default=2027010117);ap.add_argument('--exclude-receipt',type=Path,action='append',default=[]);args=ap.parse_args()
    lib=load(args.library);report={'scope':'bounded exact categorical terminal parity, archived R14 selected-location projective circuit subsets, no hardware/full-circuit claim','adaptive_rule':'dense for <=128 joint entries; otherwise prefix span with contiguous dense scans when full rank','library_sha256':sha(args.library),'seed':args.seed}
    rep=[]
    for n in (3,5,7,9):
        loc=repetition(n);dense,opt=compare(lib,n-1,1,loc)
        risk=Fraction(opt['failure'],opt['den']);closed=sum(Fraction(comb(n,j)*15**(n-j),16**n) for j in range((n+1)//2,n+1));assert risk==closed
        t=timing(lib,n-1,1,loc)
        rep.append({'n':n,'risk':str(risk),'raw_numerator':opt['failure'],'raw_denominator':opt['den'],'dense_visits':dense['state_visits'],'pure_span_visits':opt['pure_span_visits'],'adaptive_visits':opt['state_visits'],'transitions':opt['transitions'],'support':opt['support'],'scratch_bytes_both':2*(1<<n)*16,'timing':t})
    archived=json.loads((args.loop_source/'research/nexus-vqc/v4/evidence/integration.json').read_text())['virtual_repetition']
    assert rep[2]['risk']==archived['exact_model_risk']
    report['terminal_repetition']={'source_sha256':sha(args.loop_source/'axiom_loop/vqc/hybrid_integration.py'),'archive_sha256':sha(args.loop_source/'research/nexus-vqc/v4/evidence/integration.json'),'arms':rep}
    rng=random.Random(report['seed']);states=0;random_rows=[]
    for j in range(120):
        k=rng.randrange(1,4);d=rng.randrange(0,9);S=1<<(d+k);loc=[]
        for _ in range(rng.randrange(1,9)):
            den=rng.randrange(2,17);remaining=den;alts=[]
            for _ in range(rng.randrange(0,7)):
                w=rng.randrange(remaining+1);remaining-=w;alts.append((rng.randrange(S),w))
            loc.append((den,alts))
        a,b=compare(lib,d,k,loc);states+=S
        random_rows.append((d,k,a['state_visits'],b['state_visits']))
    report['random_holdout']={'cases':len(random_rows),'variants':3,'joint_states_checked_per_variant':states,'dense_visits':sum(r[2] for r in random_rows),'adaptive_visits':sum(r[3] for r in random_rows),'adaptive_no_more_visits_in':sum(r[3]<=r[2] for r in random_rows)}
    phys=[];exact_signed=None
    if args.apedp_source:
        import sys
        sys.path.insert(0,str(args.apedp_source));from apedp_dyn.nexus_qwp_r14 import exact_signed
        report['apedp_oracle_sha256']=sha(args.apedp_source/'apedp_dyn/nexus_qwp_r14.py')
    for b in 'xz':
        excluded=set()
        for path in args.exclude_receipt:
            for previous in json.loads(path.read_text())['actual_r14_circuit_location_subsets']:
                if previous['basis']==b:
                    excluded.update(q['catalogue_index'] for panel in previous['panels'] if panel['panel']=='disjoint_holdout' for q in panel['catalogue'])
        src=args.source_root/f'robust-0-{b}.stim';data=physics_cases(src,report['seed']+(b=='z'),excluded);rows=[]
        for i,(loc,cat,checks) in enumerate(data.pop('panels')):
            dense,opt=compare(lib,10,1,loc);risk=Fraction(opt['failure'],opt['den'])
            if exact_signed:
                ref=exact_signed([[(m,Fraction(w,den)) for m,w in alt] for den,alt in loc],10)
                assert ref==[Fraction(opt['mass'][j]-opt['mass'][j+1024],opt['den']) for j in range(1024)]
            rows.append({'panel':'development' if i==0 else 'disjoint_holdout','catalogue':cat,'physical_alternative_injections':checks,'risk':str(risk),'raw_denominator':opt['den'],'raw_numerator':opt['failure'],'dense_visits':dense['state_visits'],'pure_span_visits':opt['pure_span_visits'],'adaptive_visits':opt['state_visits'],'support':opt['support'],'transitions':opt['transitions'],'scratch_bytes_both':65536,'timing':timing(lib,10,1,loc,50)})
        phys.append(dict(basis=b,**data,panels=rows))
    report['actual_r14_circuit_location_subsets']=phys
    report['negative_controls']=hostile(lib)
    args.out.write_text(json.dumps(report,indent=2)+'\n')
    print('terminal rollback/optim exact',[(a['n'],a['risk'],round(a['timing']['dense_over_adaptive_speed'],2)) for a in rep]);print('random',report['random_holdout']);print('circuit',[(p['basis'],[(r['panel'],r['risk'],r['physical_alternative_injections'],round(r['timing']['dense_over_adaptive_speed'],2)) for r in p['panels']]) for p in phys]);print('negative',report['negative_controls'])

if __name__=='__main__':main()

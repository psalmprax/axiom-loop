"""Read-only score admission accounting for the archived DQI native-core panels.

No circuit is rewritten, simulated, promoted or submitted. The private
official kit is only read at its authorized local location to compare the
independently implemented CP/score mathematics; no kit code is distributed.
"""
from pathlib import Path
from fractions import Fraction as Q
from functools import lru_cache
import argparse,ast,hashlib,json,math,mmap,struct,zipfile
import numpy as np
import mpmath as mp
IV=mp.iv
IV.dps=75
mp.mp.dps=75
N0=102400
GEO_SHA='b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09'
F1_SHA='2279b0f8f7162783ef23529f09a835bb1938127480e743aaea6164a151b36060'
C58_SHA='90576c7f55b5f2a596c3e5ad83e3414489e1e62407e627195f29603d05c97cac'
VERIFIER_SHA='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
def ivq(x):
    x=Q(x);return IV.mpf(x.numerator)/IV.mpf(x.denominator)
def show(x):return str(x)
def exact_strict_ceiling(x):
    """Integer A for A < x on exact rational x."""
    return (x.numerator-1)//x.denominator
def interval_strict_ceiling(x):
    """Prove integer boundary by adjacent exact integer comparisons."""
    i=int(x.a)
    if not x.a>i or not x.b<i+1:raise ArithmeticError('integer boundary not enclosed strictly')
    return i
def tail(k,n,p):
    q=1-p;v=q**n;s=v
    for j in range(1,k+1):
        v=v*IV.mpf(n-j+1)/j*p/q;s+=v
    return s
@lru_cache(maxsize=None)
def cp_interval(k,n):
    if type(k)is not int or type(n)is not int or n<=0 or not 0<=k<=n:raise ValueError('invalid shot count')
    if k==n:return IV.mpf(1)
    if k==0:return 1-IV.exp(-128*IV.log(2)/n)
    delta=IV.mpf(2)**-128;lo=Q(0);hi=Q(1)
    # Exact dyadic bisection; signs certified by directed interval evaluations.
    for _ in range(120):
        mid=(lo+hi)/2
        t=tail(k,n,ivq(mid))
        if t.a>delta.b:lo=mid
        elif t.b<delta.a:hi=mid
        else:raise ArithmeticError('binomial tail sign unresolved')
    return IV.mpf([ivq(lo).a,ivq(hi).b])
@lru_cache(maxsize=None)
def rep_interval(k,n):
    eps=cp_interval(k,n)
    if not eps.b<IV.mpf(1)/16:return None
    return IV.log(2)/(-IV.log(IV.mpf(1)/2+2*IV.sqrt(eps)))
def score_interval(width,k,n,total):
    r=rep_interval(k,n)
    if r is None:return None
    return r*width*width*ivq(Q(total,n))
def digest(path):return hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
def jsonfile(path):return json.loads(path.read_bytes())
def zipjson(path,name):
    with zipfile.ZipFile(path)as z:return json.loads(z.read(name))
def receipt_sum(receipt,sha):
    assert receipt['circuit_sha256']==sha and receipt['verifier_sha256']==VERIFIER_SHA
    blocks=receipt['batches'];n=sum(b['shots']for b in blocks);k=sum(b['value_errors']+b['exclusive_phase_errors']for b in blocks)
    A=sum(b['active_T_total']for b in blocks);assert n==receipt['total_shots']and k==receipt['official_failure_count']
    assert all(0<=b['exclusive_phase_errors']<=b['raw_phase_errors'] and b['value_errors']+b['exclusive_phase_errors']<=b['shots']for b in blocks)
    assert abs(A/n-receipt['mean_active_T'])<1e-8
    s=score_interval(receipt['width'],k,n,A)
    assert s is not None and abs(float(s.a)-receipt['partial_core_score'])<0.01
    return {'width':receipt['width'],'shots':n,'failures':k,'active_total':A,'mean_active':str(Q(A,n)),
            'static_T':receipt['static_T'],'instructions':receipt['instructions'],'sha256':sha,
            'score_enclosure':show(s),'seed':receipt['seed_sequence']}
def audit_inventory(raw,inventory,pattern):
    """Independently replay all literal windows on read-only pinned bytes."""
    assert digest(raw)==F1_SHA==inventory['sha256']
    records=sorted(inventory['match_records'],key=lambda x:x['start'])
    assert len(records)==inventory['matches']==2718
    assert len(pattern)==399 and sum(r[0]==49 for r in pattern)==42
    with raw.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
        width=struct.unpack_from('<I',mm,20)[0]
        n=struct.unpack_from('<Q',mm,32)[0];static=struct.unpack_from('<Q',mm,40)[0]
        assert width==889 and n==55831241 and static==334716
        pos=104
        for _ in range(struct.unpack_from('<I',mm,28)[0]):
            tag,length=struct.unpack_from('<QQ',mm,pos);assert tag==0;pos+=16+length
        sec={}
        while pos<len(mm):
            tag,length=struct.unpack_from('<QQ',mm,pos);sec[tag]=(pos+16,length);pos+=16+length
        off,length=sec[1];assert length==n
        op=np.frombuffer(mm,dtype='u1',count=n,offset=off)
        operands={k:np.frombuffer(mm,dtype='<u4',offset=sec[k][0],count=sec[k][1]//4)for k in range(2,7)}
        prev=0;ord2=ord3=guard=0;verified=0;all_sites=set()
        for orientation,pat in enumerate((pattern,pattern[::-1])):
            needle=bytes(r[0]for r in pat);at=off
            while (at:=mm.find(needle,at,off+n))>=0:
                all_sites.add((at-off,orientation));at+=1
        assert all_sites=={(r['start'],r['orientation'])for r in records}
        for rec in records:
            start=rec['start'];assert start>=prev and start+399<=n
            between=op[prev:start]
            guard+=int(np.count_nonzero(between==129))-int(np.count_nonzero(between==1))
            ord2+=int(np.count_nonzero((between&48)==32));ord3+=int(np.count_nonzero((between&48)==48))
            assert guard==rec['guard_depth']==0
            pat=pattern if rec['orientation']==0 else pattern[::-1]
            assert len(rec['wires'])==36 and len(set(rec['wires']))==36
            for i,(code,*ids)in enumerate(pat):
                assert int(op[start+i])==code
                keys=(5,6)if code==33 else(2,3,4);j=ord2 if code==33 else ord3
                for a,k in zip(ids,keys):
                    assert int(operands[k][j])==rec['wires'][a]
                ord2+=code==33;ord3+=code==49
            verified+=1;prev=start+399
        del between,op,operands
    assert verified==2718
    return {'source_sha256':F1_SHA,'windows_replayed':verified,'opcode_candidates':len(all_sites),
            'all_guard_depth_zero':True,'all_nonoverlapping':True,'all_injective_36_wire_maps':True,
            'literal_ccx_per_window':42,'literal_ops_per_window':399,'raw_width':width,
            'scope':'Cost52 literal unconditional occurrences only. Hypothetical replacement must be exact and maintain all other guard and width accounting.'}
def compare_official(source,cases):
    assert digest(source)==VERIFIER_SHA
    # Compile only the two authorized read-only mathematical functions from the
    # verified source in memory. Do not redistribute private file or function text.
    tree=ast.parse(source.read_bytes());nodes=[x for x in tree.body if isinstance(x,ast.FunctionDef)and x.name in ('clopper_pearson_upper_bound','repetition_overhead')]
    ns={'math':math,'np':np,'DEFAULT_LOG2_DELTA':-128.0}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'<pinned verifier math>','exec'),ns)
    out=[]
    for n,k in cases:
        eps=ns['clopper_pearson_upper_bound'](k,n);r=ns['repetition_overhead'](eps);i=cp_interval(k,n);q=rep_interval(k,n)
        assert abs(float(i.a)-eps)<2e-13 and abs(float(q.a)-r)<2e-10
        out.append({'shots':n,'failures':k,'effective_error':str(eps),'repetition':str(r)})
    return out
def cap_total(n,k,width,geo_total,geo_n=N0,matched=True):
    ni=n if matched else geo_n
    # Matched projection rounds the observed incumbent empirical failure rate
    # (1/102400) to nearest count; frozen reference retains actual one failure.
    ki=(2*n+geo_n)//(2*geo_n) if matched else 1
    if ni==n and ki==k:
        q=Q(geo_total*n*900**2,geo_n*width**2)
        return exact_strict_ceiling(q),str(q),True
    rr=rep_interval(ki,ni);rc=rep_interval(k,n)
    if rc is None:return None,None,False
    cap=ivq(Q(geo_total*n*900**2,geo_n*width**2))*rr/rc
    return interval_strict_ceiling(cap),show(cap),False
def report(root,component=None):
    narrow=root/'narrow/narrow-delivery/replay'
    geom=root/'components/trillion2-root'
    archive=root/'components/AXIOM-R13-Cost58-Fourier-Arithmetic-Evidence.zip'
    g=receipt_sum(jsonfile(narrow/'geo-301230114500-receipt.json'),GEO_SHA)
    c=receipt_sum(zipjson(archive,'fourier10-301230114500-receipt.json'),C58_SHA)
    inv=jsonfile(geom/'rank42-inventory.json');A52=inv['observed_total_active']
    # The archived Cost52 inventory records exact total; its full per-batch trace
    # was not found. The campaign summary and independent splice evidence report
    # the matched zero-failure panel. Do not pretend to replay an unavailable trace.
    assert A52==34220755564 and Q(A52,N0)==Q('334187.0660546875')
    f={'width':889,'shots':N0,'failures':0,'active_total':A52,'mean_active':str(Q(A52,N0)),
       'static_T':334716,'instructions':55831241,'sha256':F1_SHA,'score_enclosure':show(score_interval(889,0,N0,A52)),
       'scope':'integer total from literal inventory; zero failures and matched N from archived campaign report; no per-batch Cost52 trace available'}
    assert A52-c['active_total']==199943
    rec=zipjson(archive,'full-splice10-receipt.json')
    assert rec['source_sha256']==F1_SHA and rec['candidate_sha256']==C58_SHA and rec['byte_readback']
    assert len(rec['exact_literal_windows'])==6 and all(r['guard_depth']==1 for r in rec['exact_literal_windows'])
    # Prove no rank42 occurrence intersects any changed Cost58 leaf in source
    # coordinates. Cost58 inheritance conditional on archived exact splice receipt,
    # not a raw Cost58 scan (binary unavailable in this kit).
    assert all(a['start']+399<=b['start']or b['start']+718<=a['start']for a in inv['match_records']for b in rec['exact_literal_windows'])
    occurrence=audit_inventory(root/'f1cost52.kmb',inv,jsonfile(geom/'rank42-literal.json'))
    occurrence.update({'cost58_changed_windows':6,'all_disjoint_from_rank42_windows':True,
                       'cost58_occurrence_inheritance':'conditional on archived byte-exact splice; raw Cost58 circuit not present',
                       'cost58_static_saved':f['static_T']-c['static_T'],'cost58_active_saved_total':A52-c['active_total'],
                       'cost58_active_saved_mean':str(Q(A52-c['active_total'],N0))})
    cases=[(n,k)for n in (4096,16384,102400,204800,1048576)for k in (0,1,2,3,5,10,20,50)]
    official_compare=compare_official(root/'contest/contest/verifiers/dqi/verify_submission_dqi.py',cases)
    budgets=[]
    for n,k in cases:
        for w in (889,887):
            for matched in (True,False):
                cap,captext,exact=cap_total(n,k,w,g['active_total'],matched=matched)
                if cap is None:continue
                # For N different from measured sample, mean-cost projection only.
                projected=Q(c['active_total']*n,N0);projected52=Q(A52*n,N0)
                required=max(Q(0),projected-cap);required52=max(Q(0),projected52-cap)
                budgets.append({'shots':n,'failures':k,'width':w,'matched_incumbent_shots':n if matched else N0,
                    'incumbent_projection_not_measured':matched and n!=N0,'incumbent_failures':(2*n+N0)//(2*N0) if matched else 1,'cap_total_strict':cap,'cap_math':captext,'exact_rational_cap':exact,
                    'cost58_projected_total':str(projected),'cost58_required_total_saved':str(required),
                    'cost58_uniform_integer_saved_per_shot':math.ceil(required/n),'cost52_required_total_saved':str(required52),
                    'cost52_uniform_integer_saved_per_shot':math.ceil(required52/n)})
    matched_actual=[r for r in budgets if r['shots']==r['matched_incumbent_shots']==N0]
    # Duplicate mode is identical at N0; retain once for scenario math.
    actual={(r['width'],r['failures']):r for r in matched_actual}
    scenario=[]
    for w in (889,887):
        for k in (0,1,2,3,5,10):
            a=actual[w,k];need=Q(a['cost58_required_total_saved'])
            # Guard costs are separate native component maxima, not actual full-decoder additions.
            for guard_name,overhead in [('none',0),('projected_component',2414 if w==889 else 2502),('strict_component',9488 if w==889 else 10046)]:
                for rank in (41,40,39,38,37,36):
                    d=42-rank;min_sites=math.ceil((need+overhead*N0)/(d*N0));saved=2718*d-overhead
                    scenario.append({'width':w,'failures':k,'guard':guard_name,'hypothetical_active_overhead_per_shot':overhead,
                      'hypothetical_rank':rank,'minimum_replaced_sites':min_sites,'available_verified_cost52_sites':2718,
                      'net_saved_if_all':saved,'score_only_possible':min_sites<=2718,
                      'remaining_margin_after_required_uniform_savings':saved-a['cost58_uniform_integer_saved_per_shot']})
    comp={}
    if component and component.is_file():
        co=jsonfile(component);assert co['complete_decoder']is False and co['admitted']is False
        costs={}
        for w in (889,887):
            rows=co[str(w)]['cost']
            assert rows and all(r['width']==w for r in rows)
            costs[w]=max(r['roundtrip_T']for r in rows)
        comp={'source_sha256':digest(component),'observed_component_static_T_by_width':{str(w):v for w,v in costs.items()},
            'full_occurrence_verified':False,'full_active_delta_verified':False,
            'scope':'No full score credited. Both physical widths are distinct verified components, not complete decoders. Scenarios bound what would be required if one component roundtrip executed fully active per shot.'}
        comp['hypothetical_once_all_active']=[{'width':w,'failures':k,
             'static_upper_scenario_added_active_per_shot':costs[w],
             'required_old_active_removed_plus_other_savings_per_shot':actual[w,k]['cost58_uniform_integer_saved_per_shot']+costs[w]}
             for w in (889,887)for k in (0,1,2,5)]

    return {'study':'889Q-887Q independent score admission audit','passed':True,'scope':'conditional score envelopes; never a full decoder promotion. Integer thresholds proved by rational cancellation or directed CP/repetition enclosures. Different shot counts are projections; matched incumbent count rounds the observed 1/102400 empirical failure rate, frozen-score comparisons retain that observed failure. Neither is a matched rerun.',
            'benchmarks':{'geo':g,'cost52':f,'cost58':c},'occurrence_audit':occurrence,'official_math_comparisons':official_compare,
            'budgets':budgets,'matched_rank_scenarios':scenario,'r5_component_accounting':comp,
            'source_hashes':{'geo_receipt':digest(narrow/'geo-301230114500-receipt.json'),'cost52_inventory':digest(geom/'rank42-inventory.json'),
            'cost58_archive':digest(archive),'pinned_verifier':VERIFIER_SHA}}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('assets',type=Path);p.add_argument('--component',type=Path);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();r=report(a.assets,a.component);a.out.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print({k:v for k,v in r.items()if k in ('passed','benchmarks','occurrence_audit','r5_component_accounting')})

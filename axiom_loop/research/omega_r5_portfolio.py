"""Strict, paired verifier-receipt comparison; never promotes a Kaggle upload.
Receipt validation is not authentication: caller must obtain receipts from
pinned verifier runs and retain the hashed circuit artifacts.
"""
import math,json,hashlib
def digest(r):
    return hashlib.sha256(json.dumps(r,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def compare(parent,candidate):
    spec=tuple(parent[k] for k in ('m','n','degree','shots_per_seed'))
    if spec!=tuple(candidate[k] for k in ('m','n','degree','shots_per_seed')):raise ValueError('unmatched spec')
    if parent['circuits']['reference']!=candidate['circuits']['reference']:raise ValueError('reference mismatch')
    def rows(r):
        out={}
        for p in r['paired']:
            seed=p['seed']
            if seed in out:raise ValueError('duplicate seed')
            for name in ('reference','tower'):
                z=p[name];c=r['circuits'][name]
                if (z['m'],z['n'],z['degree'],z['verified_shots'])!=spec or z['status']!='PASS' or z['value_errors'] or z['phase_errors']:raise ValueError('verification')
                if z['circuit_sha256']!=c['sha256'] or z['num_qubits']!=c['width'] or z['max_toffoli_count']!=c['costed']:raise ValueError('identity')
                if not 0<z['score'] or not math.isclose(z['score'],z['repetition_factor']*z['num_qubits']**2*z['toffoli_count'],rel_tol=1e-12):raise ValueError('score formula')
            out[seed]=p
        return out
    a,b=rows(parent),rows(candidate)
    if len(a)<2 or a.keys()!=b.keys():raise ValueError('unmatched seeds')
    reductions={}
    for seed in a:
        x,y=a[seed],b[seed]
        for k in ('score','toffoli_count','value_errors','phase_errors','verified_shots'):
            if x['reference'][k]!=y['reference'][k]:raise ValueError('reference reproducibility')
        if x['tower']['repetition_factor']!=y['tower']['repetition_factor']:raise ValueError('unmatched repetition')
        reductions[seed]=1-y['tower']['score']/x['tower']['score']
    win=all(x>0 for x in reductions.values())
    return {'parent':digest(parent),'candidate':digest(candidate),'spec':list(spec),'matched_seeds':sorted(a),'paired_score_reductions':reductions,'admit_local_research':win,'full_parameter':spec[:3]==(4095,70,12),'competition_promotion':False,'reason':'Requires independent incumbent comparison, competition verifier and leaderboard acceptance'}

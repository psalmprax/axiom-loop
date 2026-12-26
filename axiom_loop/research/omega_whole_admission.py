"""Conservative promotion gate for complete DQI candidates.
A local score component receipt is not a leaderboard score. The baseline
must be evaluated at the same shot budget and RNG seed, and two independent
candidate salts must pass at the full official shot budget.
"""
import hashlib

def effective_seed(r):
    i=r['identity']
    if i.get('seed') is not None:return int(i['seed'])
    h=i['circuit_sha256'];s=i['salt']
    return int(hashlib.sha256((h+s).encode()).hexdigest() if s else h,16)

def admission(assembly,candidate,baseline,*,require_width=899):
    errors=[]
    if not assembly.get('all_sections_verified') or not assembly.get('all_registers_preserved') or not assembly.get('entry_audit','').startswith('PASS '):errors.append('whole-file source/interface verification missing')
    if assembly['width']>require_width:errors.append('whole physical width above target')
    if len(candidate)<2 or len({effective_seed(x) for x in candidate})!=len(candidate):errors.append('two independent candidate seeds required')
    if any(x['identity']['circuit_sha256']!=assembly['candidate_hash'] or x['num_qubits']!=assembly['width'] for x in candidate):errors.append('candidate identity mismatch')
    if any(x['status']!='PASS_OFFICIAL_SCORE_COMPONENTS' or x['verified_shots']!=102400 or x['score'] is None for x in candidate):errors.append('full official shot-budget score components missing')
    pairs=[]
    for x in candidate:
        for y in baseline:
            if y['identity']['circuit_sha256']!=assembly['source_hash']:continue
            if effective_seed(x)!=effective_seed(y):continue
            if any(x['identity'][k]!=y['identity'][k] for k in ('verifier_sha256','kickmix_sha256','batch_size','num_shots')):continue
            if x['verified_shots']!=y['verified_shots'] or not x['score'] or not y['score']:continue
            pairs.append({'candidate_salt':x['identity']['salt'],'candidate_score':x['score'],'baseline_score':y['score'],'strictly_better':x['score']<y['score']})
            break
    if len(pairs)!=len(candidate) or any(not p['strictly_better'] for p in pairs):errors.append('strict matched-score improvement not established on every candidate seed')
    # No claim of Kaggle combined score even when this local gate passes.
    return {'promote_as_local_candidate':not errors,'leaderboard_record_verified':False,'reasons':errors,'paired_comparisons':pairs}

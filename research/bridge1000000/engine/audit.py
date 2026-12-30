"""Streaming complete inventory audit plus independent public-path replay and complete examples."""
from run_cases import *
from collections import Counter
import gzip,json,hashlib,time
from pathlib import Path
R=Path(__file__).parent
def replay_row(row):
    x=row['input'];s=x['spec'];order=x['order'];e=x['edit'];id=row['id'];k=row['domain'];cache=prepare(s,order);family=row['family']
    if row['status']=='pass':
        d=apply_update(cache,e);assert verify_transition(cache,e,d)
        new,_=patch_spec(s,e);f=L.certify(new,order);assert f==d['certificate']
        o=L.direct_oracle(new)if family=='positive_small'else transfer(new,family.split('_',1)[1])
        assert o==f['output'] and digest(f)==row['fresh_certificate_sha256'] and digest(o)==row['output_sha256'] and d['metrics']==row['metrics']
    elif family=='hostile_cache':
        j=(id-640000)%30000-15000;r=hostile(s,order,e,cache,j,id,[])
        assert r['tampered_sha256']==row['tampered_sha256'] and r['attack_refused']
    else:
        try:apply_update(cache,e)
        except Refused as z:assert str(z)==row['reason']
        else:raise AssertionError
def main():
    before=time.time();summary=json.loads((R/'summary.json').read_text());h=hashlib.sha256()
    with (R/'cases.jsonl.gz').open('rb')as f:
        for b in iter(lambda:f.read(4<<20),b''):h.update(b)
    assert h.hexdigest()==summary['cases_sha256']
    seen=set();counts=Counter();families=Counter();metrics=Counter();domains=Counter();by_family={};saved_cases=0;zero_reuse_cases=0;replayed=0;rows=0
    body_hash=hashlib.sha256()
    with gzip.open(R/'cases.jsonl.gz','rt',encoding='utf-8')as f:
        for ln in f:
            body_hash.update(ln.encode('utf-8'));row=json.loads(ln);id=row['id'];assert id==640000+rows;rows+=1;k=row['domain'];assert k==L.DOMAINS[(id-640000)//30000]
            x=row['input'];key=digest({'spec':x['spec'],'edit':x['edit']});assert key not in seen;seen.add(key)
            counts[row['status']]+=1;families[row['family']]+=1;domains[k]+=1
            if row['status']=='pass':
                m=row['metrics'];assert m['rebuilt_nodes']+m['reused_nodes']==m['fresh_nodes'] and m['rebuilt_local_work']+m['saved_local_work']==m['fresh_local_work'] and m['saved_local_work']>=0
                assert row['independent_transition_equal'] and row['independent_oracle_equal'];metrics.update(m);by_family.setdefault(row['family'],Counter()).update(m);saved_cases+=int(m['saved_local_work']>0);zero_reuse_cases+=int(m['reused_nodes']==0)
            elif row['status']=='counterexample':assert row['attack_refused']
            elif row['status']=='refused':assert row['reason']
            else:raise AssertionError(row)
            # Sample every 241st actual row, plus final case. Selection by ID not result.
            if (id-640000)%241==0 or id==819999:replay_row(row);replayed+=1
    assert rows==len(seen)==180000 and dict(counts)==summary['statuses']and dict(families)==summary['families']and dict(metrics)==summary['positive_metrics']
    assert all(v==30000 for v in domains.values())
    ex=json.loads((R/'example-transitions.json').read_text());assert len(ex)==summary['example_transitions']
    for x in ex:
        c,e=x['cache'],x['edit'];assert validate_cache(c)
        if 'transition'in x:
            d=x['transition'];assert verify_transition(c,e,d)and apply_update(c,e)==d
            new,_=patch_spec(c['spec'],e);assert L.certify(new,c['certificate']['order'])==x['fresh_certificate']==d['certificate']
            q=commit_update(c,e,d);assert validate_cache(q)
            try:apply_update(q,e)
            except Refused:pass
            else:raise AssertionError
        elif 'bad_cache'in x:
            assert not validate_cache(x['bad_cache'])
        else:assert not verify_transition(c,e,x['bad_transition'])
    # Two distinct consecutive edits in every domain; old content binding forbidden after each commit.
    transitions=0;r=Random(170382911)
    for k in L.DOMAINS:
        s,order,form=small(k,83,r);cache=prepare(s,order)
        for j in range(2):
            e=edit_for(cache['spec'],k,r);d=apply_update(cache,e);assert verify_transition(cache,e,d)
            new,_=patch_spec(cache['spec'],e);assert L.certify(new,order)==d['certificate']
            cache=commit_update(cache,e,d);assert validate_cache(cache);transitions+=1
            try:apply_update(cache,e)
            except Refused:pass
            else:raise AssertionError
    # Whole-cache version locking also refuses an intervening edit on an unrelated factor.
    s,order,form=small('rational',87,r);c=prepare(s,order);e=edit_for(s,'rational',r)
    e['expected_cache_sha256']=c['cache_sha256']
    while True:
        other=edit_for(s,'rational',r)
        if other['factor']!=e['factor']:break
    q=commit_update(c,other,apply_update(c,other));assert validate_cache(q)
    try:apply_update(q,e)
    except Refused as z:assert str(z)=='stale whole-cache version binding'
    else:raise AssertionError
    res={'stale_whole_cache_version_lock_extra':'pass','serialized_records_inventoried':rows,'unique_graph_edit_inputs':len(seen),'statuses':dict(counts),'all_positive_metrics_recounted':True,'positive_cases_with_strict_local_work_savings':saved_cases,'positive_cases_full_rebuild_no_reuse':zero_reuse_cases,'positive_metrics_by_family':{k:dict(v)for k,v in by_family.items()},'public_path_actual_input_replays':replayed,'complete_examples_replayed':len(ex),'consecutive_accepted_edits_extra':transitions,'stale_previous_edit_every_commit_refused':True,'seconds':time.time()-before,'cases_sha256':summary['cases_sha256'],'uncompressed_jsonl_sha256':body_hash.hexdigest()}
    (R/'audit.json').write_text(json.dumps(res,indent=2)+'\n');print(res,flush=True)
if __name__=='__main__':main()

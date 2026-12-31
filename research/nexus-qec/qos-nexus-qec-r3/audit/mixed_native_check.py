from baseline import *
def main():
 import sys
 track=sys.argv[1] if len(sys.argv)>1 else 'mixed'
 assert track in ('mixed','block')
 d=ROOT/'qos-nexus-qec-r3'/track;r=json.loads((d/'certificate.json').read_text());rows=[]
 for b in 'xz':
    p=d/f'native-{b}.json';q=HERE/f'{track}-replay-{b}.json';a=json.loads(p.read_bytes());x=json.loads(q.read_bytes())
    a.pop('elapsed_ns');p1=a.pop('tile_results');q1=x.pop('tile_rows');req(a==x,'native aggregate mismatch')
    req(len(p1)==len(q1)==len(r['tiles']),'tile count')
    for u,v in zip(p1,q1):
        v['data']=v.pop('data_samples');v['capacity']=v.pop('logical_capacity');req(v.pop('tiles')==1,'one tile')
        req(u==v,'native tile mismatch')
    rows.append(dict(basis=b,producer_sha256=sha(p),independent_sha256=sha(q),actual_data_samples=a['data_samples'],target_read=a['target_read'],logical_capacity=a['logical_capacity'],target_errors=a['target_errors'],padding_errors=a['padding_errors'],all_counts_equal=True))
 out=dict(passed=True,producer_certificate_sha256=sha(d/'certificate.json'),producer_decoder_sha256=sha(d/'decode.cpp'),independent_decoder_sha256=sha(HERE/'native_replay.cpp'),independent_config_sha256=sha(HERE/f'{track}-config.txt'),rows=rows,total_effective_physical_samples=sum(x['actual_data_samples']for x in rows),scope='Exact same-seed native software verification with independent Hankel-rank/linear-system locator, all tile and per-level counts identical. No raw sample transcript hash provided by producer, no physical experiments or rare empirical risk guarantee.')
 (HERE/f'{track}-native-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()

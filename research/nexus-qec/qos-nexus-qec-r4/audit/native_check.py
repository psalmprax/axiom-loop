from verify_baseline import *
def verify(track):
 d=ROOT/'qos-nexus-qec-r4'/track
 rows=[]
 erasure=track in ('erasure','flagpack')
 source=d/('erasure.cpp' if erasure else 'decode.cpp')
 cert=d/('bound.json'if track=='erasure'else 'certificate.json')
 math=HERE/('erasure-bound-independent.json'if track=='erasure'else f'{track}-independent.json')
 m=json.loads(math.read_text());req(m['producer_receipt_sha256']==sha(cert),'math receipt pin')
 for axis in 'xz':
    f=d/f'native-{axis}.json';p=HERE/f'{track}-replay-{axis}.json'
    a=json.loads(f.read_text());b=json.loads(p.read_text())
    if not erasure:
        a.pop('elapsed_ns');p1=a.pop('tile_results');q1=b.pop('tile_rows');req(a==b,'aggregate')
        req(len(p1)==len(q1),'tile count')
        for u,v in zip(p1,q1):
            v['data']=v.pop('data_samples');v['capacity']=v.pop('logical_capacity');req(v.pop('tiles')==1,'one tile')
            req(u==v,'tile per-level counts')
    else:
        req(a==b,'all flag counts and tile outcomes')
    row={'basis':axis,'producer_receipt_sha256':sha(f),'independent_replay_sha256':sha(p),'actual_data_samples':a['data_samples'],'target_read':a['target_read'],'target_errors':a['target_errors'],'padding_errors':a['padding_errors'],'all_counts_equal':True}
    if erasure:
        row.update({k:a[k]for k in ('actual_inner_reject_flags','diagnostic_silent_errors','outer_rejects')})
    rows.append(row)
 result=dict(passed=True,producer_certificate_sha256=sha(cert),producer_decoder_source_sha256=sha(source),independent_decoder_source_sha256=sha(HERE/('erasure_replay.cpp'if erasure else 'native_replay.cpp')),independent_mathematical_receipt_sha256=sha(math),total_effective_data_samples=sum(x['actual_data_samples']for x in rows),rows=rows,scope='Same-seed independent software replay. For erasure, forward syndrome polynomial and independent Hankel rank/linear-system locator derive unknown support, Vandermonde solve determines actual erased symbol values. Flags depend solely on inner syndrome BDD refusal, truth-dependent diagnostics not used by decoder. No physical or live quantum memory validation.')
 if erasure:
    result['independent_control_source_sha256']=sha(HERE/'erasure_controls.cpp');result['independent_control_receipt_sha256']=sha(HERE/'erasure-independent-controls.json')
    result['actual_manifest_sha256']=sha((ROOT/'qos-nexus-qec-r3/block/manifest.txt')if track=='erasure'else d/'manifest.txt')
 (HERE/f'{track}-native-independent.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':
 for tr in sys.argv[1:]:verify(tr)

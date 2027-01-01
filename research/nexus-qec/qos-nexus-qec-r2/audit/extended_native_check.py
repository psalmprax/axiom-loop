"""Bind independent Hankel decoder replay to actual matrix/decoder text."""
import json,hashlib
from pathlib import Path
from baseline import P,sha,require
def main():
 d=P.parent/'extended';source=d/'certificate.json';r=json.loads(source.read_text());rows=[]
 for c in r['components']:
    p=d/(c['tag']+'-matrix.json');m=json.loads(p.read_text());t=d/(c['tag']+'-decoder.txt')
    require(sha(p)==c['matrix_sha256'],'matrix pin')
    stream=iter(map(int,t.read_text().split()));head=[next(stream)for _ in range(5)]
    require(head==[m['n'],m['k'],m['t'],m['m'],m['primitive_polynomial']],'native decoder metadata mismatch')
    for axis in ['logical_X','logical_Z']:
        masks=[int(v,16)for v in m[axis]]
        for j in range(m['n']):
            v=[next(stream)for _ in range(next(stream))]
            require(v==[i for i,x in enumerate(masks)if x>>j&1],'native logical projection mismatch')
    require(next(stream,None)is None,'decoder trailing data')
    rows.append(dict(tag=c['tag'],matrix_sha256=sha(p),decoder_text_sha256=sha(t),logical_projection_rows=2*m['n']))
 native=[]
 for basis in 'xz':
    f=d/f'native-{basis}.json';a=json.loads(f.read_text());q=P/f'extended-replay-{basis}.json';b=json.loads(q.read_text())
    a.pop('elapsed_ns');require(a==b,'independent native replay counts differ')
    native.append(dict(basis=basis,producer_raw_sha256=sha(f),independent_raw_sha256=sha(q),actual_data_samples=b['data_samples'],target_logical_bits_read=b['target_read'],padding=b['logical_capacity']-b['target_read'],target_errors=b['target_errors'],padding_errors=b['padding_errors'],all_level_counts_match=True))
 out=dict(passed=True,schema='qos.nexus.qec.r2.audit-extended-native.v1',problem_id='8c9546f7308bdc546fab8f64d4ff56db38243609dcc6e88772b368eb54f54756',producer_certificate_sha256=sha(source),producer_decoder_source_sha256=sha(d/'decode.cpp'),independent_decoder_source_sha256=sha(P/'extended_replay.cpp'),matrix_projection_checks=rows,native=native,total_data_samples=sum(r['actual_data_samples']for r in native),scope='independent GF Hankel-rank/linear-system locator decoder (not producer Berlekamp-Massey) replays exact same seeded effective-parity samples; all actual level counts, final zero target/padding errors match. No output raw transcript hash was emitted by producer; not independent hardware evidence or empirical rare-event guarantee.')
 (P/'extended-native-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()

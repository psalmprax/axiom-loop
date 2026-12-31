"""Independent R2 pure-BCH candidate recurrence, immutable source pins, and
native artifact accounting. No proposal search or native replay claim here."""
from pathlib import Path
import math,json,sys
from fractions import Fraction
from baseline import P,ROOT,sha,require,F,fixed_tail
sys.path.insert(0,str(ROOT/'qos-nexus-qec/audit'))
from bch_audit import verify_matrix
CAMPAIGN='8c9546f7308bdc546fab8f64d4ff56db38243609dcc6e88772b368eb54f54756'
def main():
 d=P.parent/'bch';rpath=d/'output/bch-r2-receipt.json';r=json.loads(rpath.read_text());old=ROOT/'qos-nexus-qec/rate-bound'
 require(sha(rpath)=='8e9cc7be407dbab0f115f77471695cac412d8e2f2677d929fd0c3f84acdd8a65','sealed producer changed')
 require(r['problem_id']==CAMPAIGN and sha(P.parent/'campaign.json')==r['campaign_sha256'],'campaign pin')
 require(sha(old/'output/rate-bound-receipt.json')==r['parent_sealed_receipt_sha256']=='60087e7d47d051f2bd434d2d884393835df4adaa951499c2bc8287e22cd41967','R1 parent pin')
 for f,h in r['source_sha256'].items():
    p=old/'bch_native.cpp'if f=='native_r1_bch_native.cpp'else d/f;require(sha(p)==h,'actual source code pin '+f)
 for tag,c in r['code_certs'].items():
    mat=old/'output'/(tag+'-matrix.json');tab=old/'output'/(tag+'-table.bin');dp=old/'output'/(tag+'-distance.json')
    require(sha(mat)==c['matrix_sha256'] and sha(tab)==c['table_sha256'] and sha(dp)==c['distance_receipt_sha256'],'matrix/table/distance pins')
    z=verify_matrix(mat);require(z['n']==c['n']and z['k']==c['k']and z['t']==c['t'],'actual APEDP independent matrix proof')
    require(c['correctable_syndromes_verified']==sum(math.comb(c['n'],j)for j in range(c['t']+1)),'table coverage count')
 p=(1-Fraction(998,1000)**14)/2;require(p==F(r['effective_terminal_error_exact']),'effective parity')
 q=p;N=K=D=1;trace=[]
 for tag,l in zip(r['selected_profile'],r['levels']):
    c=r['code_certs'][tag];n,k,t=(c[x]for x in('n','k','t'))
    require(q==F(l['input_marginal_upper']),'recursive input')
    q=fixed_tail(n,t,q,r['exact_rounding_scale']);require(q==F(l['output_marginal_upper']),'outward exact recurrence')
    N*=n;K*=k;D*=2*t+1;require([N,K,N-K]==[l['data_per_aggregate'],l['logical_per_aggregate'],l['independent_checks_per_aggregate']],'inner packing')
    trace.append(str(q))
 width=r['logical_target'];tiles=(width+K-1)//K;physical=tiles*(2*N-K);joint=2*width*q;full=2*tiles*K*q
 require(width==10_000_000 and physical==r['modeled_data_and_syndrome_qubits']and tiles==r['tiles']and tiles*N==r['physical_data']and tiles*(N-K)==r['modeled_syndrome_ancillas']and tiles*K==r['logical_capacity']and D==r['distance_product_lower_bound'],'packing mismatch')
 require(joint==F(r['both_basis_target_union_upper'])and full==F(r['both_basis_full_capacity_union_upper'])and full<=Fraction(1,10**8),'joint/padded target')
 native=[]
 for a in r['native_replays']+[r['adverse_replay']]:
    z=a['result'];name='replay-adverse-x.json'if a==r['adverse_replay']else 'replay-'+z['basis']+'.json';path=d/'output'/name
    require(sha(path)==a['receipt_sha256']and json.loads(path.read_text())==z,'native receipt source mismatch')
    bcurrent=z['tiles']*N;kp=1
    for tag,l in zip(r['selected_profile'],z['levels']):
        c=r['code_certs'][tag];blocks=bcurrent//c['n'];require(bcurrent%c['n']==0 and l['decoded_coordinate_blocks']==blocks and l['output_bits']==blocks*c['k'] and l['syndrome_lookup_misses']<=l['nonzero_input_blocks']<=blocks and l['logical_error_bits']<=l['output_bits'],'native level accounting mismatch')
        bcurrent=l['output_bits']
    require(z['physical_data_bits_sampled']==z['tiles']*N and z['logical_capacity']==bcurrent and z['target_logical_bits_read']<=bcurrent,'native final position accounting')
    if a!=r['adverse_replay']:require(z['tiles']==tiles and z['target_logical_bits_read']==width and z['target_logical_errors']==0 and z['unused_logical_errors']==0,'native expected target/padding zero')
    else:require(z['target_logical_errors']>0,'adverse control did not fail')
    native.append(dict(receipt_sha256=sha(path),basis=z['basis'],tiles=z['tiles'],data_samples=z['physical_data_bits_sampled'],target_logical=z['target_logical_bits_read'],padding=bcurrent-z['target_logical_bits_read'],logical_errors=z['target_logical_errors'],adverse=a==r['adverse_replay']))
 out=dict(passed=True,schema='qos.nexus.qec.r2.audit-pure-bch.v1',problem_id=CAMPAIGN,producer_receipt_sha256=sha(rpath),admission_rows=[dict(label='pure_BCH_31_63_127_127t4',physical=physical,joint_upper=str(joint),padded_upper=str(full),data=tiles*N,padding=tiles*K-width)],layer_uppers=trace,native_receipt_checks=native,scope='independent exact BCH matrix lower distance, prior validated immutable R1 decoder-table pins, exact per-lane binomial recurrence and packing. Native result receipts and shape checked, not independently replayed here. Same fixed-duration destructive endpoint, no active memory/hardware guarantee.')
 (P/'bch-r2-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()

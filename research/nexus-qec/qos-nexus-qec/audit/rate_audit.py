"""Independent exact BCH concatenated destructive-memory probability and packing.
Reviews actual matrix/table pins, witnesses, and all correctable table rows.
"""
import json,hashlib,math,struct
from fractions import Fraction
from pathlib import Path
import numpy as np
from css_verify import P,ROOT,COMMIT,reduce_rows,member,orth,require
from bch_audit import verify_matrix
CAMPAIGN='6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116'
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb')as f:
        for b in iter(lambda:f.read(4<<20),b''):h.update(b)
    return h.hexdigest()
def F(x):return Fraction(x['numerator'],x['denominator'])
def verify_table(path,n,t,H,info):
    with path.open('rb')as f:header=struct.unpack('<III',f.read(12))
    count=sum(math.comb(n,w)for w in range(t+1))
    require(header==(n,t,count)and path.stat().st_size==12+8*count==info['table_bytes'],'table header/byte bounds')
    entries=np.memmap(path,mode='r',dtype='<u4',offset=12,shape=(count,2));cols=np.array([0]+[sum(((h>>j)&1)<<i for i,h in enumerate(H))for j in range(n)],dtype=np.uint32)
    last=-1;weights=np.zeros(t+1,dtype=np.int64)
    for i in range(0,count,500000):
        z=entries[i:min(i+500000,count)];sy=z[:,0];packed=z[:,1]
        require(int(sy[0])>last and bool(np.all(sy[1:]>sy[:-1])),'duplicate/reordered syndrome');last=int(sy[-1])
        actual=np.zeros(len(z),np.uint32);prev=np.zeros(len(z),np.uint32);w=np.zeros(len(z),np.uint8)
        for j in range(t):
            index=(packed>>(7*j))&127;active=index!=0
            require(bool(np.all(index<=n))and bool(np.all((~active)|(index>prev)))and bool(np.all((~active)|(w==j))),'invalid packed support')
            actual^=cols[index];prev=np.where(active,index,prev);w+=active
        require(bool(np.all(packed>>(7*t)==0))and bool(np.all(actual==sy)),'actual syndrome mismatch')
        weights+=np.bincount(w,minlength=t+1)
    require(list(map(int,weights))==[math.comb(n,w)for w in range(t+1)],'incomplete mask coverage')
    return count
def main():
    directory=P.parent/'rate-bound/output';pr=directory/'rate-bound-receipt.json';r=json.loads(pr.read_text())
    require(r['problem_id']==CAMPAIGN and r['campaign_sha256']==sha(P.parent/'campaign.json'),'campaign mismatch')
    p=(1-Fraction(998,1000)**14)/2;require(p==F(r['effective_terminal_bit_error_exact']),'wrong parity accumulation')
    require(r['native_sampling_threshold_u64']==(p.numerator*(1<<64))//p.denominator,'wrong native threshold')
    scale=r['rounding_scale'];require(type(scale)is int and scale>=10**60,'scale')
    codes={};rows=[]
    for tag,a in r['code_certs'].items():
        mat=directory/(tag+'-matrix.json');tab=directory/(tag+'-table.bin');dp=directory/(tag+'-distance.json')
        require(sha(mat)==a['matrix_sha256'] and sha(tab)==a['table_sha256'] and sha(dp)==a['distance_receipt_sha256'],'certificate source pin')
        m=json.loads(mat.read_text());n,k,t=m['n'],m['k'],m['t'];H=[int(x,16)for x in m['H']]
        # Re-prove actual source matrices, not producer verdict strings.
        check=verify_matrix(mat);require(check['n']==n and check['k']==k,'matrix proof identity')
        wit=sum(1<<j for j in a['distance_witness_zero_based'])
        require(wit.bit_count()==2*t+1 and orth(wit,H)and not member(wit,reduce_rows(H)),'distance witness logical failure')
        c=verify_table(tab,n,t,H,a);require(c==a['correctable_syndromes_verified'],'table count claim')
        codes[tag]=dict(n=n,k=k,t=t)
        rows.append(dict(tag=tag,n=n,k=k,distance=2*t+1,source_sha256=sha(mat),table_sha256=sha(tab),actual_all_correctable_table_rows_checked=c,logical_witness=wit))
    admissions=[];profiles=[]
    for prof in r['profiles']:
        q=p;N=K=1;D=1;layer=[]
        for tag,l in zip(prof['tags'],prof['levels']):
            c=codes[tag];n,k,t=(c[x]for x in('n','k','t'))
            require(q==F(l['input_marginal_upper']),'recursive input discrepancy')
            # Exact binomial upper tail on independent corresponding lanes
            # from distinct inner blocks; no within-block independence needed.
            a,b=q.numerator,q.denominator
            term=sum(math.comb(n,j)*a**j*(b-a)**(n-j)for j in range(t+1,n+1));den=b**n
            q=Fraction((term*scale+den-1)//den,scale)
            require(q==F(l['output_marginal_upper']),'tail outward rounding mismatch')
            N*=n;K*=k;D*=2*t+1
            require(N==l['data_per_aggregate']and K==l['logical_per_aggregate']and N-K==l['independent_checks_per_aggregate'],'recursive accounting')
            layer.append(str(q))
        width=prof['logical_target'];tiles=(width+K-1)//K;physical=tiles*(2*N-K);union=2*width*q;full=2*tiles*K*q
        require(width==10_000_000 and tiles==prof['tiles']and tiles*N==prof['physical_data']and tiles*(N-K)==prof['modeled_syndrome_ancillas']and physical==prof['modeled_data_and_syndrome_qubits']and tiles*K==prof['logical_capacity']and D==prof['distance_product_lower_bound'],'physical/packing mismatch')
        require(union==F(prof['both_basis_target_union_upper'])and full==F(prof['both_basis_full_capacity_union_upper'])and union<Fraction(1,2000),'union upper mismatch')
        admissions.append(dict(label=prof['name'],physical=physical,joint_upper=str(union),joint_upper_rational=dict(numerator=union.numerator,denominator=union.denominator,type='rational'),strictly_below_target=True))
        profiles.append(dict(name=prof['name'],tags=prof['tags'],layer_uppers=layer,data=tiles*N,logical_capacity=tiles*K,data_and_one_per_check=physical,distance_product_lower=D,joint_full_capacity=str(full),scope='13 independent data-noise windows and final readout flip, destructive separate-basis decode; intermediate check outcomes ignored; no active repeated correction/general live-state or nonzero gates/reset contract'))
    # Actual native receipt metadata (not rerunning native random sampler here).
    for basis in 'xz':
        o=json.loads((directory/f'mixed-10m-{basis}.json').read_text())
        require(o['passed']is True and o['sample_threshold_u64']==r['native_sampling_threshold_u64']and o['target_logical_bits_read']==10_000_000 and o['basis']==basis,'native receipt mismatch')
        prof=next(x for x in profiles if x['name']==r['selected_profile'])
        require(o['physical_data_bits_sampled']==prof['data']and o['logical_capacity']==prof['logical_capacity'],'native resource mismatch')
    # Actual source-bound 13-round separate basis memory circuit has 13
    # relevant data flips and one terminal readout flip for each data wire.
    from r3_bound import graph
    import collections
    terminal=[]
    for basis in 'xz':
        c,_,_,_,_=graph(basis,13);data=set();events=collections.Counter()
        for inst in c.flattened():
            if inst.name in ('M','MX'):data.update(t.value for t in inst.targets_copy())
            if inst.name==('Z_ERROR'if basis=='x'else'X_ERROR'):
                for target in inst.targets_copy():events[target.value]+=1
        hist=dict(collections.Counter(events[q]for q in data));require(hist=={14:169},'source terminal location mismatch')
        terminal.append(dict(basis=basis,data_qubits=len(data),relevant_noise_location_histogram=hist))
    ans=dict(r3_source_relevant_terminal_fault_locations=terminal,passed=True,problem_id=CAMPAIGN,apedp_commit=COMMIT,producer_receipt_sha256=sha(pr),admission_rows=admissions,code_checks=rows,profiles=profiles,actual_correctable_table_rows_checked=sum(x['actual_all_correctable_table_rows_checked']for x in rows),scope='rigorous fixed-duration destructive endpoint memory with independent data+final readout, ideal controls/reset, no extraction readout use. Separate route from R3 active randomized matching, no claim rounds=code-distance or real gate-fault tolerance. Per-lane union, no independence assumed among output lanes.')
    (P/'rate-independent.json').write_text(json.dumps(ans,indent=2));print(json.dumps({k:v for k,v in ans.items()if k not in('profiles','code_checks')}))
if __name__=='__main__':main()

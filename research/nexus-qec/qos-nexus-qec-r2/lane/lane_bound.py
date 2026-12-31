"""Actual first-level decoder residual-lane risk and rigorous concatenation bound."""
import json,hashlib,itertools,struct,math
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'qos-nexus-qec/rate-bound'
PINS={'bch_native.cpp':'f508dda868db73914d35f48f0488c9c5d3e1bf6ffd0afd283c21faac0170d680',
 'output/rate-bound-receipt.json':'60087e7d47d051f2bd434d2d884393835df4adaa951499c2bc8287e22cd41967',
 'output/n31-t2-matrix.json':'720328e379424e8eda635e3c97492ef755db980e97b9583d57c47f84ef951f30',
 'output/n31-t2-decoder.txt':'607244027b61aa8c7664a1f823728c03f3b6702d6711bf64d3413728905de585',
 'output/n31-t2-table.bin':'e8589cfc5251ae2b47c2b4b1f2b15489b23fc4c72f16300c9f3db749f8dd79d9'}
S=10**80
def sha(x):return hashlib.sha256(Path(x).read_bytes()).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def rat(x):return {'numerator':x.numerator,'denominator':x.denominator}
def ceil(q):return (q.numerator*S+q.denominator-1)//q.denominator
def dec(q):return f'{q//S}.{q%S:080d}'
def tail(q,n,t):
    # q integer upper numerator over S; monotone binomial tail.
    den=S**n;num=den-sum(math.comb(n,w)*q**w*(S-q)**(n-w) for w in range(t+1))
    return (num*S+den-1)//den
def independent_hist():
    m=json.loads((BASE/'output/n31-t2-matrix.json').read_text())
    H=[int(h,16) for h in m['H']]
    L=[int(h,16) for h in m['logical_X']+m['logical_Z']]
    n=31;k=11;t=2
    # Independently derive syndrome and logical maps from row-pair dot products.
    col=[sum(((h>>j)&1)<<i for i,h in enumerate(H)) for j in range(n)]
    logical=[sum(((h>>j)&1)<<i for i,h in enumerate(L)) for j in range(n)]
    if col!=m['columns']:raise ValueError('column mismatch')
    corrections={};expected={}
    for w in range(t+1):
        for inds in itertools.combinations(range(n),w):
            synd=0;log=0;packed=0
            for i,j in enumerate(inds):
                synd^=col[j];log^=logical[j];packed|=(j+1)<<(7*i)
            if synd in corrections:raise ValueError('ambiguous correctable syndrome')
            corrections[synd]=log;expected[synd]=packed
    # Exact same table bytes as actual parent decoder, independent regen.
    raw=(BASE/'output/n31-t2-table.bin').read_bytes()
    rebuilt=struct.pack('<III',n,t,len(expected))+b''.join(struct.pack('<II',s,p) for s,p in sorted(expected.items()))
    if raw!=rebuilt:raise ValueError('native table mismatch')
    rows=[]
    for w in range(7):
        counts=[0]*(2*k);miss=0;cases=0
        for inds in itertools.combinations(range(n),w):
            s=0;l=0
            for j in inds:s^=col[j];l^=logical[j]
            if s in corrections:l^=corrections[s]
            else:miss+=1
            cases+=1
            while l:
                bit=l&-l;counts[bit.bit_length()-1]+=1;l^=bit
        rows.append({'weight':w,'cases':cases,'misses':miss,'x':counts[:k],'z':counts[k:]})
    return {'n':n,'k':k,'t':t,'rows':rows}
def certificate(hist,parent):
    n,k=31,11
    if hist['n']!=n or hist['k']!=k or hist['t']!=2 or len(hist['rows'])!=7:raise ValueError('unsupported histogram')
    for w,row in enumerate(hist['rows']):
        if row['weight']!=w or row['cases']!=math.comb(n,w) or any(type(v)!=int or not 0<=v<=row['cases'] for b in 'xz' for v in row[b]) or any(len(row[b])!=k for b in 'xz') or (w<=2 and any(row[b][i] for b in 'xz' for i in range(k))):
            raise ValueError('invalid histogram')
    if parent['profiles'][0]['tags']!=['n31-t2','n63-t3','n127-t4','n127-t3'] or parent['profiles'][0]['modeled_data_and_syndrome_qubits']!=367244874:
        raise ValueError('parent profile changed')
    p=Fraction(1,2)*(1-Fraction(998,1000)**14)
    perweight=[p**w*(1-p)**(n-w) for w in range(n+1)]
    residue=1-sum(math.comb(n,w)*perweight[w] for w in range(7))
    assert residue==sum(math.comb(n,w)*perweight[w] for w in range(7,n+1))
    q_by_basis={}
    for b in 'xz':
        ls=[]
        for j in range(k):
            low=sum(row[b][j]*perweight[row['weight']] for row in hist['rows'])
            upper=low+residue
            # Subsequent corresponding lanes may be correlated within a block,
            # but disjoint physical inner blocks independent. Their per-lane
            # inputs i.i.d. (deterministic same decoder/noise) or independent
            # with individually bounded probabilities. Use monotone block tail.
            cur=ceil(upper);qlevels=[cur]
            for nn,tt in ((63,3),(127,4),(127,3)):
                cur=tail(cur,nn,tt);qlevels.append(cur)
            ls.append({'lane':j,'first_lower':rat(low),'first_upper':rat(upper),'levels_upward_decimal':[dec(i) for i in qlevels],'final_upper':rat(Fraction(cur,S))})
        q_by_basis[b]=ls
    p1=parent['profiles'][0]
    capacity=p1['logical_capacity'];target=p1['logical_target']
    # Conservative union of each basis' worst logical lane; exact same target.
    worst={b:max(Fraction(r['final_upper']['numerator'],r['final_upper']['denominator']) for r in rows) for b,rows in q_by_basis.items()}
    uniform=target*sum(worst.values())
    # Tighter lane-aware target sum: actual native ordering replaces j by j*k_out+l.
    # After all levels, 27*71*85 output lanes share each first-level logical lane.
    per_first=27*71*85
    assert per_first*11==p1['levels'][-1]['logical_per_aggregate']
    tiles=p1['tiles'];remaining=target
    refined=Fraction(0)
    for tile in range(tiles):
        for j in range(k):
            count=min(max(remaining,0),per_first);remaining-=count
            refined+=count*sum(Fraction(q_by_basis[b][j]['final_upper']['numerator'],q_by_basis[b][j]['final_upper']['denominator']) for b in 'xz')
    assert remaining==0 and refined<=uniform
    old=Fraction(p1['both_basis_target_union_upper']['numerator'],p1['both_basis_target_union_upper']['denominator'])
    return {'passed':uniform<=Fraction(1,10**8),'scope':'same fixed-duration destructive endpoint decoder, unchanged matrices, unchanged footprint, independent ideal p=1/1000 13 rounds plus final readout; no gate or reset fault guarantee',
        'r1_parent_sha256':PINS['output/rate-bound-receipt.json'],'source_pins':PINS,
        'actual_error_subsets_enumerated':sum(r['cases'] for r in hist['rows']),
        'analytical_error_subsets_covered':2**31,'first_level_residual_tail_probability':rat(residue),
        'first_level_histogram':hist,'basis_lane_bounds':q_by_basis,
        'r1_joint_target_bound':rat(old),'joint_worst_lane_bound':rat(uniform),'joint_actual_selected_lane_bound':rat(refined),
        'joint_full_padded_capacity_worst_lane_bound':rat(capacity*sum(worst.values())),
        'target':rat(Fraction(1,10**8)),'physical_footprint':p1['modeled_data_and_syndrome_qubits'],'logical_target':target,
        'first_lane_order':'native decode j*k_out+l, fixed ordering preserved',
        'new_native_shots':0,'decoder_changed':False}
def recompute():
    for path,pin in PINS.items():
        if sha(BASE/path)!=pin:raise ValueError('source changed')
    p=Path(__file__).parent
    hist=independent_hist();native=json.loads((p/'native-hist.json').read_text())
    if native!=hist:raise ValueError('independent histogram mismatch')
    out=certificate(hist,json.loads((BASE/'output/rate-bound-receipt.json').read_text()))
    out['native_hist_sha256']=sha(p/'native-hist.json')
    out['independent_exact_histogram_match']=True
    return out
def verify_receipt(path):
    out=recompute()
    if json.loads(Path(path).read_text())!=out:raise ValueError('receipt mismatch')
    return True
def run():
    out=recompute();p=Path(__file__).parent
    (p/'receipt.json').write_bytes(canon(out)+b'\n')
    print('subsets',out['actual_error_subsets_enumerated'])
    for k in ('r1_joint_target_bound','joint_worst_lane_bound','joint_actual_selected_lane_bound','target'):
        print(k,float(Fraction(out[k]['numerator'],out[k]['denominator'])))
    print('max first marginal',max(float(Fraction(r['first_upper']['numerator'],r['first_upper']['denominator'])) for rows in out['basis_lane_bounds'].values() for r in rows))
    print('passed',out['passed'])
if __name__=='__main__':run()

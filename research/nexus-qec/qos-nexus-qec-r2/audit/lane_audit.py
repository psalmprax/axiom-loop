"""Independent vectorized first-level exact decoder histogram and lane bound.
No import of lane producer or native enumeration source; independent row-dot
syndrome arrays and arbitrary residual Pauli mask projection.
"""
import json,sys,itertools,struct,math
from fractions import Fraction
from pathlib import Path
import numpy as np
from baseline import P,ROOT,sha,require,fixed_tail
CAMPAIGN='8c9546f7308bdc546fab8f64d4ff56db38243609dcc6e88772b368eb54f54756'
S=10**80
def F(x):return Fraction(x['numerator'],x['denominator'])
def up(x):return Fraction((x.numerator*S+x.denominator-1)//x.denominator,S)
def main():
    directory=P.parent/'lane';path=directory/'receipt.json';r=json.loads(path.read_text())
    base=ROOT/'qos-nexus-qec/rate-bound'
    for f,h in r['source_pins'].items():require(sha(base/f)==h,'lane source pin mismatch')
    require(sha(directory/'native-hist.json')==r['native_hist_sha256'],'native histogram SHA mismatch')
    parent=json.loads((base/'output/rate-bound-receipt.json').read_text());m=json.loads((base/'output/n31-t2-matrix.json').read_text());n,k,t=m['n'],m['k'],m['t']
    require((n,k,t)==(31,11,2),'matrix scope')
    H=[int(x,16)for x in m['H']];L=[int(x,16)for x in m['logical_X']+m['logical_Z']]
    # Build vectorized parity syndrome for every mask using row-dot parity
    # rather than proposer per-bit column accumulation.
    def syn(x):
        a=np.zeros(len(x),dtype=np.uint32)
        for i,row in enumerate(H):a|=(np.bitwise_count(x&np.uint32(row)).astype(np.uint32)&1)<<i
        return a
    masks=np.array([sum(1<<j for j in c)for w in range(t+1)for c in itertools.combinations(range(n),w)],dtype=np.uint32)
    ss=syn(masks);require(len(set(map(int,ss)))==len(masks),'nonunique correctable syndrome')
    corrections=np.zeros(1<<len(H),dtype=np.uint32);found=np.zeros(len(corrections),dtype=bool)
    corrections[ss]=masks;found[ss]=True
    # Independently parse actual native binary table, decode all packed masks
    # and compare each syndrome mapping.
    raw=(base/'output/n31-t2-table.bin').read_bytes();head=struct.unpack_from('<III',raw);require(head==(n,t,len(masks)),'native header')
    pairs=np.frombuffer(raw,offset=12,dtype='<u4').reshape(-1,2)
    require(len(pairs)==len(masks)and bool(np.all(pairs[1:,0]>pairs[:-1,0])),'native syndrome ordering')
    for s,b in pairs:
        s,b=int(s),int(b);pos=[]
        while b:pos.append((b&127)-1);b>>=7
        require(len(set(pos))==len(pos)and len(pos)<=t and all(0<=j<n for j in pos)and int(corrections[s])==sum(1<<j for j in pos)and found[s],'native correction mapping')
    rows=[]
    for w in range(7):
        a=np.fromiter((sum(1<<j for j in c)for c in itertools.combinations(range(n),w)),dtype=np.uint32,count=math.comb(n,w))
        sy=syn(a);res=a^corrections[sy];counts=[int((np.bitwise_count(res&np.uint32(l))%2).sum())for l in L]
        rows.append(dict(weight=w,cases=len(a),misses=int((~found[sy]).sum()),x=counts[:k],z=counts[k:]))
    hist=dict(n=n,k=k,t=t,rows=rows)
    require(hist==r['first_level_histogram']==json.loads((directory/'native-hist.json').read_text()),'independent actual histogram differs')
    p=(1-Fraction(998,1000)**14)/2
    tail=sum(math.comb(n,w)*p**w*(1-p)**(n-w)for w in range(7,n+1))
    require(tail==F(r['first_level_residual_tail_probability']),'residual tail mismatch')
    upper={}
    for b in 'xz':
        v=[]
        for j in range(k):
            q0=sum(row[b][j]*p**row['weight']*(1-p)**(n-row['weight'])for row in rows)
            q1=q0+tail;rec=r['basis_lane_bounds'][b][j]
            require(rec['lane']==j and F(rec['first_lower'])==q0 and F(rec['first_upper'])==q1,'first lane bound mismatch')
            q=up(q1);trace=[q]
            for nn,tt in ((63,3),(127,4),(127,3)):
                q=fixed_tail(nn,tt,q,S);trace.append(q)
            require([Fraction(i)for i in rec['levels_upward_decimal']]==trace and q==F(rec['final_upper']),'lane-specific exact recurrence mismatch')
            v.append(q)
        upper[b]=v
    prof=parent['profiles'][0]
    width=prof['logical_target'];capacity=prof['logical_capacity'];tiles=prof['tiles'];per_lane=27*71*85;block=per_lane*k
    require(width==10_000_000 and block*tiles==capacity and r['physical_footprint']==prof['modeled_data_and_syndrome_qubits'],'profile packing')
    # Actual native ordering j*k_out+l. Independently count first-lane label
    # occupancy in target prefix by quotient/remainders of full block groups,
    # instead of producer iterative subtraction.
    full,rem=divmod(width,block);counts=[full*per_lane+max(0,min(per_lane,rem-j*per_lane))for j in range(k)]
    require(sum(counts)==width and full<=tiles,'logical prefix padding mismatch')
    total=sum(counts[j]*(upper['x'][j]+upper['z'][j])for j in range(k))
    worst=width*(max(upper['x'])+max(upper['z']))
    padded=capacity*(max(upper['x'])+max(upper['z']))
    require(total==F(r['joint_actual_selected_lane_bound'])and worst==F(r['joint_worst_lane_bound'])and padded==F(r['joint_full_padded_capacity_worst_lane_bound'])and worst<=Fraction(1,10**8),'weighted lane bound mismatch')
    out=dict(passed=True,schema='qos.nexus.qec.r2.audit-lane.v1',problem_id=CAMPAIGN,producer_receipt_sha256=sha(path),independently_exact_error_subsets=sum(x['cases']for x in rows),analytic_total_supports=1<<n,actual_native_table_rows=len(pairs),histogram_verified=True,per_first_lane_target_counts=counts,target_padding=capacity-width,actual_selected_lane_joint_upper=str(total),worst_lane_joint_upper=str(worst),full_padded_worst_lane_joint_upper=str(padded),selected_joint_decimal=f'{float(total):.17g}',worst_joint_decimal=f'{float(worst):.17g}',physical=r['physical_footprint'],admission_rows=[dict(label='R1_lane_refined_same_decoder',physical=r['physical_footprint'],joint_upper=str(total))],scope='unchanged decoder and code matrices; first-layer histogram exact for weight<=6, all remaining errors bounded by their full probability. Later each corresponding logical lane across disjoint inner blocks is independent, no within-block independence assumed. Target order j*k_out+l and actual prefix weighted union verified; no new native shots or general gate noise.')
    (P/'lane-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()

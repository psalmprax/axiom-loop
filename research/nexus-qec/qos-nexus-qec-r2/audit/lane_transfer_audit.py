"""Dependent hybrid lane-transfer certificate audit, exact source pins."""
import json,sys,math
from fractions import Fraction
from baseline import P,ROOT,sha,require,F,fixed_tail
sys.path.insert(0,str(ROOT/'qos-nexus-qec/audit'))
from bch_audit import verify_matrix
from css_verify import verify as css_verify,reduce_rows,member
def main():
 d=P.parent/'geometry';path=d/'lane-transfer.json';r=json.loads(path.read_text());sel=r['selected']
 lane=P.parent/'lane/receipt.json';a=json.loads(lane.read_text());ind=json.loads((P/'lane-independent.json').read_text())
 require(sha(lane)==r['source_lane_receipt_sha256']==ind['producer_receipt_sha256']and ind['passed'] is True,'independent first-level lane receipt mismatch')
 scale=r['scale'];q=[max(F(x['first_upper'])for x in a['basis_lane_bounds'][b])for b in 'xz']
 q=[Fraction((v.numerator*scale+v.denominator-1)//v.denominator,scale)for v in q]
 require(q==[Fraction(x,scale)for x in r['first_lane_worst_upward']],'first axis marginal bound mismatch')
 codes=[];N=K=1;D=[1,1]
 for i,c in enumerate(sel['types']):
    if c['kind']=='bch':
        p=ROOT/'qos-nexus-qec/rate-bound/output'/(c['name']+'-matrix.json');z=verify_matrix(p);require([z['n'],z['k'],z['t'],z['t']]==[c['n'],c['k'],c['tx'],c['tz']],'BCH matrix identity')
    else:
        p=ROOT/'qos-nexus-qec/geometry/gauged-matrices.json';m=json.loads(p.read_text())['base'][c['name']];z=css_verify(m['n'],m['sx'],m['sz'],m['k'],3);require([m['n'],m['k'],1,1]==[c['n'],c['k'],c['tx'],c['tz']],'Hamming matrix identity')
        original=json.loads((ROOT/'qos-nexus-qec/geometry/matrices.json').read_text())['base'][c['name']]
        require(original['sx']==m['sx'] and original['sz']==m['sz'],'Hamming stabilizers changed')
        for H,L in [('sx','lx'),('sz','lz')]:
            b=reduce_rows(m[H]);require(all(member(x^y,b)for x,y in zip(original[L],m[L])),'Hamming logical gauge changed label')
    n,k=c['n'],c['k'];N*=n;K*=k;D[0]*=2*c['tx']+1;D[1]*=2*c['tz']+1
    if i:
        def moment(v,t):
            # Independently reproduce declared monotone tail policy: exact
            # small rows, or min factorial moment and upward-rounded geometric
            # tail from mode-monotone term ratio. No producer function imported.
            if n<=255 and n*v>Fraction(1,100):return fixed_tail(n,t,v,scale)
            j=t+1;w=min(Fraction(1),math.comb(n,j)*v**j)
            ceil=lambda z:Fraction((z.numerator*scale+z.denominator-1)//z.denominator,scale)
            u=ceil(w)
            if n*v<=Fraction(1,10000):return u
            rr=Fraction(n-j,j+1)*v/(1-v)
            if rr>=1:return u
            power=Fraction(1);b=1-v;e=n-j
            while e:
                if e%2:power=ceil(power*b)
                e//=2
                if e:b=ceil(b*b)
            first=ceil(math.comb(n,j)*v**j*power)
            return min(u,ceil(first/(1-rr)),Fraction(1))
        q=[moment(v,t)for t,v in zip([c['tx'],c['tz']],q)]
    codes.append(dict(code=c['name'],matrix_file_sha256=sha(p),x_upper=str(q[0]),z_upper=str(q[1])))
 width=10_000_000;blocks=(width+K-1)//K;physical=blocks*(2*N-K);full=blocks*K*sum(q)
 require([N,K,blocks,blocks*N,blocks*(N-K),physical,D]==[sel[k]for k in('block_n','block_k','blocks','data','ancilla','total','distance_lower')],'hybrid lane transfer packing')
 require(q==[Fraction(x,scale)for x in sel['axis_scaled']]and full==Fraction(sel['joint_scaled'],scale)and full<=Fraction(1,10**8),'full padded bound mismatch')
 out=dict(passed=True,schema='qos.nexus.qec.r2.audit-lane-transfer.v1',problem_id='8c9546f7308bdc546fab8f64d4ff56db38243609dcc6e88772b368eb54f54756',producer_receipt_sha256=sha(path),independent_parent_lane_sha256=sha(P/'lane-independent.json'),code_trace=codes,admission_rows=[dict(label='lane_transfer_hybrid',physical=physical,data=blocks*N,padding=blocks*K-width,logical_capacity=blocks*K,joint_upper=str(full),joint_upper_decimal=f'{float(full):.17g}',union_includes_all_padding=True)],scope='dependent transfer of independently audited exact first-layer marginal bounds; subsequent exact/ratio-geometric/factorial-moment monotone tail bound, full padded lane union, no assumption of within-block independence. Same ideal fixed-duration endpoint, no full new native replay or live-state/gate noise claim.')
 (P/'lane-transfer-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out['admission_rows']))
if __name__=='__main__':main()

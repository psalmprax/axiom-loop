"""Audit producer-selected R2 mixed geometry candidates, not a search."""
from pathlib import Path
import sys,json,hashlib,math
from fractions import Fraction
from baseline import P,ROOT,sha,require,F,fixed_tail
sys.path.insert(0,str(ROOT/'qos-nexus-qec/audit'))
from css_verify import verify as css_verify,hamming
from bch_audit import verify_matrix
from geometry_audit import lower_mitm,pairs
def main():
    source=P.parent/'geometry/search.json';r=json.loads(source.read_text())
    target=Fraction(r['target']);p=Fraction(r['physical_p']);scale=r['scale'];require(target==Fraction(1,10**8)and p==(1-Fraction(998,1000)**14)/2,'contract mismatch')
    codes={c['name']:c for c in r['codes']};base=json.loads((ROOT/'qos-nexus-qec/geometry/matrices.json').read_text())['base'];checked={}
    def proof(name):
        if name in checked:return checked[name]
        c=codes[name]
        if c['kind']=='hamming':
            m=int(name[1:]);n,hx,hz,k,d=hamming(m);z=css_verify(n,hx,hz,k,d);require([n,k,d]==[c['n'],c['k'],3],'hamming metadata')
            out=dict(n=n,k=k,tx=1,tz=1,proof='APEDP rank/symplectic, independently exact CSS distance',matrix_sha256=z['code_sha256'])
        elif c['kind']=='bch':
            z=verify_matrix(ROOT/'qos-nexus-qec/rate-bound/output'/(name+'-matrix.json'));require([z['n'],z['k'],z['t']]==[c['n'],c['k'],c['tx']],'BCH metadata')
            out=dict(n=z['n'],k=z['k'],tx=z['t'],tz=z['t'],proof='pinned APEDP field, consecutive BCH root Vandermonde',matrix_sha256=z['raw_sha256'])
        else:
            require(name=='GTC-k16','unknown GTC code');g=base[name];z=pairs(g);a=lower_mitm(g['n'],g['sz'],g['sx'],4);b=lower_mitm(g['n'],g['sx'],g['sz'],3)
            require(a['lower']>=9 and b['lower']>=7,'GTC lower mismatch')
            out=dict(n=g['n'],k=g['k'],tx=4,tz=3,proof='pinned APEDP rank/symplectic, independent complete half-support collision search',matrix_sha256=z['matrix_sha256'])
        require(out['n']==c['n']and out['k']==c['k']and out['tx']==c['tx']and out['tz']==c['tz'],'matrix metadata mismatch')
        checked[name]=out;return out
    def audit(row,label):
        qx=qz=Fraction((p.numerator*scale+p.denominator-1)//p.denominator,scale);n=k=1;D=[1,1]
        trace=[]
        for i,name in enumerate(row['sequence']):
            c=proof(name);n*=c['n'];k*=c['k'];D[0]*=2*c['tx']+1;D[1]*=2*c['tz']+1
            def step(q,t):
                nn=c['n']
                if nn<=255 and (i==0 or nn*q>Fraction(1,100)):return fixed_tail(nn,t,q,scale)
                j=t+1;z=min(Fraction(1),math.comb(nn,j)*q**j)
                ceil=lambda z:Fraction((z.numerator*scale+z.denominator-1)//z.denominator,scale)
                u=ceil(z)
                if nn*q<=Fraction(1,10000):return u
                rr=Fraction(nn-j,j+1)*q/(1-q)
                if rr>=1:return u
                power=Fraction(1);b=1-q;e=nn-j
                while e:
                    if e%2:power=ceil(power*b)
                    e//=2
                    if e:b=ceil(b*b)
                first=ceil(math.comb(nn,j)*q**j*power)
                return min(u,ceil(first/(1-rr)),Fraction(1))
            qx,qz=step(qx,c['tx']),step(qz,c['tz'])
            trace.append(dict(code=name,x_upper=str(qx),z_upper=str(qz)))
        logical=10_000_000;blocks=(logical+k-1)//k;data=n*blocks;anc=(n-k)*blocks;u=min(Fraction(1),blocks*(qx+qz))
        require([n,k,blocks,data,anc,data+anc,D]==[row[x]for x in ('block_n','block_k','blocks','data','ancilla','total','distance_lower')],'hybrid packing')
        require([qx,qz]==[Fraction(x,scale)for x in row['axis_scaled']]and u==Fraction(row['joint_scaled'],scale)and u<=target,'hybrid exact bound mismatch')
        return dict(label=label,sequence=row['sequence'],physical=data+anc,data=data,one_ancilla_per_check=anc,blocks=blocks,logical_capacity=k*blocks,padding=k*blocks-logical,joint_upper=str(u),joint_upper_decimal=f'{float(u):.17g}',distance_lower=D,layer_trace=trace,below_target=True)
    rows=[audit(r['best'][0],'best_hybrid'),audit(r['strict_gtc'][0],'best_strict_gtc')]
    out=dict(passed=True,schema='qos.nexus.qec.r2.audit-hybrid.v1',problem_id='8c9546f7308bdc546fab8f64d4ff56db38243609dcc6e88772b368eb54f54756',source_raw_sha256=sha(source),admission_rows=rows,code_proofs=checked,scope='whole-block any-axis event induction, separate axes and full independent inner blocks; no independence assumed among outputs; same ideal final destructive endpoint parity model, not active repeated correction/general quantum gates')
    (P/'hybrid-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(rows))
if __name__=='__main__':main()

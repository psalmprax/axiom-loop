from pathlib import Path
import sys,json,hashlib,math
from fractions import Fraction
D=Path(__file__).parent;R=D.parent.parent
sys.path.insert(0,str(R/'qos-nexus-qec/rate-bound'))
import bch_codes as bch
bch.PRIMITIVE.update({4:0x13,8:0x11d,9:0x211})
SEQ=[(9,15),(9,13),(6,1)]; N=10_000_000; S=10**100

def ceil(x):return (x.numerator*S+x.denominator-1)//x.denominator
def tail(x,n,t):
 den=S**n;num=den-sum(math.comb(n,j)*x**j*(S-x)**(n-j) for j in range(t+1));return (num*S+den-1)//den
def rat(x):return {'type':'rational','numerator':x.numerator,'denominator':x.denominator}
def main():
 p0=(1-Fraction(998,1000)**14)/2; q=ceil(p0);n=k=1;rows=[];Xsum=Zsum=Xmax=Zmax=1;cx=maxcheck=0
 for m,t in SEQ:
  x=bch.code(m,t);tag=f'n{x["n"]}-t{t}';path=D/(tag+'-matrix.json');path.write_bytes(bch.canonical(x))
  # Native input: coordinate powers, transposed logical masks expressed as individual bit positions.
  with (D/(tag+'-decoder.txt')).open('w') as f:
   f.write(f'{x["n"]} {x["k"]} {t} {m} {x["primitive_polynomial"]}\n')
   for key in ('logical_X','logical_Z'):
    masks=[int(v,16) for v in x[key]]
    for i in range(x['n']):
     ls=[j for j,v in enumerate(masks) if v>>i&1];f.write(str(len(ls))+' '+' '.join(map(str,ls))+'\n')
  inp=q;q=tail(q,x['n'],t);cx=x['n']*cx+sum(x['H_row_weights'])*(Xsum+Zsum);maxcheck=max(maxcheck,max(x['H_row_weights'])*max(Xmax,Zmax));Xsum*=sum(x['logical_X_weights']);Zsum*=sum(x['logical_Z_weights']);Xmax*=max(x['logical_X_weights']);Zmax*=max(x['logical_Z_weights']);n*=x['n'];k*=x['k']
  rows.append({'tag':tag,'n':x['n'],'k':x['k'],'t':t,'distance_lower':2*t+1,'matrix_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'input_upper':rat(Fraction(inp,S)),'output_upper':rat(Fraction(q,S)),'n_product':n,'k_product':k,'independent_checks':n-k})
  print(tag,x['k'],float(Fraction(q,S)),flush=True)
 tiles=(N+k-1)//k;capacity=tiles*k;data=tiles*n;anc=data-capacity;upper=Fraction(2*N*q,S);full=Fraction(2*capacity*q,S)
 result={'passed':True,'scope':'13 independent data-noise rounds plus one terminal readout, destructive endpoint only; ideal preparation/control; no repeated live correction, gates or correlated noise guarantee','input_reference_sha256':hashlib.sha256((R/'qos-nexus-qec/rate-bound/output/rate-bound-receipt.json').read_bytes()).hexdigest(),'logical_target':N,'tiles':tiles,'allocated_logical':capacity,'data':data,'ancillas':anc,'physical':data+anc,'rounded_scale':S,'p0':rat(p0),'joint_upper':rat(upper),'full_padded_upper':rat(full),'joint_percent':float(100*upper),'naive_extraction_cx_per_round':tiles*cx,'max_check_weight':maxcheck,'components':rows,'analytic_correctable_patterns_by_component':[str(sum(math.comb(a['n'],i)for i in range(a['t']+1)))for a in rows],'distance_lower':math.prod(a['distance_lower']for a in rows),'native_threshold':p0.numerator*(1<<64)//p0.denominator}
 assert upper<=Fraction(1,10**8) and full<=Fraction(1,10**8) and result['physical']<367244874
 (D/'certificate.json').write_bytes(bch.canonical(result));print(json.dumps(result,indent=2))
if __name__=='__main__':main()

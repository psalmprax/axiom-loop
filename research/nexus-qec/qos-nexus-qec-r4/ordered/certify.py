from pathlib import Path
import sys,json,hashlib,math,time
from fractions import Fraction
D=Path(__file__).parent;R=D.parent.parent
sys.path.insert(0,str(R/'qos-nexus-qec/rate-bound'))
import bch_codes as bch
bch.PRIMITIVE.update({4:0x13,8:0x11d,9:0x211,10:0x409,11:0x805})
N=10_000_000; S=10**100

def ceil(x):return (x.numerator*S+x.denominator-1)//x.denominator
def tail(x,n,t):
 den=S**n; num=den-sum(math.comb(n,j)*x**j*(S-x)**(n-j)for j in range(t+1));return (num*S+den-1)//den
def rat(x):return {'type':'rational','numerator':x.numerator,'denominator':x.denominator}
def rawsha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 screen=json.load(open(D/'screen.json'));p0=(1-Fraction(998,1000)**14)/2;chosen=[x for c,x in screen['best'][3] for _ in range(c)];codes={};result=[];total_data=total_capacity=0;total_bound=Fraction(0);target_bound=Fraction(0);remaining=N
 for item in chosen:
  seq=item[3];q=ceil(p0);n=k=1;rows=[];Xsum=Zsum=Xmax=Zmax=1;cx=maxcheck=0
  for m,t,a,b in seq:
   tag=f'n{a}-t{t}';path=D/(tag+'-matrix.json')
   if tag not in codes:
    # The complete primitive-field cycle, root span and paired axes are checked by the existing source.
    x=bch.code(m,t);assert x['n']==a and x['k']==b;path.write_bytes(bch.canonical(x));codes[tag]=x
    # Export transposed logical masks as the producer native decoder input.
    with (D/(tag+'-decoder.txt')).open('w')as f:
     f.write(f'{a} {b} {t} {m} {x["primitive_polynomial"]}\n')
     for key in ('logical_X','logical_Z'):
      masks=[int(v,16) for v in x[key]]
      for i in range(a):
       ls=[j for j,v in enumerate(masks) if v>>i&1];f.write(str(len(ls))+' '+' '.join(map(str,ls))+'\n')
    print('matrix',tag,b,rawsha(path),flush=True)
   x=codes[tag];inp=q;q=tail(q,a,t);cx=a*cx+sum(x['H_row_weights'])*(Xsum+Zsum);maxcheck=max(maxcheck,max(x['H_row_weights'])*max(Xmax,Zmax));Xsum*=sum(x['logical_X_weights']);Zsum*=sum(x['logical_Z_weights']);Xmax*=max(x['logical_X_weights']);Zmax*=max(x['logical_Z_weights']);n*=a;k*=b
   rows.append({'tag':tag,'n':a,'k':b,'t':t,'distance_lower':2*t+1,'matrix_sha256':rawsha(path),'decoder_text_sha256':rawsha(D/(tag+'-decoder.txt')),'input_upper':rat(Fraction(inp,S)),'output_upper':rat(Fraction(q,S)),'n_product':n,'k_product':k,'independent_checks':n-k})
  cap=k;want=min(cap,max(0,remaining));remaining-=want;upper=Fraction(2*q,S);target=upper if want else Fraction(0);total_bound+=upper;target_bound+=target;total_data+=n;total_capacity+=cap
  result.append({'components':rows,'data':n,'capacity':cap,'target_logical':want,'ancillas':n-k,'physical':2*n-k,'full_joint_upper':rat(upper),'target_joint_upper':rat(target),'distance_lower':math.prod(x['distance_lower']for x in rows),'naive_extraction_cx_per_round':cx,'max_check_weight':maxcheck})
  print('tile',n,k,want,float(upper),flush=True)
 assert remaining==0 and total_bound<=Fraction(1,10**23) and total_data*2-total_capacity==screen['best'][0]
 rec={'passed':True,'scope':'Same R2 13 independent data-noise windows and terminal readout, p=.001; ideal control and preparation; direct sum of disjoint heterogeneous CSS concatenated blocks, separate destructive X/Z readouts. Whole-block bad event: at most t bad child blocks ensures every corresponding outer logical lane corrected; disjoint child blocks independently noisy; union over aggregate blocks, not lanes. No active gate-level claim.','r2_certificate_sha256':rawsha(R/'qos-nexus-qec-r2/extended/certificate.json'),'source_bch_sha256':rawsha(R/'qos-nexus-qec/rate-bound/bch_codes.py'),'search_sha256':rawsha(D/'screen.json'),'target_logical':N,'tiles':result,'allocated_logical':total_capacity,'data':total_data,'ancillas':total_data-total_capacity,'physical':total_data*2-total_capacity,'joint_upper':rat(target_bound),'full_padded_upper':rat(total_bound),'joint_percent':float(100*target_bound),'rounding_scale':S,'p0':rat(p0),'native_threshold':p0.numerator*(1<<64)//p0.denominator,'naive_extraction_cx_per_round':sum(x['naive_extraction_cx_per_round']for x in result),'max_check_weight':max(x['max_check_weight']for x in result),'analytic_correctable_patterns':{tag:str(sum(math.comb(x['n'],i)for i in range(x['t']+1)))for tag,x in codes.items()}}
 (D/'certificate.json').write_bytes(bch.canonical(rec));print('joint',float(target_bound),'padded',float(total_bound),'physical',rec['physical'],flush=True)
if __name__=='__main__':main()

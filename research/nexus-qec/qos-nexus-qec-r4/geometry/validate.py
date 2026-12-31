"""Native local decode + exact accounting, preserving full source geometry."""
from pathlib import Path
import subprocess,random,json,time,itertools,hashlib,sys
from search import S,P0,ceil,tail
from large_matrix import mod
from decoder import BCH,sample_word,support
P=Path(__file__).parent

def run():
 began=time.monotonic();z=json.loads((P/'search.json').read_text())['selected'];mat=json.loads((P/'large_matrix.json').read_text());a,b=mat['base'],mat['outer'];n=b['n'];t=b['t'];rng=random.Random(631914);g=int(b['C_generator_hex'],16);h=int(b['H_generator_hex'],16)
 exe=P/'native';subprocess.run(['c++','-O3','-std=c++17',str(P/'native.cpp'),'-o',str(exe)],check=True)
 cases=[];expect=[]
 for w in (0,1,2,7,30,79,80):
  for trial in range(3):
   v=0
   for j in rng.sample(range(n-b['r']),12):v^=g<<j
   assert mod(v,g)==0
   err=sorted(rng.sample(range(n),w));mask=sum(1<<j for j in err);received=v^mask
   cases.append(list(support(received)));expect.append(err)
 # Actual all 29 inner logical lanes, correlated bad-child radius80.
 bad=rng.sample(range(n),80)
 for i in range(a['k']):
  e=sorted(bad if i<2 else [j for j in bad if rng.getrandbits(1)]);cases.append(e);expect.append(e)
 inp=f"{n} {t} {b['m']} {b['primitive_polynomial']} {b['alpha']} {len(cases)}\n"+'\n'.join(str(len(v))+' '+' '.join(map(str,v))for v in cases)+'\n'
 out=subprocess.run([str(exe)],input=inp,text=True,capture_output=True,check=True).stdout.splitlines();assert len(out)==len(expect)
 for line,e,v in zip(out,expect,cases):
  tok=list(map(int,line.split()));assert tok==[len(e)]+e
  corrected=sum(1<<j for j in v)^sum(1<<j for j in e);assert mod(corrected,g)==0
 dec=BCH(a);basis=a['H']+a['logical_X'];small=0
 for w in range(a['t']+1):
  for _ in range(8):
   v=sample_word(basis,rng);e=sum(1<<j for j in rng.sample(range(a['n']),w));assert dec.correct(v^e)==v;small+=1
 # Tight exact first layer; outer exact upward ratio bound (full integer tail denominator huge).
 q=ceil(P0.numerator*S,P0.denominator);N=a['n'];den=S**N;term=(S-q)**N;low=term
 for w in range(a['t']):term,rem=divmod(term*(N-w)*q,(w+1)*(S-q));assert rem==0;low+=term
 q1=ceil((den-low)*S,den);q2=tail(n,t,q1);joint=2*z['blocks']*q2;assert joint*10**23<=S
 H=a['H'];steps=[0]+H+[x^y for x,y in itertools.combinations(H,2)];gauge={};visits=0
 for typ in ('logical_X','logical_Z'):
  ys=[]
  for x in a[typ]:
   y=x
   for _ in H:
    k=min((y^s for s in steps),key=lambda q:(q.bit_count(),q));visits+=len(steps)
    if k.bit_count()>=y.bit_count():break
    y=k
   ys.append(y)
  gauge[typ]=ys
 for i,x in enumerate(gauge['logical_X']):
  for j,y in enumerate(gauge['logical_Z']):assert ((x&y).bit_count()&1)==(i==j)
 def cost(A):return z['blocks']*(n*2*sum(x.bit_count()for x in H)+b['r']*h.bit_count()*sum(x.bit_count()for x in A['logical_X']+A['logical_Z']))
 out=dict(passed=True,scale=S,eff_p=str(P0),layer_upper_scaled=[q1,q2],joint_scaled=joint,actual_inner_cases=small,actual_outer_nonzero_cases=21,actual_correlated_outer_lane_cases=a['k'],actual_native_input_digest=hashlib.sha256(inp.encode()).hexdigest(),actual_native_output_digest=hashlib.sha256(('\n'.join(out)+'\n').encode()).hexdigest(),native_binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),actual_gauge_visits=visits,source_extraction_CNOTs=cost(a),gauged_extraction_CNOTs=cost(gauge),max_source_check_weight=h.bit_count()*max(x.bit_count()for x in a['logical_X']+a['logical_Z']),max_gauged_check_weight=h.bit_count()*max(x.bit_count()for x in gauge['logical_X']+gauge['logical_Z']),inner_gauged=gauge,seconds=round(time.monotonic()-began,6),scope='Actual local native BCH nonprimitive BM/Chien decoder; exact first-layer tail and rigorous upper ratio tail for outer. Independent generator polynomial division of corrected words. One ancilla per independent check ideal accounting; no full 10M shots or circuit-noise guarantee.')
 (P/'validate.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print({k:v for k,v in out.items()if k!='inner_gauged'})
if __name__=='__main__':run()

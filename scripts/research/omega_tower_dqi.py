"""Install exact tower primitives into the official reference decoder using
its public CircuitBuilder interface. Benchmarks are parameter-labeled;
reduced instances must never be reported as the competition instance.
Requires Python 3.13 and authorized official Kickmix/verifier package.
"""
import argparse,json,time,hashlib
from pathlib import Path
from functools import lru_cache
import kickmix as km
from axiom_gtc.omega_tower_field import inverse_recipe,division_recipe,compact_classical,MOD
from apedp_dyn.omega_tower_certificate import verify_inverse
from dqi.dqi_reference_circuit import ProosAndZalkaDecoder,default_n_iters,build_reference_circuit
from dqi.verify_submission_dqi import ProblemSpecDQI,verify

@lru_cache(maxsize=24)
def recipe(d,division,compact=False,inplace=False):
    path=None
    if inplace:
        from scientia_x.omega_nonlinear_discovery import shortest_path
        path=shortest_path((0,1,5,6,7,2,3,4))
    r=(division_recipe if division else inverse_recipe)(d,base_path=path)
    return compact_classical(r) if compact else r

class TowerBuilder:
    def __init__(self,compact=False,inplace=False):self.compact=compact;self.inplace=inplace;self.b=km.CircuitBuilder();self.calls={'inverse':0,'division':0}
    def __getattr__(self,name):return getattr(self.b,name)
    def supported(self,field,n):return n in (3,6,12) and (field is None or int(field.modulus)==MOD[n])
    def emit(self,ops,qs,nb):
        # A classical parity bit may be recycled only after its last use.
        # Allocate the exact recipe's declared classical storage; free it
        # only after the correction has consumed every HMR outcome.
        bs=self.b.alloc_bits(nb) if nb else []
        for o,Q,b,h in ops:
            q=[qs[i] for i in Q]
            if o=='CX':self.b.cx(*q)
            elif o=='CCX':self.b.ccx(*q)
            elif o=='SWAP':self.b.swap(*q)
            elif o=='HMR':self.b.hmr(q[0],bs[b])
            elif o=='BIT_STORE0':self.b.bit_store(bs[b],False)
            elif o=='BIT_INVERT':self.b.cx(bs[h],bs[b])
            elif o=='Z':self.b.cz(bs[h],q[0])
            elif o=='CZ':self.b.push_condition(bs[h]);self.b.cz(*q);self.b.pop_condition()
            else:raise ValueError(o)
        if nb:self.b.free(bs)
    def _init(self,ins,d,target,division):
        r=recipe(d,division,self.compact,self.inplace)
        if isinstance(target,str):
            if target!='alloc':raise ValueError('target')
            target=self.b.alloc_qubits(d)
        s=self.b.alloc_qubits(r['width']-len(ins)-d)
        qq=list(ins)+list(target)+list(s)
        if len(set(map(str,qq)))!=len(qq):raise ValueError('aliased primitive')
        self.emit(r['compute'],qq,0);self.calls['division' if division else 'inverse']+=1
        return target,s
    def _del(self,ins,d,target,scaffold,division):
        r=recipe(d,division,self.compact,self.inplace);qq=list(ins)+list(target)+list(scaffold)
        if len(qq)!=r['width']:raise ValueError('scaffold layout')
        self.emit(r['uncompute'],qq,r['classical_bits'])
    def init_gf2_inverse_with_scaffold(self,input,*,target='alloc',field=None):
        d=len(input)
        return self._init(list(input),d,target,False) if self.supported(field,d) else self.b.init_gf2_inverse_with_scaffold(input,target=target,field=field)
    def del_gf2_inverse_with_scaffold(self,input,*,target,scaffold,field=None):
        d=len(input)
        return self._del(list(input),d,target,scaffold,False) if self.supported(field,d) else self.b.del_gf2_inverse_with_scaffold(input,target=target,scaffold=scaffold,field=field)
    def init_gf2_div_with_scaffold(self,lhs,rhs,*,target='alloc',field=None):
        d=len(lhs)
        return self._init(list(lhs)+list(rhs),d,target,True) if self.supported(field,d) else self.b.init_gf2_div_with_scaffold(lhs,rhs,target=target,field=field)
    def del_gf2_div_with_scaffold(self,lhs,rhs,*,target,scaffold,field=None):
        d=len(lhs)
        return self._del(list(lhs)+list(rhs),d,target,scaffold,True) if self.supported(field,d) else self.b.del_gf2_div_with_scaffold(lhs,rhs,target=target,scaffold=scaffold,field=field)

def build(m,n,d,compact=False,inplace=False):
    b=TowerBuilder(compact,inplace);s=[b.create_quantum_register(d,name=f'S{i}') for i in range(n)];e=[b.create_classical_register(d,name=f'E{j}') for j in range(m)]
    ProosAndZalkaDecoder(n,km.GF2Field(d)).build_syndrome_decoding_mbuc(b,syndromes=s,error_mbuc=e,n_iters=default_n_iters(n))
    return b.finish_circuit(),b.calls

def metrics(c):
    return {'width':c.num_qubits,'bits':c.num_bits,'ops':len(c),'costed':c.operation_statistics().num_toffoli_like}

def primitives(d,compact=False,inplace=False):
    r={}
    for div in (False,True):
        pair={}
        for name,B in [('official',km.CircuitBuilder),('tower',lambda:TowerBuilder(compact,inplace))]:
            b=B();x=b.create_quantum_register(d,'X')
            y=b.create_quantum_register(d,'Y') if div else None
            if div:t,s=b.init_gf2_div_with_scaffold(x,y,field=km.GF2Field(d));b.del_gf2_div_with_scaffold(x,y,target=t,scaffold=s,field=km.GF2Field(d))
            else:t,s=b.init_gf2_inverse_with_scaffold(x,field=km.GF2Field(d));b.del_gf2_inverse_with_scaffold(x,target=t,scaffold=s,field=km.GF2Field(d))
            pair[name]=metrics(b.finish_circuit())
        pair['exact_proof']=verify_inverse(recipe(d,div,compact,inplace));r['division' if div else 'inverse']=pair
    return r

def main():
    a=argparse.ArgumentParser();a.add_argument('--m',type=int,default=31);a.add_argument('--n',type=int,default=4);a.add_argument('--degree',type=int,default=12);a.add_argument('--shots',type=int,default=102400);a.add_argument('--batch',type=int,default=2048);a.add_argument('--compact',action='store_true');a.add_argument('--inplace',action='store_true');a.add_argument('--out',type=Path,required=True);a.add_argument('--seeds',type=int,nargs='+',default=[4813,91241]);x=a.parse_args();x.out.mkdir(parents=True,exist_ok=True)
    rep={'scope':'Parameterized official reference circuit comparison; not competition-sized unless m=4095,n=70,degree=12','m':x.m,'n':x.n,'degree':x.degree,'shots_per_seed':x.shots,'variant':{'compact':x.compact,'inplace':x.inplace},'primitives':primitives(x.degree,x.compact,x.inplace),'circuits':{},'paired':[]}
    def save(): (x.out/'receipt.json').write_text(json.dumps(rep,indent=2)+'\n')
    print('primitives',rep['primitives'],flush=True);save()
    a0=build_reference_circuit(x.m,x.n,x.degree);b0,calls=build(x.m,x.n,x.degree,x.compact,x.inplace);rep['calls']=calls
    for name,c in [('reference',a0),('tower',b0)]:
        path=x.out/f'{name}.kmb';c.to_file(str(path),format='kmb')
        rep['circuits'][name]=dict(metrics(c),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    print('circuits',rep['circuits'],flush=True);save()
    spec=ProblemSpecDQI.benchmark_instance(m=x.m,n=x.n,degree=x.degree,num_shots=x.shots)
    for seed in x.seeds:
        r={'seed':seed}
        for name,c in [('reference',a0),('tower',b0)]:
            t=time.monotonic();z=verify(c,spec,seed=seed,batch_size=x.batch,max_workers=1);z['elapsed_s']=time.monotonic()-t;r[name]=z
            print(name,seed,z['score'],z['num_qubits'],z['toffoli_count'],z['value_errors'],z['phase_errors'],flush=True)
        r['score_reduction']=1-r['tower']['score']/r['reference']['score'];rep['paired'].append(r);save()
if __name__=='__main__':main()

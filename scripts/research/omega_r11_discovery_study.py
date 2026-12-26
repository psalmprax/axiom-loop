"""Exploratory R11 compute-bounded RSI/SSI, transfer, codes and real-data study.
Only explicit development data is read. No external cold review or preregistration.
"""
import argparse,hashlib,json,random,time
from pathlib import Path
import numpy as np
from scientia_x.omega_r11_discovery import binary_chain,chain_search,fit_candidates,predict
from scientia_x.omega_discovery_roadmap import css_candidates
from apedp_dyn.omega_r11_certificate import verify_chain,css_failure_polynomial,failure_probability,independent_loss
from omega.omega_r11_materials import equilibrium_reference,kepler_invariant

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def search_study():
    rng=random.Random(74119);exponents=list(range(24,240));rng.shuffle(exponents);train=exponents[:72];test=exponents[72:144];budget=4096
    def run(e,arm,initial='star'):
        t=time.perf_counter_ns();r=chain_search(e,budget,seed=e*3917,policy=arm,initial=initial);elapsed=time.perf_counter_ns()-t
        c=verify_chain(e,r['steps']);assert r['pair_proposals']==budget
        return {**r,'multiplications':c['multiplications'],'time_ns':elapsed}
    rows=[{'exponent':e,'arms':{arm:run(e,arm) for arm in ('star','general')}} for e in train]
    strongest=min(('star','general'),key=lambda a:(sum(r['arms'][a]['multiplications'] for r in rows),a));out=[]
    for i,e in enumerate(test):
        arms=[strongest,'adaptive'][::(-1 if i%2 else 1)];a={arm:run(e,arm,strongest) for arm in arms}
        out.append({'exponent':e,'binary_multiplications':len(binary_chain(e)),'fixed':a[strongest],'adaptive':a['adaptive']})
    return {'train':rows,'evaluation':out,'fixed_selected_from_train':strongest,'attempts_per_arm_per_task':budget,'revision_is_online_allocation_not_code_rewrite':True}
def transfer_study(search):
    rng=random.Random(1773);rows=[]
    def mul(a,b,p):
        n=len(a);return [[sum(a[i][k]*b[k][j] for k in range(n))%p for j in range(n)] for i in range(n)]
    for item in search['evaluation']:
        e=item['exponent'];steps=item['adaptive']['steps'];cert=verify_chain(e,steps);p=65521
        A=[[rng.randrange(2) for _ in range(4)] for _ in range(4)];seq=[A];base=rng.randrange(2,p);powers=[base]
        for a,b in steps:seq.append(mul(seq[a],seq[b],p));powers.append(powers[a]*powers[b]%p)
        ref=[[int(i==j) for j in range(4)] for i in range(4)]
        for _ in range(e):ref=mul(ref,A,p)
        assert seq[-1]==ref and powers[-1]==pow(base,e,p)
        rows.append({'exponent':e,'matrix_program_products':cert['multiplications'],'binary_products':item['binary_multiplications'],'sequential_products':e,'all_16_entries_match':True,'graph_adjacency':A,'modulus':p})
    return rows
def select_model(x,y,calx,caly,robust):
    fits=fit_candidates(x,y,robust=robust)
    if not fits:raise ValueError('no fits')
    scored=[(independent_loss(caly.tolist(),predict(calx,f).tolist()),f['family'],f) for f in fits]
    _,_,best=min(scored,key=lambda a:a[:2]);linear=next(f for f in fits if f['family']=='linear')
    return best,linear,len(fits),sum(f['nfev'] for f in fits)
def observations_study(data_root):
    root=data_root/'benchmarks/real_data';reg=json.loads((root/'registry.json').read_text())
    registered={t['key']:t for t in reg['tables'] if t['split']=='development'};rng=np.random.default_rng(814733);cases=[]
    for i in range(40):
        family=('power','saturation','shifted_inverse','exponential','nonfamily_sinusoid')[i%5]
        if family=='power':model={'family':family,'parameters':[rng.uniform(1,5),rng.uniform(.4,2.1)]}
        elif family=='saturation':model={'family':family,'parameters':[rng.uniform(3,10),rng.uniform(.5,3)]}
        elif family=='shifted_inverse':model={'family':family,'parameters':[rng.uniform(2,8),rng.uniform(1,5)]}
        elif family=='exponential':model={'family':family,'parameters':[rng.uniform(2,8),rng.uniform(.1,.8)]}
        else:model={'family':family,'parameters':[rng.uniform(2,5),rng.uniform(1,3)]}
        def y(x):
            if family=='nonfamily_sinusoid':return model['parameters'][0]*np.sin(model['parameters'][1]*x)+7
            return predict(x,model)
        tr=np.linspace(.3,5.,40);cal=np.linspace(.42,4.92,16);te=np.linspace(5.1,7,18)
        clean=y(tr);scale=max(float(np.ptp(clean))*.035,.015);obs=clean+rng.normal(0,scale,40);corrupt=rng.choice(40,4,replace=False);obs[corrupt]+=rng.normal(0,12*scale,4);missing=rng.choice(40,8,replace=False);obs[missing]=np.nan
        out={'family':family,'model':model,'observed_training':int(np.isfinite(obs).sum()),'outliers_injected':4,'missing':8,'evaluation':18,'training_noise_sd':scale}
        for name,robust in [('robust',True),('ordinary',False)]:
            selected,linear,nmodels,work=select_model(tr,obs,cal,y(cal),robust)
            out[name]={'selected':selected,'evaluation_rmse':independent_loss(y(te).tolist(),predict(te,selected).tolist()),'linear_rmse':independent_loss(y(te).tolist(),predict(te,linear).tolist()),'models':nmodels,'nfev':work}
        cases.append(out)
    real=[]
    for key,filename,read in [('kepler_solar_system','kepler_solar_system.dat',lambda p:np.loadtxt(p,skiprows=1,usecols=(3,0))),('langmuir_table_ix','langmuir_table_ix.dat',lambda p:np.loadtxt(p,skiprows=1,encoding='utf-8-sig')),('leavitt','leavitt.csv',lambda p:np.loadtxt(p,delimiter=',',skiprows=1))]:
        path=root/'development'/filename;entry=registered[key]
        if digest(path)!=entry['sha256']:raise ValueError('development data identity')
        data=read(path);x=data[:,0];y=data[:,1];order=np.argsort(x)
        test=order[::4];val=order[2::4];train=np.asarray([j for j in order if j not in set(test)|set(val)])
        if len(train)<4:raise ValueError('real train')
        yy=y[train].copy()
        if len(train)>5:yy[0]=np.nan
        out={'dataset':key,'sha256':digest(path),'source':entry['source'],'train':len(train),'observed_train':int(np.isfinite(yy).sum()),'calibration':len(val),'evaluation':len(test),'scope':'reused public development measurements, not locked registry holdout'}
        for name,robust in [('robust',True),('ordinary',False)]:
            best,linear,num,work=select_model(x[train],yy,x[val],y[val],robust)
            out[name]={'selected':best,'evaluation_rmse':independent_loss(y[test].tolist(),predict(x[test],best).tolist()),'linear_rmse':independent_loss(y[test].tolist(),predict(x[test],linear).tolist()),'models':num,'nfev':work}
        if key=='kepler_solar_system':out['known_law_diagnostic']=kepler_invariant(x,y)
        real.append(out)
    return {'simulated':cases,'public_development':real}
def codes_study():
    ref={'steane':(7,[15,51,85],[15,51,85]),'steane_plus_bell':(9,[15,51,85,384],[15,51,85,384]),'shor':(9,[0b000111111,0b111111000],[3,6,24,48,192,384])}
    def record(n,x,z):
        c=css_failure_polynomial(n,x,z);ps=[.005,.01,.02,.05];c['checks']=[list(x),list(z)]
        c['pauli_independent_failure']={str(p):1-(1-failure_probability(c['x_failure_counts'],p))*(1-failure_probability(c['z_failure_counts'],p)) for p in ps}
        return c
    refs={k:record(*v) for k,v in ref.items()};rows=[]
    for n,rx,rz,strategy in [(9,4,4,'self_orthogonal'),(9,4,4,'orthogonal'),(10,4,4,'orthogonal')]:
        candidates=css_candidates(n,rx,rz,trials=256,seed=550+n,strategy=strategy);certs=[record(n,x,z) for x,z in candidates]
        best=min(certs,key=lambda c:(-c['distance'],c['pauli_independent_failure']['0.01'],c['check_weight']))
        rows.append({'n':n,'strategy':strategy,'certified':len(certs),'distance_histogram':{str(k):sum(c['distance']==k for c in certs) for k in sorted({c['distance'] for c in certs})},'best':best})
    return {'reference':refs,'candidate_panels':rows,'scope':'exhaustive independent iid X/Z errors, not circuit-level or hardware errors'}
def adversarial(search):
    rng=random.Random(184433);tested=rejected=0
    for item in search['evaluation']:
        e=item['exponent'];correct=item['adaptive']['steps']
        for bad in [list(correct[:-1]),[(len(correct)+1,0)]+list(correct[1:]),[(False,0)]+list(correct[1:])]:
            tested+=1
            try:verify_chain(e,bad)
            except ValueError:rejected+=1
    qbad=0
    for _ in range(48):
        n=7;k=rng.randrange(n);a=1<<k
        try:css_failure_polynomial(n,[a],[a])
        except ValueError:qbad+=1
    return {'altered_chains':tested,'rejected_chains':rejected,'anticommuting_checks':48,'rejected_checks':qbad,'external_cold_reviewer':False}
def run(science,out):
    import ase
    r={};r['search']=search_study();print('equal pair-budget policy and chain verification complete',flush=True)
    r['transfer']=transfer_study(r['search']);r['observations']=observations_study(science);print('non-polynomial and public development observations checked',flush=True)
    r['codes']=codes_study();print('exact decoder distributions checked',flush=True)
    r['materials']={'ase':ase.__version__,'rows':[equilibrium_reference(s) for s in ('Al','Cu','Ni','Ag','Au','Pd','Pt')],'scope':'comparison to ASE tabulated reference structures, EMT previously calibrated, not new laboratory measurements'}
    r['red_team']=adversarial(r['search']);out.write_text(json.dumps(r,separators=(',',':'),allow_nan=False)+'\n');print('complete',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('science',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.science,a.out)

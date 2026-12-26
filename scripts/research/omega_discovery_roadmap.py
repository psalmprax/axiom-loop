"""Reproducible bounded discovery campaign, excluding actual tensor study."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import numpy as np
from scientia_x.omega_discovery_roadmap import discover, synthesize, css_candidates
from apedp_dyn.omega_discovery_roadmap_certificate import verify_program, verify_observations, verify_css
from omega.omega_discovery_roadmap import passive_trajectory, audit_passivity, fit_inverse_power, probe_panel, falsify


def value(poly,p):
    return sum(c*int(p[0])**e[0]*int(p[1])**e[1] for e,c in poly)


def rmse(a,b):
    return float(np.sqrt(np.mean((np.asarray(a)-np.asarray(b))**2)))


def lean_expr(tree):
    if tree[0]=='c':
        c=tree[1]
        if c.denominator!=1:raise ValueError('integer theorem')
        return f'({c.numerator} : Int)'
    if tree[0]=='x':return ('x','y')[tree[1]]
    return f'({lean_expr(tree[1])} {tree[0]} {lean_expr(tree[2])})'


def math_study(proof,lean,outdir):
    rng=random.Random(4813);rows=[];train=list(product(range(-2,3),repeat=2));hold=list(product(range(3,6),repeat=2))
    theorem=None
    for i in range(48):
        # Distinct sparse nonlinear cross terms and higher-degree interactions.
        a,b,c,d=[rng.randint(1,9) for _ in range(4)]
        p=(((0,1),a),((1,1),b),((2,0),c),((2,1),d)) if i%2 else (((0,2),a),((1,1),b),((2,0),c),((1,2),d))
        observed=[value(p,x) for x in train];r=discover(train,observed,degree=3,max_terms=4)
        assert r['status']=='UNIQUE';found=r['candidates'][0]
        assert dict(found)==dict(p);test=verify_observations(found,hold,[value(p,x) for x in hold]);assert not test['errors']
        wrong=list(found);wrong[0]=(wrong[0][0],wrong[0][1]+1);assert verify_observations(wrong,hold,[value(p,x) for x in hold])['errors']
        programs={s:synthesize(found,strategy=s,max_states=400) for s in ('expanded','greedy','search')}
        for r in programs.values():verify_program(found,r['tree'],2)
        rows.append({'polynomial':found,'holdout':test,'ops':{k:v['ops'] for k,v in programs.items()},'states':{k:v['states'] for k,v in programs.items()}})
        if theorem is None and programs['search']['ops']<programs['expanded']['ops']:
            theorem=(lean_expr(programs['search']['tree']),lean_expr(programs['expanded']['tree']))
    assert theorem
    a,b=theorem
    source=f"""import Lean
namespace OmegaR10
theorem discoveredPolynomial (x y : Int) :
    {a} = {b} := by
  grind

theorem sharedFactor (a b c d e : Bool) :
    Bool.xor (a && b && c) (a && d && e) =
    Bool.xor (a && b && Bool.xor c e) (a && Bool.xor b d && e) := by
  cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> decide
end OmegaR10
"""
    proof.write_text(source)
    good=subprocess.run([lean,str(proof)],capture_output=True,text=True,timeout=60)
    if good.returncode:raise RuntimeError(good.stdout+good.stderr)
    bad=outdir/'MutatedDiscovery.lean';bad.write_text(source.replace(f'= {b} :=',f'= ({b} + 1) :=',1))
    altered=subprocess.run([lean,str(bad)],capture_output=True,text=True,timeout=60)
    assert altered.returncode!=0
    return {'rows':rows,'exact_laws':len(rows),'holdout_samples':len(hold)*len(rows),'wrong_laws_rejected':len(rows),'formal_verification':{'kernel_exit':good.returncode,'mutated_exit':altered.returncode,'theorems':2,'proof_sha256':sha256(source.encode()).hexdigest(),'lean_version':subprocess.check_output([lean,'--version'],text=True).strip()}}


def transfer():
    points=[(1,1),(2,1),(1,3)];hold=list(product(range(2,7),repeat=2));total=[]
    for j in range(1,41):
        initial=(((1,0),j+1),((1,1),j+2));panel=list(product(range(-2,3),repeat=2))
        source=discover(panel,[value(initial,x) for x in panel],degree=3,max_terms=2)
        hint=tuple(e for e,c in source['candidates'][0])
        target=(((1,0),2*j+1),((1,1),3*j+7));y=[value(target,x) for x in points];held=[value(target,x) for x in hold]
        def work(prior):
            r=discover(points,y,degree=3,max_terms=2,budget=2,prior=prior)
            return {'status':r['status'],'trials':r['trials'],'candidates':len(r['candidates']),'validated':sum(not verify_observations(p,hold,held)['errors'] for p in r['candidates'])}
        total.append({'transfer':work([hint]),'no_prior':work([]),'wrong_prior':work([((0,0),(0,1))])})
    return total


def codes():
    rows=[];h=[15,51,85];reference=verify_css(7,h,h)
    for n,r in ((7,3),(9,4)):
        for strategy in ('orthogonal','self_orthogonal'):
            candidates=css_candidates(n,r,r,trials=256,seed=4813+n,strategy=strategy)
            certs=[verify_css(n,x,z) for x,z in candidates];best_idx=max(range(len(certs)),key=lambda i:(certs[i]['distance'],-certs[i]['check_weight']))
            rows.append({'n':n,'strategy':strategy,'attempts':256,'certified':len(certs),'distance_histogram':dict(Counter(c['distance'] for c in certs)),'best':certs[best_idx],'checks':candidates[best_idx]})
    return {'known_steane':reference,'rows':rows}


def molecular():
    from rdkit import Chem, RDConfig
    from rdkit.Chem import Descriptors
    from rdkit.Chem.Scaffolds import MurckoScaffold
    from rdkit import rdBase
    from ase.build import bulk
    from ase.calculators.emt import EMT
    import ase
    src=Path(RDConfig.RDDataDir)/'NCI'/'first_5K.smi'
    elements=('H','C','N','O','F','S','Cl','Br');rows=[];seen=set()
    for line in src.read_text().splitlines():
        # Dataset contains valid and malformed legacy SMILES.
        m=Chem.MolFromSmiles(line.split()[0])
        if m is None or any(a.GetFormalCharge() or a.GetIsotope() for a in m.GetAtoms()):continue
        s=Chem.MolToSmiles(m);a=Chem.AddHs(m);count=Counter(x.GetSymbol() for x in a.GetAtoms())
        if s in seen or set(count)-set(elements):continue
        seen.add(s);scaffold=MurckoScaffold.MurckoScaffoldSmiles(mol=m) or 'acyclic'
        rows.append(([count[e] for e in elements],Descriptors.MolWt(m),scaffold))
    groups={r[2] for r in rows};test_groups={g for g in groups if int(sha256(g.encode()).hexdigest()[:8],16)%5==0}
    train=[r for r in rows if r[2] not in test_groups];test=[r for r in rows if r[2] in test_groups]
    x,y=np.array([r[0] for r in train]),np.array([r[1] for r in train]);tx,ty=np.array([r[0] for r in test]),np.array([r[1] for r in test])
    w,_,rank,_=np.linalg.lstsq(x,y,rcond=None);baseline=np.linalg.lstsq(x.sum(1)[:,None],y,rcond=None)[0]
    mats=[]
    for symbol,lattice in [('Cu',3.6),('Al',4.05),('Ni',3.52)]:
        strain=np.linspace(-.08,.08,17);e=[]
        for s in strain:
            atoms=bulk(symbol,'fcc',a=lattice*(1+s),cubic=True);atoms.calc=EMT();e.append(atoms.get_potential_energy()/len(atoms))
        e=np.array(e);m=np.arange(len(e))%2==0;vol=(1+strain)**3-1
        lin=np.polynomial.polynomial.polyfit(vol[m],e[m],1);quad=np.polynomial.polynomial.polyfit(vol[m],e[m],2)
        mats.append({'material':symbol,'training':int(m.sum()),'evaluation':int((~m).sum()),'linear_rmse_ev_atom':rmse(np.polynomial.polynomial.polyval(vol[~m],lin),e[~m]),'quadratic_rmse_ev_atom':rmse(np.polynomial.polynomial.polyval(vol[~m],quad),e[~m]),'quadratic_coefficients':quad.tolist()})
    return {'data_sha256':sha256(src.read_bytes()).hexdigest(),'rdkit_version':rdBase.rdkitVersion,'ase_version':ase.__version__,'computed_not_experimental':True,'scaffolds_train':len(groups-test_groups),'scaffolds_test':len(test_groups),'train':len(train),'evaluation':len(test),'rank':int(rank),'elements':elements,'inferred_atomic_weights':w.tolist(),'rmse_g_mol':rmse(tx@w,ty),'atom_count_baseline_rmse_g_mol':rmse(tx.sum(1)[:,None]@baseline,ty),'emt':mats}


def physics():
    rng=random.Random(4813);params=[(rng.uniform(.5,2),rng.uniform(.5,4),rng.uniform(.1,.8)) for _ in range(80)];gains=[.2,.5,1.,2.,4.,8.]
    values=[];res=[];balance=[]
    for p in params:
        row=[]
        for g in gains:
            audit=audit_passivity(passive_trajectory(*p,g));row.append(audit['load_mechanical_energy']/audit['initial_energy']);res.append(audit['max_equation_residual']);balance.append(audit['total_energy_balance_error'])
        values.append(row)
    v=np.array(values);choice=int(np.argmax(v[:40].mean(0)));j=gains.index(1.)
    control={'train':40,'evaluation':40,'simulations':len(res),'gain':gains[choice],'baseline_gain':1.,'mean_harvest_fraction':float(v[40:,choice].mean()),'fixed_fraction':float(v[40:,j].mean()),'max_residual':max(res),'max_balance_error':max(balance),'wins':int((v[40:,choice]>v[40:,j]).sum())}
    radii=list(range(2,8));y=[Fraction(12,r*r) for r in radii];fits=fit_inverse_power(radii,y);bad=fit_inverse_power(radii,[x+1 for x in y])
    _,p,k=fits[0];assert p==2 and k==12 and not fits[0][0]
    law={'fits':fits,'exact_extrapolations':sum(k*Fraction(r)**(-p)==Fraction(12,r*r) for r in range(8,21)),'nonfamily_best_loss':bad[0][0]}
    radii=np.linspace(1.,5.,41);pred=np.array([(2/radii)**p for p in range(5)]);# all share r=2 normalization
    panel=probe_panel(pred,3);uniform=(0,20,40);rr=np.random.default_rng(42);cases=[]
    for true in range(5):
        for i in range(40):
            obs=pred[true]+rr.uniform(-.08,.08,len(radii))
            a=falsify(pred,obs,panel['probes'],.08);b=falsify(pred,obs,uniform,.08)
            cases.append({'true':true,'active_survivors':len(a),'uniform_survivors':len(b),'true_retained_active':true in a,'true_retained_uniform':true in b})
    return control,law,{'active_probes':panel,'uniform_probes':uniform,'cases':cases}


def run(output,proof,lean):
    out={};out['mathematics']=math_study(proof,lean,output.parent);print('math and kernel verified',flush=True)
    out['transfer']=transfer();out['codes']=codes();print('transfer and CSS verified',flush=True)
    out['materials']=molecular();print('molecular and material panel complete',flush=True)
    out['control'],out['law'],out['probe']=physics();output.write_text(json.dumps(out,default=str,indent=2)+'\n');print('science campaign complete',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('proof',type=Path);p.add_argument('lean');a=p.parse_args();run(a.output,a.proof,a.lean)

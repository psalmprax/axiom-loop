"""Re-feed the actual committed R4 KMB, not a regenerated rank decomposition.
Retain only exact local signed-permutation equivalents with no increase in
native static CCX, width, or independently scoped terminal reaction depth.
"""
from pathlib import Path
import argparse,random,math,json,heapq,hashlib,time
from axiom_loop.geometry.frame_reentry import project_literal,recover_factors,ordered_schedule,optimize_linear_runs,prune_pairs
from axiom_loop.geometry.rectangular_geometry import literal_bilinear_table,infer_rectangular,expand_tile,fuse_linear_inputs
from axiom_loop.geometry.field_geometry import verify_terms
from axiom_loop.geometry.bilinear_native import verify_gate_list,circuit_text
from axiom_geo_r52_binary_review import decode
from axiom_geo_r52_refeed import count,full_native_test
from axiom_geo_chart_schedule import independent_poly

def step(g,x,z):
    op,*q=g
    if op==33:
        a,b=q;x[b]=max(x[b],x[a]);z[a]=max(z[a],z[b])
    elif op==34:
        a,b=q;x[a],x[b]=x[b],x[a];z[a],z[b]=z[b],z[a]
    elif op==49:
        a,b,t=q;x[t]=max(x[t],1,x[a]+1,x[b]+1)
        z[a]=max(z[a],1,x[b]+1,z[t]+1);z[b]=max(z[b],1,x[a]+1,z[t]+1)
    elif op!=17:raise ValueError("depth scope")
def depth(ops):
    x=[0]*288;z=[0]*288
    for g in ops:step(g,x,z)
    return max(max(x),max(z))

def reorder_groups(ops,reverse=False):
    """Only commute literal adjacent CCX gates with disjoint controls/outputs.
    The original affine frames are untouched. This is a separate depth screen."""
    x=[0]*288;z=[0]*288;out=[];i=0
    while i<len(ops):
        if ops[i][0]!=49:step(ops[i],x,z);out.append(ops[i]);i+=1;continue
        j=i+1
        while j<len(ops)and ops[j][0]==49:j+=1
        groups=list(ops[i:j]);controls={a for g in groups for a in g[1:3]};targets={g[3]for g in groups}
        if controls&targets:raise ValueError("noncommuting block")
        while groups:
            def key(g):
                a,b,t=g[1:];u=max(x[t],1,x[a]+1,x[b]+1);v=max(z[a],1,x[b]+1,z[t]+1);w=max(z[b],1,x[a]+1,z[t]+1)
                return (max(u,v,w),u+v+w)if not reverse else (u+v+w,max(u,v,w))
            idx=min(range(len(groups)),key=lambda a:key(groups[a]))
            g=groups.pop(idx);step(g,x,z);out.append(g)
        i=j
    return out

def weighted_size(gates):
    return sum(6 if g[0]==49 else (2,6,3)[g[1]//24]for g in gates)

def run(o):
    source=Path(o.source);dst=Path(o.destination)
    row=json.loads(Path(o.summary).read_text());row=next(x for x in row['cases']if x['label']==o.label)
    sha=hashlib.sha256(source.read_bytes()).hexdigest();assert sha==row['new_sha256']
    old=decode(source);assert len(old)==row['new']
    single,rect,images=project_literal(old)
    T=literal_bilinear_table(rect,48,144,72);chart=infer_rectangular(T)
    assert chart is not None and chart['width']==24
    assert expand_tile(single,chart)==rect
    terms,actual_pivots=recover_factors(single)
    assert len(terms)==99 and verify_terms(chart['tile'],terms)
    assert independent_poly(old,288)==independent_poly(fuse_linear_inputs(rect,48,144,72,images)[0],288)
    refdepth=depth(old);best=dict(cost=len(old),depth=refdepth,label='R4 literal',ops=old)
    seed_sha=None
    if o.seed_source:
        seed_path=Path(o.seed_source);seed_bin=decode(seed_path)
        assert independent_poly(old,288)==independent_poly(seed_bin,288)
        seed_single,seed_rect,seed_images=project_literal(seed_bin)
        assert seed_images==images and literal_bilinear_table(seed_rect,48,144,72)==T
        assert expand_tile(seed_single,chart)==seed_rect
        single=seed_single;terms,actual_pivots=recover_factors(single)
        assert len(terms)==99 and verify_terms(chart['tile'],terms)
        seed_sha=hashlib.sha256(seed_path.read_bytes()).hexdigest()
        if depth(seed_bin)<=refdepth and len(seed_bin)<len(old):best=dict(cost=len(seed_bin),depth=depth(seed_bin),label='retained first refeed',ops=seed_bin)
    unconstrained=dict(cost=best['cost'],depth=best['depth'],label=best['label'])
    reports=[];seen=set()
    def admit(label,gates,*,resynth=True):
        nonlocal best,unconstrained
        variants=[('literal',gates)]
        if resynth:
            q,removed=prune_pairs(gates)
            variants.append(('commute',q))
            v,linear=optimize_linear_runs(q,seed=o.seed)
            v,extra=prune_pairs(v)
            variants.append(('linear',v))
        for mode,ops in variants:
            # Hash geometry candidate, not final timings.
            key=hashlib.sha256(repr(ops).encode()).hexdigest()
            if key in seen:continue
            seen.add(key)
            expanded=expand_tile(ops,chart)
            full,fusion=fuse_linear_inputs(expanded,48,144,72,images)
            # Original operation order, dependency-aware commuting order.
            for suffix,a in [('original',full),('depth',reorder_groups(full)),('depth-alt',reorder_groups(full,True))]:
                c=len(a);d=depth(a);rec=dict(label=label+'-'+mode+'-'+suffix,operations=c,depth=d,linear_cost=fusion['fused_cost'])
                if c<unconstrained['cost']:unconstrained=dict(cost=c,depth=d,label=rec['label'])
                if d<=refdepth and (c,d)<(best['cost'],best['depth']):
                    # We insist on literal full equivalence before admission.
                    assert verify_gate_list(expanded,T,48,144,72)
                    assert independent_poly(old,288)==independent_poly(a,288)
                    assert sum(e[0]==49 for e in a)==594
                    best=dict(cost=c,depth=d,label=rec['label'],ops=a);print('admitted',rec,flush=True)
                reports.append(rec)
    admit('R4-projected',single)
    r=random.Random(o.seed);order=list(range(len(terms)));parent=[tuple(p)for p in actual_pivots]
    initial,_=ordered_schedule(terms,order,parent,dynamic_terminal=o.dynamic_terminal);assert verify_terms(chart['tile'],terms)
    admit('literal-pivot-replay',initial)
    # Mutations are made in the *literal parent's* product sequence and
    # actual pivots. A changed pivot can invalidate later pivots; repaired
    # exactly by the dynamic coordinate-frame algorithm.
    current=(order,parent,weighted_size(initial));top=[];counter=0
    for q in range(o.trials):
        oldorder,oldpref,cost=current
        seq=oldorder[:];pref=oldpref[:];action=q%5
        a=r.randrange(99)
        if action==0:
            b=max(0,min(98,a+r.randint(-8,8)));seq[a],seq[b]=seq[b],seq[a]
        elif action==1:
            b=r.randrange(99);item=seq.pop(a);seq.insert(b,item)
        elif action==2:
            b=seq[a];mask=list(pref[b]);k=r.randrange(3);mask[k]=r.randrange(-1,24);pref[b]=tuple(mask)
        elif action==3:
            for j in r.sample(range(99),r.randint(1,5)):pref[j]=(-1,-1,-1)
        else:
            b=max(0,min(98,a+r.randint(-12,12)));lo,hi=sorted((a,b));seq[lo:hi+1]=reversed(seq[lo:hi+1])
        gates,actual=ordered_schedule(terms,seq,pref,lookahead=(8,24,99)[(q//5)%3],penalty=(0,0.2,0.5)[(q//15)%3],dynamic_terminal=o.dynamic_terminal)
        v=weighted_size(gates)
        # Keep a bounded best list and explore deterministic annealing.
        counter+=1
        if len(top)<18:heapq.heappush(top,(-v,counter,gates))
        elif v<-top[0][0]:heapq.heapreplace(top,(-v,counter,gates))
        temp=max(1,32*(1-q/max(1,o.trials)))
        if v<=cost or r.random()<math.exp(min(0,(cost-v)/temp)):current=(seq,actual,v)
        if (q+1)%max(1,o.trials//4)==0:
            print('search',q+1,'current',current[2],'best_weight',-max(top)[0] if top else None,flush=True)
            for _,idx,g in sorted(top,reverse=True)[:3]:admit(f'trajectory-{idx}',g)
    for _,idx,g in sorted(top,reverse=True):admit(f'trajectory-{idx}',g)
    final=best.pop('ops');assert independent_poly(old,288)==independent_poly(final,288)
    assert independent_poly(old,288)!=independent_poly(final+[(17,216)],288)
    import kickmix as km
    km.Circuit(circuit_text(final,48,168,72)).to_file(dst,format='kmb')
    read=decode(dst);assert read==final and independent_poly(old,288)==independent_poly(read,288)
    args=(row['normalizer'],row['offset'],row['pairs'],row['node'],o.seed+17,1024)
    native_old=full_native_test(old,*args,binary=source);native_new=full_native_test(read,*args,binary=dst)
    return dict(label=o.label,source_sha=sha,seed_sha=seed_sha,candidate_sha=hashlib.sha256(dst.read_bytes()).hexdigest(),source_ops=len(old),candidate_ops=len(read),source_depth=refdepth,candidate_depth=depth(read),rank_factors=len(terms),literal_tiles=6,source_tile_ops=len(single),native_old=native_old,native_new=native_new,trials=o.trials,screened=len(reports),best=best,unconstrained=unconstrained,exact_binary_poly=True,negative_rejected=True,admission_reports=reports,not_complete_decoder=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('source','destination','summary','output'):p.add_argument(x)
    p.add_argument('--label',required=True);p.add_argument('--seed',type=int,default=538500);p.add_argument('--trials',type=int,default=900);p.add_argument('--seed-source');p.add_argument('--dynamic-terminal',action='store_true');a=p.parse_args()
    res=run(a);Path(a.output).write_text(json.dumps(res,indent=2)+'\n');print({k:v for k,v in res.items()if k!='admission_reports'})

"""Actual SCIENTIA-X window-ML proposals, full-graph exact probability admission."""
import os,sys,hashlib,json,itertools,collections,time,math,random
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[2]
SCX=ROOT/'qos-nexus/repos/non-neural-program-search/src'
R2=ROOT/'qos-r2/qec'
PINS={SCX/'qec_x_temporal.py':'cf0e25ad711ee1eb978237d75f0894117680bf5160c6da90ceb0e6f0b87db6df',
 R2/'graph_bound.py':'5d2f6fc1cbe42988a37cb4d89a01b311027f69563f84ec3318e99d5675bef8c6',
 R2/'tie_replay.py':'915d4bf541797c4b2b4030f3c0c2c29703296f1e84248b9783dd13087cf30c4d',
 ROOT/'qos-r3/qec/receipt.json':'fe0ff6f362598096bea14152b5df03e1201a746de544caef4224c9b83f91d4c9'}
PROBLEM_ID='6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116'
PILOT_SHA='f81771dcdecfa13f7a7f6ccdd90a6d6a33f9cf9ed7a2042de17226455b1f8e0d'
COMMIT='e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def imports():
    for path,pin in PINS.items():
        if sha(path)!=pin:raise ValueError('pinned source changed')
    sys.path[:0]=[str(SCX),str(R2)]
    import qec_x_temporal,graph_bound,tie_replay,numpy as np,stim,pymatching
    return qec_x_temporal,graph_bound,tie_replay,np,stim,pymatching
def signature(edge,N):
    u,v,l,p,m=edge
    return (1<<u)^((1<<v) if v<N else 0),l,m
def windows(c):
    coords=c.get_detector_coordinates()
    layers=sorted(set(int(v[-1]) for v in coords.values()))
    return [tuple(i for i,v in coords.items() if int(v[-1]) in subset)
            for length in (1,2) for subset in [layers[t:t+length] for t in range(len(layers)-length+1)]]
def proposals(c,edges,scx):
    N=c.num_detectors;out=collections.defaultdict(set);info=[]
    for window in windows(c):
        index={v:i for i,v in enumerate(window)};rows=[]
        for u,v,l,p,m in edges:
            if u not in index or (v<N and v not in index):continue
            local=(1<<index[u])^((1<<index[v]) if v<N else 0)
            rows.append({'detector_signature_mask':local,'observable_mask':l,'probability':float(p)})
        dem={'status':'BUILT','detector_count':len(window),'observables':[0],'merged_faults':rows}
        r=scx.exact_ml_decoder_table(dem,max_states=1<<18)
        if r['status']!='BUILT':raise ValueError('proposal refused')
        for packed,logical in enumerate(r['observable_for_detector_record']):
            global_s=sum(1<<j for i,j in enumerate(window) if packed>>i&1)
            out[global_s].add(int(logical))
        info.append({'detectors':list(window),'merged_edges':len(rows),'states':r['states']})
    return out,info
def exact_masses(edges,N,targets,max_weight=4):
    # All probabilities represented with common exact denominator 1000^sum multiplicities.
    sig=[signature(e,N) for e in edges]
    mcount=collections.Counter(m for s,l,m in sig)
    D=1000**sum(m*k for m,k in mcount.items())
    a={m:(1000**m-998**m)//2 for m in mcount}
    b={m:1000**m-a[m] for m in mcount}
    assert all(Fraction(a[m],1000**m)==p for u,v,l,p,m in edges)
    masses={}
    for counts in itertools.product(*(range(min(mcount[m],max_weight)+1) for m in sorted(mcount))):
        if sum(counts)>max_weight:continue
        ways=1;mass=1
        for m,num in zip(sorted(mcount),counts):
            ways*=math.comb(mcount[m],num)
            mass*=a[m]**num*b[m]**(mcount[m]-num)
        masses[counts]=(mass,ways)
    total=sum(x*w for x,w in masses.values())
    counts=0;observed={}
    for k in range(max_weight+1):
        for inds in itertools.combinations(range(len(sig)),k):
            s=l=0;cnt=[0]*3
            for i in inds:
                x,y,m=sig[i];s^=x;l^=y;cnt[m-1]+=1
            if targets is None or s in targets:
                row=observed.setdefault(s,[0,0]);row[l]+=masses[tuple(cnt)][0]
            counts+=1
    assert counts==sum(w for mass,w in masses.values())
    return D,D-total,observed,counts
def admitted_table(proposals,observed,tail):
    out={}
    for s,opts in proposals.items():
        m0,m1=observed.get(s,(0,0))
        diff=m1-m0
        if abs(diff)>tail:
            win=int(diff>0)
            if win in opts:out[s]=win
    return out
def exact_check(table,observed,tail):
    for s,win in table.items():
        if type(s)!=int or type(win)!=int or win not in (0,1):raise ValueError('malformed logical')
        masses=observed.get(s,[0,0])
        if masses[win]-masses[win^1]<=tail:raise ValueError('unproved posterior')
def observed_pred(np,ds,table,base):
    # 24 detector bits; pack little endian into uint32.
    pack=(ds.astype(np.uint32)@(np.uint32(1)<<np.arange(ds.shape[1],dtype=np.uint32)))
    pred=base.copy();changed=0
    for i,packed in enumerate(pack):
        win=table.get(int(packed))
        if win is not None and win!=int(pred[i,0]):
            pred[i,0]=win;changed+=1
    return pred,changed
def bits(np,states,N):
    return ((np.asarray(states,dtype=np.uint32)[:,None]>>np.arange(N,dtype=np.uint32))&1).astype(np.uint8)
def pstr(x,D):return str(Fraction(x,D))
def basis_study(b,scx,gb,tr,np,shots=5000000):
    c=gb.make_circuit(b,3);dem,es,_=gb.graph_from_dem(c);N=c.num_detectors
    prop,ps=proposals(c,es,scx);D,tail,obs,count=exact_masses(es,N,None)
    table=admitted_table(prop,obs,tail);exact_check(table,obs,tail)
    if not table:raise ValueError('no admitted candidates')
    # Deliberately invert each selected bit: every mutant must fail exact admission.
    for s,win in table.items():
        try:exact_check({s:win^1},obs,tail)
        except ValueError:pass
        else:raise ValueError('bad logical control accepted')
    certs=[{'syndrome':s,'logical':win,'margin_numerator':str(obs[s][win]-obs[s][win^1])} for s,win in sorted(table.items())]
    states=sorted(table);all_states=sorted(obs);all_bits=bits(np,all_states,N);samples=[];baseline_fail=candidate_fail=changed_total=0
    corrected=broken=0
    for i in range(10):
        seed=8506300+(b=='z')*100+i
        m,*_=tr.weighted_decoder(c,es,seed)
        pred=m.decode_batch(bits(np,states,N))[:,0]
        changed=[s for s,p in zip(states,pred) if table[s]!=int(p)]
        full_pred=m.decode_batch(all_bits)[:,0]
        baseline_risk=sum(obs[s][int(v)^1] for s,v in zip(all_states,full_pred))
        candidate_risk=sum(obs[s][table.get(s,int(v))^1] for s,v in zip(all_states,full_pred))
        margin=sum(obs[s][table[s]]-obs[s][table[s]^1] for s in changed)
        # Disjoint changed-syndrome classes: omitted probability charged once.
        low=max(0,margin-tail) if changed else 0
        # The single-syndrome proof also ensures positive margin individually.
        ds,o=c.compile_detector_sampler(seed=9606300+(b=='z')*100+i).sample(shots//10,separate_observables=True)
        old=m.decode_batch(ds);new,changes=observed_pred(np,ds,table,old)
        obad=old[:,0]!=o[:,0];nbad=new[:,0]!=o[:,0]
        a=int(obad.sum());f=int(nbad.sum());g=int((obad & ~nbad).sum());h=int((~obad & nbad).sum())
        baseline_fail+=a;candidate_fail+=f;corrected+=g;broken+=h;changed_total+=changes
        samples.append({'decoder_seed':seed,'noise_seed':9606300+(b=='z')*100+i,'changed_syndrome_classes':len(changed),
          'baseline_risk_lower':pstr(baseline_risk,D),'baseline_risk_upper':pstr(baseline_risk+tail,D),
          'candidate_risk_lower':pstr(candidate_risk,D),'candidate_risk_upper':pstr(candidate_risk+tail,D),
          'improvement_probability_lower':pstr(low,D),'improvement_probability_upper':pstr(margin+tail if changed else 0,D),
          'shots':shots//10,'baseline_failures':a,'candidate_failures':f,'corrected':g,'broken':h,'changed_predictions':changes})
    return {'basis':b,'distance':3,'detectors':N,'merged_edges':len(es),'circuit_sha256':hashlib.sha256(str(c).encode()).hexdigest(),
      'dem_sha256':hashlib.sha256(str(dem).encode()).hexdigest(),'actual_scientia_calls':len(ps),'proposer_windows':ps,'proposed_syndromes':len(prop),
      'enumerated_fault_subsets':count,'certified_syndromes':len(table),'tail_probability':pstr(tail,D),
      'probability_denominator':str(D),'tail_numerator':str(tail),'certificates':certs,'tamper_refusals':len(table),
      'shots':shots,'baseline_failures':baseline_fail,'candidate_failures':candidate_fail,
      'corrected':corrected,'broken':broken,'changed_predictions':changed_total,'batches':samples}
def run(output=None):
    scx,gb,tr,np,stim,pymatching=imports()
    if json.loads((ROOT/'qos-nexus-qec/campaign.json').read_text())['problem_id']!=PROBLEM_ID:raise ValueError('campaign mismatch')
    if sha(Path(__file__).parent/'pilot.json')!=PILOT_SHA:raise ValueError('pilot changed')
    t=time.perf_counter_ns();rows=[basis_study(b,scx,gb,tr,np) for b in 'xz']
    out={'passed':True,'scope':'d3 actual frozen R2 phenomenological local graph; independent p=0.001 data/readout, ideal gates/reset; no d11/d13 or physical error claim',
       'source_commit':COMMIT,'problem_id':PROBLEM_ID,'initial_pilot_sha256':PILOT_SHA,'source_pins':{str(k.relative_to(ROOT)):v for k,v in PINS.items()},'runtime':{'stim':stim.__version__,'pymatching':pymatching.__version__,'numpy':np.__version__},
       'baseline':'randomized cardinality first, independent seeded secondary weights range64; same full graph and noise model',
       'candidate':'SCIENTIA-X local ML proposal, integer full-graph posterior margin certification; unproven syndromes fall back unchanged',
       'rows':rows,'wall_ns':time.perf_counter_ns()-t}
    p=Path(output) if output is not None else Path(__file__).parent/'rerun-receipt.json';p.write_bytes(canon(out)+b'\n')
    print(json.dumps({**out,'rows':[{k:v for k,v in r.items() if k not in ('certificates','batches','probability_denominator','tail_numerator','tail_probability','proposer_windows')} for r in rows]},indent=2))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--output');args=parser.parse_args();run(args.output)

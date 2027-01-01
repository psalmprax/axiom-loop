from model import *
import pymatching,math
from scipy.stats import beta
from collections import deque
from collections import defaultdict
def noisify(src,p=.001):
    allq=set(src.get_final_qubit_coordinates());used=set();finished=set();out=stim.Circuit()
    counts=Counter()
    for ins in src:
        op=ins.name;t=ins.targets_copy()
        if op=='TICK':
            idle=sorted(allq-used-finished)
            if idle:out.append('DEPOLARIZE1',idle,p);counts['idle_tick_locations']+=len(idle)
            out.append(ins);used.clear();counts['ticks']+=1
        elif op in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS'):out.append(ins)
        else:
            q=[v.value for v in t];req(len(q)==len(set(q))and not used.intersection(q),'schedule overlap')
            used.update(q)
            if op in ('M','MX','MR','MRX'):
                err='Z_ERROR'if 'X'in op else 'X_ERROR'
                out.append(err,q,p);out.append(ins);counts['readout_locations']+=len(q)
                if op.startswith('MR'):out.append(err,q,p);counts['reset_locations']+=len(q)
                else:finished.update(q)
            elif op in ('R','RX'):
                out.append(ins);out.append('Z_ERROR'if op=='RX'else 'X_ERROR',q,p);counts['reset_locations']+=len(q)
            elif op=='H':
                out.append(ins);out.append('DEPOLARIZE1',q,p);counts['gate_1q_locations']+=len(q)
            elif op=='CX':
                out.append(ins);out.append('DEPOLARIZE2',q,p);counts['gate_2q_locations']+=len(q)//2
            else:raise ValueError(op)
    req(out.without_noise()==src,'ideal schedule mismatch')
    counts.setdefault('gate_1q_locations',0);return out,dict(counts)
def direct_ideal(b,d):
    src=stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=d).flattened()
    ops=list(src);H=[i for i,x in enumerate(ops)if x.name=='H'];req(len(H)==2*d,'two H layers each round')
    xs={v.value for v in ops[H[0]].targets_copy()}
    req(all({v.value for v in ops[i].targets_copy()}==xs for i in H),'common X ancilla set')
    req(all(ops[j+1].name=='TICK'for j in H),'H tick')
    skip=set(H)|{j+1 for j in H};new=stim.Circuit()
    for i,op in enumerate(ops):
      if i in skip:continue
      if op.name in ('R','MR'):
        for t in op.targets_copy():new.append(op.name+('X'if t.value in xs else ''),[t.value])
      else:new.append(op)
    # Full data/ancilla round measurement equivalence: H conjugates reset
    # state, signed measurement operator and postmeasurement reset exactly.
    # X-type ancillas initialized R before H and MR after H. Arbitrary-data
    # conjugation checks all measured ancilla observables in first round.
    c=stim.Circuit();raw=stim.Circuit()
    for op in ops:
      if op.name=='MR':break
      if op.name in ('H','CX'):c.append(op)
      if op.name=='CX':raw.append(op)
    g=stim.Tableau.from_circuit(c).inverse();f=stim.Tableau.from_circuit(raw).inverse()
    # H before CNOT on known |0> ancillas transforms them to |+>.
    # Compare observable pullbacks after undoing initial H change of chart.
    pre=stim.Circuit();pre.append('H',sorted(xs));pre_t=stim.Tableau.from_circuit(pre)
    req(len(g)==len(f),'tableau size')
    for j in xs:
      P=stim.PauliString(len(g));P[j]=3
      Q=stim.PauliString(len(g));Q[j]=1
      # Need embed H tableau to full width even with fewer indexed qubits.
      left=g(P);right=f(Q)
      # Conjugate H on ancilla coordinates in right, including signed Y.
      initial=stim.Circuit();initial.append('I',len(g)-1);initial.append('H',sorted(xs))
      req(left==stim.Tableau.from_circuit(initial)(right),'signed X readout map')
    req(src.num_measurements==new.num_measurements and src.num_detectors==new.num_detectors and src.num_observables==new.num_observables,'record count')
    req([str(i)for i in src if i.name in ('DETECTOR','OBSERVABLE_INCLUDE')]==[str(i)for i in new if i.name in ('DETECTOR','OBSERVABLE_INCLUDE')],'record maps')
    req(not new.detector_error_model().num_errors,'ideal deterministic')
    return new
def matching(q,ids):
    m=pymatching.Matching();n=len(ids);bound=[]
    for ds,l in sorted(q):
      prob=Fraction(q[(ds,l)],15000);w=max(1,round(math.log(float((1-prob)/prob))/(2*math.log(1.01))))
      if len(ds)==1:u,v=ds[0],n;bound.append(n);n+=1
      else:u,v=ds
      m.add_edge(u,v,fault_ids={0}if l else set(),weight=w)
    m.set_boundary_nodes(set(bound));req(m.num_detectors==len(ids),'decoder size')
    return m
def graphcheck(c,counts,b,d):
    f=ROOT/f'qos-nexus-qec-r5/certificate/optimized-graph-{b}{d}.json'
    if not f.exists():return None
    r=json.loads(f.read_text());q,ids,info=project(c)
    req(ids==r['selected_detector_ids'],'graph projection')
    req(hashlib.sha256(str(c).encode()).hexdigest()==r['circuit_sha256'],'graph circuit')
    obs={}
    for u,v,l,num,w,top in r['graph']:
      k=((u,),l)if v>=len(ids)else ((u,v),l);obs[k]=num
      p=Fraction(num,15000);a=Fraction(101,100)**w
      req(Fraction(top,10**9)>=(1-p)/a+p*a,'graph moment')
    req(obs==q,'graph edge exact')
    # shortest unweighted logical boundary path independently.
    adj=defaultdict(list)
    for u,v,*_ in r['graph']:adj[u].append(v);adj[v].append(u)
    dist={v:0 for v in r['boundary0']};todo=deque(dist)
    while todo:
      a=todo.popleft()
      for z in adj[a]:
        if z not in dist:dist[z]=dist[a]+1;todo.append(z)
    req(min(dist[z]for z in r['boundary1'])==r['shortest_logical_boundary_path'],'boundary path')
    cert=ROOT/f'qos-nexus-qec-r5/certificate/optimized-{b}{d}.json'
    t=json.loads(cert.read_text())if cert.exists()else None
    rr=dict(graph_sha256=sha(f),exact_edges=len(q),actual_fault_alternatives=info['total_alternatives'],zero_projected=info['zero_projected_alternatives'],shortest_boundary_path=r['shortest_logical_boundary_path'])
    if t:
      req(t['physical_location_census']==counts and t['new_graph_sha256']==sha(f),'proof actual pins')
      req(all(t['projection'][k]==v for k,v in info.items()),'proof census')
      u=Fraction(t['per_memory_upper']);req(u==min(1,Fraction(t['finite_upper'])+Fraction(t['tail_upper'])),'finite+tail exact')
      req(Fraction(t['one_basis_10M_union_upper'])==min(1,10_000_000*u),'normalization')
      rr.update(certificate_sha256=sha(cert),per_memory_upper=str(u),ten_million_basis_upper=str(min(1,10_000_000*u)),bound_arithmetic_verified=True)
    return rr
def main():
 d=ROOT/'qos-nexus-qec-r5/extraction';p=d/'fresh.json';r=json.loads(p.read_text());rows=[]
 for row in r['rows']:
    b,dist=row['basis'],row['distance'];direct=row['direct']
    if direct:c,counts=noisify(direct_ideal(b,dist))
    else:c,counts=construct(b,dist)
    req(hashlib.sha256(str(c).encode()).hexdigest()==row['circuit_sha256'] and counts==row['counts'],'circuit/counts')
    de=c.detector_error_model(decompose_errors=True);req(hashlib.sha256(str(de).encode()).hexdigest()==row['dem_sha256'],'DEM')
    req(len(de.shortest_graphlike_error())==row['graphlike_distance'],'graph distance')
    a=dict(basis=b,distance=dist,direct=direct,circuit_sha256=row['circuit_sha256'],counts=counts,shortest_graphlike_distance=row['graphlike_distance'],replayed=False)
    if dist in (3,11):
      q,ids,info=project(c);m=matching(q,ids)
      s=c.compile_detector_sampler(seed=row['seed']);h=hashlib.sha256();fails=uncorrected=0
      for start in range(0,row['shots'],4096):
        ds,o=s.sample(min(4096,row['shots']-start),separate_observables=True,bit_packed=True)
        a0=np.packbits(np.unpackbits(ds,axis=1,bitorder='little')[:,ids],axis=1,bitorder='little')
        pred=m.decode_batch(a0,bit_packed_shots=True,bit_packed_predictions=True)
        fails+=int(np.sum(pred!=o));uncorrected+=int(o.sum());h.update(a0.tobytes());h.update(o.tobytes());h.update(pred.tobytes())
      req(h.hexdigest()==row['sample_sha256']and fails==row['failures']and uncorrected==row['uncorrected'],'native sample')
      a.update(replayed=True,actual_shots=row['shots'],failures=fails,sample_sha256=h.hexdigest())
    rows.append(a)
 graphs=[]
 for dist in (13,31):
    for b in 'xz':
      c,counts=noisify(direct_ideal(b,dist))
      a=graphcheck(c,counts,b,dist)
      if a:graphs.append(dict(basis=b,distance=dist,**a))
 result=dict(passed=True,producer_receipt_sha256=sha(p),source_sha256=sha(d/'schedule.py'),all_circuit_fingerprints=len(rows),actual_samples_replayed=sum(x.get('actual_shots',0)for x in rows),rows=rows,optimized_graphs=graphs,scope='Actual native RX/MRX assumption verified on arbitrary-data signed measurement maps and exact record maps. Noise per operation, including idle ticks. Direct schedule changes locations/cost; distinct explicit hardware instruction assumption, no hardware claim. Replayed samples not ultra-rare target. New optimized graph and finite+tail arithmetic checked independently; mathematical transfer separate.')
 (HERE/'extraction-independent.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()

"""Audit combined common-noise circuit experiment, actual X-basis instruction semantics."""
from extraction_check import *
from scipy.stats import binomtest
sys.path.insert(0,str(ROOT/'qos-nexus-qec-r5/geometry'))
from toric import circuit
def native(src,rounds):
    ops=list(src);H=[i for i,x in enumerate(ops)if x.name=='H'];req(len(H)==2*rounds,'H layers');xs={v.value for v in ops[H[0]].targets_copy()}
    req(all({v.value for v in ops[i].targets_copy()}==xs and ops[i+1].name=='TICK'for i in H),'common X-check basis')
    skip=set(H)|{i+1 for i in H};new=stim.Circuit()
    for i,op in enumerate(ops):
      if i in skip:continue
      if op.name in ('R','MR'):
        for t in op.targets_copy():new.append(op.name+('X'if t.value in xs else ''),[t.value])
      else:new.append(op)
    req([str(i)for i in src if i.name in ('DETECTOR','OBSERVABLE_INCLUDE')]==[str(i)for i in new if i.name in ('DETECTOR','OBSERVABLE_INCLUDE')],'record maps')
    req(src.num_measurements==new.num_measurements,'measurement count')
    # Signed arbitrary-data Heisenberg measurement equivalence; check all
    # ancillas rather than just deterministic initialized-state samples.
    c=stim.Circuit();raw=stim.Circuit()
    for op in ops:
      if op.name=='MR':break
      if op.name in ('H','CX'):c.append(op)
      if op.name=='CX':raw.append(op)
    g=stim.Tableau.from_circuit(c).inverse();f=stim.Tableau.from_circuit(raw).inverse()
    actual=stim.Circuit();actual.append('I',len(g)-1);actual.append('H',sorted(xs));a=stim.Tableau.from_circuit(actual)
    for j in xs:
      P=stim.PauliString(len(g));P[j]=3;Q=stim.PauliString(len(g));Q[j]=1
      req(g(P)==a(f(Q)),'arbitrary-data signed measurement map')
    return new
def main():
 d=ROOT/'qos-nexus-qec-r5/core';p=d/'joint.json';r=json.loads(p.read_text());rows=[]
 for row in r['rows']:
    k=row['geometry'];b=row['basis'];dist=row['distance'];n=row['rounds'];prob=float(row['p'])
    src=circuit(dist,b,0,n).without_noise()if k=='periodic'else stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=dist,rounds=n).flattened()
    if row['native_x']:src=native(src,n)
    c,counts=noisify(src,prob);req(counts==row['counts'],'common noise counts')
    dem=c.detector_error_model(decompose_errors=True);e=row['evidence']
    req(hashlib.sha256(str(c).encode()).hexdigest()==e['circuit_sha256'] and hashlib.sha256(str(dem).encode()).hexdigest()==e['dem_sha256'],'circuit/DEM')
    req(len(c.get_final_qubit_coordinates())==row['modeled_qubits']and c.num_observables==row['logical_lanes'],'resource lanes')
    req(len(dem.shortest_graphlike_error())==row['graphlike_distance'],'distance')
    a=dict(distance=dist,basis=b,geometry=k,native_x=row['native_x'],p=row['p'],replayed=False,circuit_sha256=e['circuit_sha256'])
    if prob==.001 and dist in (5,6):
      ms=[pymatching.Matching.from_detector_error_model(dem),pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)]
      shots=row['ordinary']['block']['shots'];h=hashlib.sha256();predhash=[hashlib.sha256(),hashlib.sha256()];sampler=c.compile_detector_sampler(seed=row['seed'])
      lane=np.zeros((2,c.num_observables),np.int64);bl=[0,0];dg=[0,0]
      for i in range(0,shots,4096):
        s,o=sampler.sample(min(4096,shots-i),separate_observables=True,bit_packed=True);h.update(s.tobytes());h.update(o.tobytes());ff=[]
        for j,m in enumerate(ms):
          pred=m.decode_batch(s,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=bool(j));predhash[j].update(pred.tobytes())
          err=np.unpackbits(pred^o,axis=1,bitorder='little')[:,:c.num_observables].astype(bool)
          lane[j]+=err.sum(axis=0);z=err.any(axis=1);bl[j]+=int(z.sum());ff.append(z)
        dg[0]+=int((ff[0]&~ff[1]).sum());dg[1]+=int((ff[1]&~ff[0]).sum())
      req(h.hexdigest()==e['sample_sha256']and [x.hexdigest()for x in predhash]==e['prediction_sha256'],'sample hash')
      for j,name in enumerate(('ordinary','correlated')):
        req(bl[j]==row[name]['block']['fails']and list(lane[j])==[x['fails']for x in row[name]['lanes']],'actual lane/block counts')
      req(dg==[row['paired_disagreements']['correlated_only_correct'],row['paired_disagreements']['ordinary_only_correct']],'paired counts')
      req(abs((binomtest(dg[0],sum(dg),.5).pvalue if sum(dg)else 1)-row['paired_disagreements']['exact_two_sided_p'])<1e-14,'paired exact test')
      a.update(replayed=True,actual_shots=shots,ordinary_block_failures=bl[0],correlated_block_failures=bl[1],all_sample_hashes_equal=True)
    rows.append(a)
 out=dict(passed=True,producer_receipt_sha256=sha(p),all_circuit_fingerprints=len(rows),actual_samples_replayed=sum(x.get('actual_shots',0)for x in rows),rows=rows,scope='Common full per-operation/idle/reset/readout categorical noise, direct native RX/MRX assumption; actual selected same-seed software shots replayed both decoders and paired exact tests. Geometry variants differ code distance and footprint; not universal decoder superiority or ultra-rare target/hardware.')
 (HERE/'joint-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()

"""Actual vendor-source interoperability and independent CPU decoder comparison."""
import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import stim
import pymatching
from logical import circuit, noisy, single_faults, require, EDGES, shortest
from compare import panel


def microsoft():
    import paulimer
    checks = 0
    for target,word in panel().items():
        def compile_(w):
            u=paulimer.CliffordUnitary.identity(3)
            gate=paulimer.CliffordUnitary.from_name("ControlledX",[0,1],2)
            for s in w:
                u.left_mul_clifford(gate,list(EDGES[int(s)]))
            return u
        original=compile_(word)
        selected=compile_(shortest(target)[0])
        for j in range(3):
            require(original.image_x(j)==selected.image_x(j)
                    and original.image_z(j)==selected.image_z(j),"Microsoft Clifford mismatch")
            checks+=2
    return dict(paulimer=importlib.metadata.version("paulimer"),maps=checks//6,
                signed_generator_comparisons=checks)


def load_nvidia(source):
    path=Path(source)/"libs/qec/python/cudaq_qec/plugins/nv_qldpc/tying.py"
    spec=importlib.util.spec_from_file_location("nvidia_tying",path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod,path


def digest(*arrays):
    h=hashlib.sha256()
    for a in arrays:
        h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()


def independent_arrays(dem):
    ops=[i for i in dem.flattened() if i.type=="error"]
    h=np.zeros((dem.num_detectors,len(ops)),dtype=np.uint8)
    o=np.zeros((dem.num_observables,len(ops)),dtype=np.uint8)
    p=[]
    for j,i in enumerate(ops):
        p.append(i.args_copy()[0])
        for t in i.targets_copy():
            if t.is_relative_detector_id():
                h[t.val,j]^=1
            elif t.is_logical_observable_id():
                o[t.val,j]^=1
    return h,o,np.array(p)


def panel_decoder(source,output=None,shots=2048):
    import ldpc
    nv,path=load_nvidia(source)
    if output:
        output=Path(output)
        output.mkdir(parents=True,exist_ok=True)
    rows=[]
    for i,b in enumerate("xz"):
        c,_=noisy(circuit("2020",b,True))
        dem=nv.circuit_dem(c)
        h,o,p=independent_arrays(dem)
        h2,o2,p2=nv.dem_arrays(dem)
        require(all(np.array_equal(a,b) for a,b in zip((h,o,p),(h2,o2,p2))),
                "NVIDIA DEM conversion disagree")
        ds,obs=c.compile_detector_sampler(seed=931721+i).sample(shots,separate_observables=True)
        if output:
            np.savez_compressed(output/f"{b}.npz",H=h,O=o,rates=p,
                                syndromes=ds.astype(np.uint8),observables=obs.astype(np.uint8))
        start=time.process_time_ns()
        bp=ldpc.BpOsdDecoder(h,channel_probs=p,max_iterations=20,logical_observables=o)
        bp_init=time.process_time_ns()-start
        start=time.process_time_ns()
        results=np.array([bp.decode(s.astype(np.uint8)) for s in ds],dtype=np.uint8)
        bp_time=time.process_time_ns()-start
        if results.shape==(shots,h.shape[1]):
            require(np.array_equal(results@h.T%2,ds),"BP-OSD syndrome parity")
            results=results@o.T%2
        require(results.shape==obs.shape,"BP-OSD output shape")
        start=time.process_time_ns()
        lookup,_=single_faults(c)
        graph=stim.DetectorErrorModel()
        for op in c.detector_error_model(decompose_errors=True,ignore_decomposition_failures=True).flattened():
            if op.type=="error":
                sizes=[0]
                for t in op.targets_copy():
                    if t.is_separator():
                        sizes.append(0)
                    elif t.is_relative_detector_id():
                        sizes[-1]+=1
                if any(s not in (1,2) for s in sizes):
                    continue
            graph.append(op)
        match=pymatching.Matching.from_detector_error_model(graph,enable_correlations=True)
        hybrid_init=time.process_time_ns()-start
        start=time.process_time_ns()
        packed=np.packbits(ds,axis=1,bitorder="little")
        pred=match.decode_batch(packed,bit_packed_shots=True,
                                bit_packed_predictions=True,enable_correlations=True)
        for j,row in enumerate(packed):
            pred[j,0]=lookup.get(row.tobytes(),pred[j,0])
        hybrid=np.unpackbits(pred,axis=1,bitorder="little")[:,:3]
        hybrid_time=time.process_time_ns()-start
        require(hybrid.shape==obs.shape,"hybrid output shape")
        rows.append(dict(basis=b,detectors=h.shape[0],columns=h.shape[1],shots=shots,
                         bp_osd_fails=int(np.any(results!=obs,axis=1).sum()),
                         hybrid_fails=int(np.any(hybrid!=obs,axis=1).sum()),
                         bp_osd_init_cpu_ns=bp_init,bp_osd_decode_cpu_ns=bp_time,
                         hybrid_init_cpu_ns=hybrid_init,hybrid_decode_cpu_ns=hybrid_time,
                         matrix_sha256=digest(h,o,p),sample_sha256=digest(ds,obs)))
    return dict(nvidia_commit=subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],
                    text=True).strip(),nvidia_source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                dem_arrays_match=True,ldpc=importlib.metadata.version("ldpc"),
                cpu_baseline="ldpc BP-OSD, not NVIDIA TCBP-JOBS",gpu_execution=False,rows=rows)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--nvidia-source",required=True)
    p.add_argument("--out")
    p.add_argument("--shots",type=int,default=2048)
    args=p.parse_args()
    print(json.dumps(dict(microsoft=microsoft(),decoder=panel_decoder(args.nvidia_source,args.out,args.shots)),
                     indent=2))

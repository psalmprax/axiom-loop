"""Replays frozen baseline, grouped challenger, and independent dense oracle."""
import ctypes as c
import json, math, sys, hashlib, subprocess, statistics as stats
from pathlib import Path
import numpy as np
from baseline_reference import oracle

def main(libpath,benchpath,receipt):
    lib=c.CDLL(str(Path(libpath).resolve()))
    fn=lib.nx_shor_both;fn.argtypes=[c.POINTER(c.c_uint32),c.c_size_t,c.POINTER(c.c_int64),c.c_uint32];fn.restype=c.c_uint32
    dist=lib.nx_shor_dist;dist.argtypes=[c.c_uint32,c.c_uint32,c.c_uint32,c.POINTER(c.c_double),c.POINTER(c.c_uint32),c.c_uint32];dist.restype=c.c_uint32
    cases=bins=base=grouped=improved=0;worst=against_base=0.; factor_runs=order_only=0;counts=[]
    for n in (15,21):
      for a in range(2,n):
        if math.gcd(n,a)!=1:continue
        for t in (4,5,6):
          m=1<<t;exp,expected=oracle(n,a,t);ps=[]
          for which in (0,1):
            r=(c.c_int64*16)();p=(c.c_double*m)();cnt=(c.c_uint32*4)()
            assert fn((c.c_uint32*3)(n,a,t),3,r,which)==0
            assert dist(n,a,t,p,cnt,which)==0
            assert list(r)==expected,(n,a,t,which,list(r),expected)
            worst=max(worst,max(abs(np.array(p)-exp)))
            assert max(abs(np.array(p)-exp))<1e-13
            ps.append(np.array(p))
          against_base=max(against_base,max(abs(ps[0]-ps[1])))
          b,g,ng,nc=cnt
          base+=b;grouped+=g;improved+=g<b;cases+=1;bins+=m
          factor_runs+=expected[9]>0;order_only+=expected[8]>0 and expected[9]==0
          counts.append({"N":n,"base":a,"bits":t,"baseline_terms":b,"grouped_terms":g,"groups":ng,"classes":nc})
    hostile=0
    for args in [(14,3,4),(15,5,5),(21,7,5),(21,0,4),(21,21,4),(21,2,3),(21,2,7),(15,2,4,77),(15,2)]:
      for which in (0,1):
        r=(c.c_int64*16)(*([123]*16));old=list(r)
        assert fn((c.c_uint32*len(args))(*args),len(args),r,which)!=0 and list(r)==old
      hostile+=1
    timing={}
    bench=str(Path(benchpath).resolve())
    for name,k,reps in [('cold',1,21),('warm',200,9)]:
      samples=[[],[]];checks=[]
      for i in range(reps):
        observed=[]
        for which in (i%2,1-i%2):
          ts,check=map(int,subprocess.check_output([bench,str(k),str(which)],text=True).split())
          samples[which].append(ts/(k*54));observed.append(check)
        assert observed[0]==observed[1]
        checks.append(observed[0])
      assert len(set(checks))==1
      med=[stats.median(x) for x in samples]
      timing[name]={"calls_per_variant_process":k*54,"independent_process_pairs":reps,
          "baseline_median_ns_call":med[0],"challenger_median_ns_call":med[1],
          "speedup":med[0]/med[1],"samples_ns_call":samples}
    out={"schema":"nexus.shor.grouped.r13.v1","source_sha256":hashlib.sha256((Path(__file__).parent/"algorithm.rs").read_bytes()).hexdigest(),
         "baseline_sha256":hashlib.sha256((Path(__file__).parent/"baseline.rs").read_bytes()).hexdigest(),
         "cases":cases,"phase_bins":bins,"max_absolute_probability_error_dense":worst,"max_absolute_probability_error_r12":against_base,
         "matched_receipts":cases,"factor_bearing_runs":factor_runs,"order_only_runs":order_only,"unresolved_runs":cases-factor_runs-order_only,
         "hostile_refusals_each":hostile,"case_term_reductions":improved,"baseline_phase_terms":base,"candidate_phase_terms":grouped,
         "phase_term_reduction":1-grouped/base,"case_counts":counts,"timings":timing,
         "scope":"coherent sparse-state simulator arithmetic; no quantum gate or hardware claim"}
    Path(receipt).write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k not in ("case_counts","timings")}))
    for k,v in timing.items():print(k,{x:y for x,y in v.items() if x!="samples_ns_call"})
if __name__=="__main__":main(*sys.argv[1:])

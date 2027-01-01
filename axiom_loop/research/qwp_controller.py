"""Research-only, resumable causal common-layout controller.

No QPU submission or calibration change is performed. Policy and numerical
state are bound to an exact classical delta journal. Resume requires the
expected last head from a separate trusted checkpoint receipt.
"""
import hashlib,json,os,struct,tempfile
from pathlib import Path
import numpy as np
from .qwp_memory import DeltaMemory

def guard(unguarded,weights,gains,discrepancy,thresholds):
    w=np.asarray(weights,dtype=float);g=np.asarray(gains,dtype=float);t=np.asarray(thresholds,dtype=float)
    if type(unguarded)is not int or unguarded not in (0,1) or w.ndim!=1 or not len(w) or t.shape!=w.shape or g.shape!=(2,) or not np.isfinite(w).all() or not np.isfinite(g).all() or not np.isfinite(t).all() or min(w)<0 or not np.isclose(w.sum(),1.) or not np.isfinite(discrepancy) or discrepancy<0 or min(t)<0:raise ValueError("guard inputs")
    return int(unguarded==1 and max(w)>=.995 and min(g)>=.015 and discrepancy<=t[int(w.argmax())])

def _bits(x):return struct.unpack("<Q",struct.pack("<d",float(x)))[0]
def _float(x):return struct.unpack("<d",struct.pack("<Q",x))[0]
def _digest_arrays(arrays):
    h=hashlib.sha256(b"qwp-r14-guard-v1")
    for a in arrays:
        a=np.ascontiguousarray(a,dtype="<f8");h.update(json.dumps(a.shape).encode());h.update(a.tobytes())
    return h.hexdigest()
class GuardedController:
    def __init__(self,likelihoods,risk,thresholds):
        from qwp_adaptive_control import MultiProbeFilter
        self.likelihoods=[np.array(a,dtype=float,copy=True) for a in likelihoods]
        self.filter=MultiProbeFilter(self.likelihoods)
        self.risk=np.array(risk,dtype=float,copy=True);self.thresholds=np.array(thresholds,dtype=float,copy=True);k=self.filter.k
        if len(self.likelihoods)!=4 or self.risk.shape!=(2,2,k) or self.thresholds.shape!=(k,) or not np.isfinite(self.risk).all() or self.risk.min()<0 or self.risk.max()>1 or not np.isfinite(self.thresholds).all() or self.thresholds.min()<0:raise ValueError("controller model")
        self.model_sha256=_digest_arrays([*self.likelihoods,self.risk,self.thresholds]);self.memory=DeltaMemory(k+4,256)
        self.records=[self.memory.transact(self.memory.head,[(0,int(self.model_sha256,16)),(1,0),(2,0),(3,0)]+[(4+i,_bits(v)) for i,v in enumerate(self.filter.weights)])]
    def propose(self,pilots):
        posterior=self.filter.update(pilots);previous=self.memory.read(2)
        selected,loss=self.filter.choose(self.risk.mean(axis=1),previous)
        regime=int(posterior.argmax());discrepancy=0.
        for x,a in zip(pilots,self.likelihoods):
            count=np.bincount(x,minlength=a.shape[1]);p=np.maximum(a[regime],1e-300)
            discrepancy+=float(2*np.sum(count*np.log(np.maximum(count,1)/(count.sum()*p))))
        # Numerical noise can make a theoretical zero deviance slightly negative.
        discrepancy=max(0.,discrepancy);gains=(self.risk[0]-self.risk[1])@posterior
        chosen=guard(selected,posterior,gains,discrepancy,self.thresholds)
        epoch=self.memory.read(1)+1
        self.records.append(self.memory.transact(self.memory.head,[(1,epoch),(2,selected),(3,chosen)]+[(4+i,_bits(v)) for i,v in enumerate(posterior)]))
        return dict(epoch=epoch,layout=chosen,unguarded=selected,weights=posterior.tolist(),gains=gains.tolist(),deviance=discrepancy,head=self.memory.head,scope="research recommendation only")
    def checkpoint(self,path):
        payload=dict(schema="axiom-qpu-r14-controller-v1",model_sha256=self.model_sha256,head=self.memory.head,records=self.records)
        p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(prefix=".qwp-",dir=p.parent)
        try:
            with os.fdopen(fd,"w") as f:json.dump(payload,f,separators=(",",":"),allow_nan=False);f.flush();os.fsync(f.fileno())
            os.replace(tmp,p)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        return self.memory.head
    @classmethod
    def resume(cls,likelihoods,risk,thresholds,path,expected_head):
        obj=cls(likelihoods,risk,thresholds);payload=json.loads(Path(path).read_text())
        if payload["schema"]!="axiom-qpu-r14-controller-v1" or payload["model_sha256"]!=obj.model_sha256 or payload["head"]!=expected_head or not payload["records"] or payload["records"][0]!=obj.records[0]:raise ValueError("checkpoint model/head")
        for r in payload["records"][1:]:
            changes=r["changes"];add=obj.memory.transact(obj.memory.head,[(i,v) for i,_,v,_ in changes])
            if add!=r:raise ValueError("delta journal")
            obj.records.append(add)
        if obj.memory.head!=expected_head or obj.memory.read(1)!=len(obj.records)-1:raise ValueError("checkpoint lineage")
        obj.filter.weights=np.array([_float(obj.memory.read(4+i)) for i in range(obj.filter.k)])
        if not np.isfinite(obj.filter.weights).all() or obj.filter.weights.min()<0 or not np.isclose(obj.filter.weights.sum(),1) or obj.memory.read(2) not in (0,1) or obj.memory.read(3) not in (0,1):raise ValueError("checkpoint state")
        return obj

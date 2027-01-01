"""Optional actual CUDA execution. Never report CPU execution as GPU.
Device kernels classify uint64 dyadic buckets; exact algebraic boundary
refinement stays on host and uses the same independent random-bit contract.
"""
import numpy as np
from .hybrid import Categorical,_thresholds,MAX_BATCH

_CUDA=r'''
extern "C" __global__ void classify(const unsigned long long* tape,
 const unsigned long long* cuts, const unsigned long long* words,
 unsigned int n, unsigned int k, unsigned long long* out) {
 unsigned int i=blockDim.x*blockIdx.x+threadIdx.x;
 if(i>=n)return;
 unsigned long long x=tape[i];
 unsigned int lo=0,hi=k;
 while(lo<hi){unsigned int mid=lo+(hi-lo)/2;if(x>=cuts[mid])lo=mid+1;else hi=mid;}
 out[i]=words[lo];
}
extern "C" __global__ void affine(const unsigned long long* tape,
 const unsigned long long* g,unsigned int n,unsigned int rank,
 unsigned long long base,unsigned long long* out) {
 unsigned int i=blockDim.x*blockIdx.x+threadIdx.x;
 if(i>=n)return;
 unsigned long long x=tape[i],v=base;
 for(unsigned int j=0;j<rank;j++)if((x>>j)&1ULL)v^=g[j];
 out[i]=v;
}
'''
def device():
    import cupy as cp
    if cp.cuda.runtime.getDeviceCount()<1:raise RuntimeError("no CUDA device")
    return cp

def classify(distribution,tape,rng):
    if type(distribution) is not Categorical or not isinstance(tape,np.ndarray) or tape.ndim!=1 or tape.dtype!=np.uint64 or not 1<=len(tape)<=MAX_BATCH or not isinstance(rng,np.random.Generator):
        raise ValueError("device classification input")
    cp=device()
    _,_,cuts,aligned=_thresholds(distribution.weights)
    fn=cp.RawKernel(_CUDA,'classify')
    src=cp.asarray(tape);c=cp.asarray(cuts,dtype=cp.uint64);w=cp.asarray(distribution.words,dtype=cp.uint64)
    out=cp.empty(len(tape),dtype=cp.uint64)
    fn(((len(tape)+255)//256,),(256,),(src,c,w,np.uint32(len(tape)),np.uint32(len(cuts)),out))
    a=cp.asnumpy(out)
    bad=np.asarray([v for v,e in zip(cuts,aligned) if not e],dtype=np.uint64)
    if len(bad):
        idx=np.flatnonzero(np.isin(tape,bad))
        if len(idx):a[idx]=distribution.decode_tape(tape[idx],rng,native=False)
    return a

def affine(support,tape):
    from .factorized import AffineSupport
    if type(support) is not AffineSupport or not isinstance(tape,np.ndarray) or tape.ndim!=1 or tape.dtype!=np.uint64 or not 1<=len(tape)<=MAX_BATCH:
        raise ValueError("device affine input")
    cp=device()
    fn=cp.RawKernel(_CUDA,'affine')
    src=cp.asarray(tape);g=cp.asarray(support.generators,dtype=cp.uint64);out=cp.empty(len(tape),dtype=cp.uint64)
    fn(((len(tape)+255)//256,),(256,),(src,g,np.uint32(len(tape)),np.uint32(support.rank),np.uint64(support.base),out))
    return cp.asnumpy(out)

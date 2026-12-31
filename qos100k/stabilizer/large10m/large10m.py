"""Literal large connected GHZ Clifford circuit; bounded streaming reference.
Scope: exact ideal GHZ in Z/X basis, not general 10M circuit nor physical QEC.
"""
from __future__ import annotations
import argparse,hashlib,json,math,resource,time,platform
from pathlib import Path
import numpy as np
import stim

VERSION='qos.large.ghz.v1'
CHUNK_TARGETS=32768
PARITY=np.array([i.bit_count()&1 for i in range(256)],dtype=np.uint8)
ONES=np.array([i.bit_count() for i in range(256)],dtype=np.uint8)

def build(n:int,basis:str):
    if type(n) is not int or not 1<=n<=10_000_000 or basis not in ('x','z'):
        raise ValueError("outside exact GHZ workload envelope")
    # Parsing complete literal text once avoids quadratic append validation.
    # Bounded chunk construction avoids a list of millions of Python objects.
    import io
    buf=io.StringIO()
    buf.write('H 0\n')
    for i in range(1,n,CHUNK_TARGETS//2):
        j=min(n,i+CHUNK_TARGETS//2)
        buf.write('CX '+' '.join(f'{k-1} {k}' for k in range(i,j))+'\n')
    if basis=='x':
        for i in range(0,n,CHUNK_TARGETS):
            buf.write('H '+' '.join(map(str,range(i,min(n,i+CHUNK_TARGETS))))+'\n')
    for i in range(0,n,CHUNK_TARGETS):
        buf.write('M '+' '.join(map(str,range(i,min(n,i+CHUNK_TARGETS))))+'\n')
    c=stim.Circuit(buf.getvalue())
    buf.close()
    assert c.num_qubits==n and c.num_measurements==n
    return c

def sample(n,basis,shots,seed,method='literal-stim',batch=8,observer=None):
    if type(shots) is not int or not 1<=shots<=8192 or type(seed) is not int or not 0<=seed<2**64:
        raise ValueError("invalid sampler budget")
    if type(batch) is not int or not 1<=batch<=(256 if method=='literal-stim' else 16) or type(n) is not int or not 1<=n<=10_000_000 or basis not in ('x','z'):
        raise ValueError("invalid GHZ workload")
    start=time.perf_counter()
    width=(n+7)//8; mask=(1<<(n%8))-1 if n%8 else 255
    if method=='literal-stim':
        if stim.__version__!='1.16.0': raise RuntimeError("unapproved simulator")
        c=build(n,basis)
        # Proven valid zero support in both bases (even parity in X).
        s=c.compile_sampler(seed=seed,reference_sample=np.zeros(width,dtype=np.uint8))
    elif method=='exact-ghz-support':
        # Independently derived quantum law: in Z two equiprobable strings;
        # in X n−1 independent uniform bits and the final even-parity bit.
        rng=np.random.Generator(np.random.PCG64(seed))
    else: raise ValueError("unknown backend")
    prepared=time.perf_counter()-start
    d=hashlib.sha256(); count={'violations':0,'all_zero':0,'all_one':0,'first_bit_ones':0,'last_bit_ones':0,'shots':0,'total_ones':0}
    for st in range(0,shots,batch):
        k=min(batch,shots-st)
        if method=='literal-stim':
            a=s.sample(shots=k,bit_packed=True)
        elif basis=='z':
            val=rng.integers(0,2,size=k,dtype=np.uint8)*255
            a=np.broadcast_to(val[:,None],(k,width)).copy()
            a[:,-1]&=mask
        else:
            a=rng.integers(0,256,size=(k,width),dtype=np.uint8)
            a[:,-1]&=mask^(1<<((n-1)%8))
            a[:,-1]|=PARITY[np.bitwise_xor.reduce(a,axis=1)]<<((n-1)%8)
        assert a.shape==(k,width) and a.dtype==np.uint8
        assert not np.any(a[:,-1]&(~mask&255))
        d.update(a.tobytes())
        az=~np.any(a,axis=1)
        ao=np.all(a[:,:-1]==255,axis=1)&(a[:,-1]==mask)
        count['all_zero']+=int(az.sum());count['all_one']+=int(ao.sum())
        count['first_bit_ones']+=int((a[:,0]&1).sum())
        count['last_bit_ones']+=int(((a[:,-1]>>((n-1)%8))&1).sum())
        count['total_ones']+=int(ONES[a].sum(dtype=np.uint64))
        count['violations']+=int((~(az|ao)).sum() if basis=='z' else PARITY[np.bitwise_xor.reduce(a,axis=1)].sum())
        count['shots']+=k
        if observer: observer(a)
    upper=-math.expm1(math.log(.025)/shots) if count['violations']==0 else None
    marginals= n>1 and all(.4*shots<count[x]<.6*shots for x in ('first_bit_ones','last_bit_ones'))
    return {'version':VERSION,'passed':count['violations']==0,'method':method,
            'scope':'single connected ideal GHZ chain, complete bitpacked Z or X readout; no arbitrary 10M Clifford/quantum circuit or physical accuracy',
            'qubits':n,'shots':shots,'seed':seed,'basis':basis,'unitary_gate_count':n*(2 if basis=='x' else 1),'measurement_count':n,
            'literal_gates_executed':method=='literal-stim','toffoli_count':0,
            'measurement_sha256':d.hexdigest(),'measurement_bytes_streamed':shots*width,
            'measurement_encoding':'shot-major little-endian bitpacked rows, zero padding',
            'oracle':count,'nontrivial_marginals':marginals,'upper_95_pair_decimal':upper,
            'target_0.05_percent_met':upper is not None and upper<.0005,
            'batch':batch,'prepare_seconds':prepared,'wall_seconds':time.perf_counter()-start,
            'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            'stim_version':stim.__version__,'numpy_version':np.__version__,'machine':platform.machine()}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--n',type=int,default=10_000_000);p.add_argument('--basis',choices=['x','z'],required=True)
    p.add_argument('--shots',type=int,default=64);p.add_argument('--seed',type=int,default=20261231)
    p.add_argument('--method',choices=['literal-stim','exact-ghz-support'],default='literal-stim')
    p.add_argument('--batch',type=int,default=8);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(); r=sample(a.n,a.basis,a.shots,a.seed,a.method,a.batch)
    a.out.write_text(json.dumps(r,sort_keys=True,indent=2)); print(json.dumps(r,sort_keys=True))
    raise SystemExit(0 if r['passed'] else 1)

"""Balanced GHZ circuit and exact streaming readout, scoped Clifford transfer."""
from __future__ import annotations
import argparse,hashlib,io,json,math,platform,resource,tempfile,time
from pathlib import Path
import numpy as np
import stim

VERSION='qos.large.ghz.v2-release-probe'
CHUNK=16384
PARITY=np.array([i.bit_count()&1 for i in range(256)],dtype=np.uint8)
ONES=np.array([i.bit_count() for i in range(256)],dtype=np.uint8)
def validate(n,basis,topology):
    if type(n) is not int or not 1<=n<=10_000_000 or basis not in ('x','z') or topology not in ('chain','balanced'):
        raise ValueError('unsupported exact GHZ workload')

def layers(n,topology='balanced'):
    """Yield disjoint pair-layer index ranges: (src_start, src_end, offset)."""
    validate(n,'z',topology)
    if topology=='chain':
        for i in range(n-1): yield i,i+1,1
    else:
        span=1
        while span<n:
            yield 0,min(span,n-span),span
            span*=2

def geometry(n,topology,basis,readout='rotated'):
    validate(n,basis,topology)
    d=n-1 if topology=='chain' else (n-1).bit_length()
    x_rotation=(basis=='x' and readout=='rotated')
    return {'cx':n-1,'h':1+(n if x_rotation else 0),'cx_depth':d,'unitary_depth':1+d+x_rotation,
            'measurement_depth':1,'measurement_basis':basis,'explicit_basis_rotations':n if x_rotation else 0,'max_entangled_component':n,
            'connectivity_assumption':'arbitrary pair connectivity; physical routing costs excluded'}

def circuit_chunks(n,basis,topology,readout='rotated'):
    validate(n,basis,topology)
    if readout not in ('rotated','native'):raise ValueError('unknown readout')
    yield 'H 0\n'
    if topology=='balanced':yield 'TICK\n'
    if topology=='chain':
        # Literal chronological chain, chunks only serialization; no parallelism.
        for i in range(0,n-1,CHUNK):
            yield 'CX '+' '.join(f'{k} {k+1}' for k in range(i,min(n-1,i+CHUNK)))+'\n'
    else:
        for start,end,offset in layers(n,topology):
            for i in range(start,end,CHUNK):
                yield 'CX '+' '.join(f'{k} {k+offset}' for k in range(i,min(end,i+CHUNK)))+'\n'
            yield 'TICK\n'
    if basis=='x' and readout=='rotated':
        for i in range(0,n,CHUNK*2):
            yield 'H '+' '.join(map(str,range(i,min(n,i+CHUNK*2))))+'\n'
        if topology=='balanced':yield 'TICK\n'
    op='MX' if basis=='x' and readout=='native' else 'M'
    for i in range(0,n,CHUNK*2):
        yield op+' '+' '.join(map(str,range(i,min(n,i+CHUNK*2))))+'\n'

def build(n,basis,topology='balanced',builder='text',readout='rotated'):
    if stim.__version__!='1.16.0': raise RuntimeError('unapproved simulator')
    d=hashlib.sha256(); size=0
    if builder=='text':
        buf=io.StringIO()
        for line in circuit_chunks(n,basis,topology,readout):
            buf.write(line); b=line.encode('ascii');d.update(b);size+=len(b)
        c=stim.Circuit(buf.getvalue());buf.close()
    elif builder=='file':
        # Temporary on-disk stream; removes giant Python text copies at peak.
        # Temporary storage explicitly counted in receipt and auto-deleted.
        with tempfile.TemporaryFile(mode='w+t',encoding='ascii') as f:
            for line in circuit_chunks(n,basis,topology,readout):
                f.write(line); b=line.encode('ascii');d.update(b);size+=len(b)
            f.seek(0);c=stim.Circuit.from_file(f)
    else: raise ValueError('unknown builder')
    assert c.num_qubits==n and c.num_measurements==n
    return c,d.hexdigest(),size

def sample(n,basis,shots,seed,method='literal-stim',topology='balanced',builder='text',batch=256,optimized=True,observer=None,readout='rotated'):
    validate(n,basis,topology)
    if readout not in ('rotated','native'):raise ValueError('unknown readout')
    if type(shots) is not int or not 1<=shots<=8192 or type(seed) is not int or not 0<=seed<2**64:
        raise ValueError('invalid sampler budget')
    if type(batch) is not int or not 1<=batch<=256 or (method=='exact-ghz-support' and n>100_000 and batch>32):
        raise ValueError('invalid batch budget')
    start=time.perf_counter()
    width=(n+7)//8;mask=(1<<(n%8))-1 if n%8 else 255
    h=None;size=0;prep_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    if method=='literal-stim':
        c,h,size=build(n,basis,topology,builder,readout)
        build_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
        s=c.compile_sampler(seed=seed,reference_sample=np.zeros(width,dtype=np.uint8))
        del c  # compiled sampler owns circuit; release redundant original
    elif method=='exact-ghz-support':
        rng=np.random.Generator(np.random.PCG64(seed));build_rss=prep_rss
    else:raise ValueError('unknown method')
    prep=time.perf_counter()-start
    d=hashlib.sha256();counts=dict(violations=0,all_zero=0,all_one=0,first_bit_ones=0,last_bit_ones=0,shots=0,total_ones=0)
    for st in range(0,shots,batch):
        k=min(batch,shots-st)
        if method=='literal-stim': a=s.sample(shots=k,bit_packed=True)
        elif basis=='z':
            val=rng.integers(0,2,size=k,dtype=np.uint8)*255
            a=np.broadcast_to(val[:,None],(k,width)).copy();a[:,-1]&=mask
        else:
            a=rng.integers(0,256,size=(k,width),dtype=np.uint8)
            a[:,-1]&=mask^(1<<((n-1)%8))
            a[:,-1]|=PARITY[np.bitwise_xor.reduce(a,axis=1)]<<((n-1)%8)
        assert a.shape==(k,width) and a.dtype==np.uint8
        assert not np.any(a[:,-1]&(~mask&255))
        if optimized:
            # One zero-copy digest update; vectorized bit-count in bounded
            # column tiles avoids a second full-size allocation.
            assert a.flags.c_contiguous
            d.update(memoryview(a).cast('B'))
            total=0;or_all=np.zeros(k,dtype=np.uint8);and_prefix=np.full(k,255,dtype=np.uint8);xor_all=np.zeros(k,dtype=np.uint8)
            for i in range(0,width,32768):
                q=a[:,i:min(width,i+32768)]
                total+=int(np.bitwise_count(q).sum(dtype=np.uint64))
                or_all|=np.bitwise_or.reduce(q,axis=1)
                xor_all^=np.bitwise_xor.reduce(q,axis=1)
                prefix=a[:,i:min(width-1,i+32768)]
                if prefix.shape[1]:and_prefix&=np.bitwise_and.reduce(prefix,axis=1)
            az=or_all==0;ao=(and_prefix==255)&(a[:,-1]==mask)
            violation=int((~(az|ao)).sum() if basis=='z' else PARITY[xor_all].sum())
        else:
            d.update(a.tobytes());az=~np.any(a,axis=1);ao=np.all(a[:,:-1]==255,axis=1)&(a[:,-1]==mask)
            total=int(ONES[a].sum(dtype=np.uint64))
            violation=int((~(az|ao)).sum() if basis=='z' else PARITY[np.bitwise_xor.reduce(a,axis=1)].sum())
        counts['all_zero']+=int(az.sum());counts['all_one']+=int(ao.sum())
        counts['first_bit_ones']+=int((a[:,0]&1).sum());counts['last_bit_ones']+=int(((a[:,-1]>>((n-1)%8))&1).sum())
        counts['total_ones']+=total;counts['violations']+=violation;counts['shots']+=k
        if observer:observer(a)
    upper=-math.expm1(math.log(.025)/shots) if counts['violations']==0 else None
    return {'version':VERSION,'passed':counts['violations']==0,'scope':'single connected ideal GHZ state, no arbitrary 10M circuit or hardware noise',
            'method':method,'literal_gates_executed':method=='literal-stim','topology':topology,'basis':basis,'qubits':n,'shots':shots,'seed':seed,
            'geometry':geometry(n,topology,basis,readout),'readout':readout,'toffoli_count':0,'measurement_bits':n,'measurement_bytes_streamed':shots*width,
            'measurement_sha256':d.hexdigest(),'measurement_encoding':'shot-major little-endian bitpacked rows, zero padding',
            'circuit_text_sha256':h,'circuit_text_bytes':size,'builder':builder,'temporary_storage_bytes':size if builder=='file' else 0,
            'optimized_readout':optimized,'oracle':counts,'upper_95_pair_decimal':upper,'target_0.05_percent_met':upper is not None and upper<.0005,
            'batch':batch,'prepare_seconds':prep,'wall_seconds':time.perf_counter()-start,'build_peak_rss_bytes':build_rss,
            'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            'stim_version':stim.__version__,'numpy_version':np.__version__,'machine':platform.machine()}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--n',type=int,required=True);p.add_argument('--basis',choices=['x','z'],required=True)
    p.add_argument('--shots',type=int,default=64);p.add_argument('--seed',type=int,default=20270101)
    p.add_argument('--method',choices=['literal-stim','exact-ghz-support'],default='literal-stim');p.add_argument('--topology',choices=['chain','balanced'],default='balanced')
    p.add_argument('--builder',choices=['text','file'],default='text');p.add_argument('--readout',choices=['rotated','native'],default='rotated');p.add_argument('--batch',type=int,default=256);p.add_argument('--old-readout',action='store_true');p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();r=sample(a.n,a.basis,a.shots,a.seed,a.method,a.topology,a.builder,a.batch,not a.old_readout,readout=a.readout)
    a.out.write_text(json.dumps(r,sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True));raise SystemExit(0 if r['passed'] else 1)

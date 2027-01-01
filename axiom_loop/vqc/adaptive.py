"""Exact interval-compressed VQC with bounded dense fallback.

Ownership is represented by disjoint immutable lease intervals rather than
repeated per-slot metadata. Product states and aligned disjoint Bell components
use exact labels modulo global phase. Runs are not a generic quantum state.
Single trusted writer; no external mutation of internal representations.
"""
from bisect import bisect_left,bisect_right
from dataclasses import asdict,dataclass
from pathlib import Path
import json,os,sys,tempfile,zipfile
import numpy as np
from .memory import Lease,PRODUCT,LABELS,MAX_CAPACITY,MAX_EPOCH,hash_file
from .native import configured

@dataclass(frozen=True,slots=True)
class Run:
    start:int
    stop:int
    code:int

@dataclass(frozen=True,slots=True)
class Binary:
    bits:np.ndarray
    count:int
    ones:int
    c0:int=0
    c1:int=1

def _merge(runs):
    out=[]
    for r in runs:
        if out and out[-1].stop==r.start and out[-1].code==r.code:
            out[-1]=Run(out[-1].start,r.stop,r.code)
        else:out.append(r)
    return tuple(out)
def _split_map(runs,a,b,fn):
    out=[]
    for r in runs:
        if r.stop<=a or r.start>=b:out.append(r);continue
        if r.start<a:out.append(Run(r.start,a,r.code))
        out.append(Run(max(a,r.start),min(b,r.stop),fn(r.code)))
        if r.stop>b:out.append(Run(b,r.stop,r.code))
    return _merge(out)
def _selected(runs,a,b):
    return [r for r in runs if r.start<b and r.stop>a]
def _materialize(runs,n,start=0):
    v=np.empty(n,dtype=np.uint8)
    for r in runs:
        a=max(start,r.start);b=min(start+n,r.stop)
        if a>=b:continue
        s=v[a-start:b-start]
        if r.code<6:s.fill(r.code)
        else:
            # r.start is aligned to the global address in its lease.
            s[::2]=r.code if (a-r.start)%2==0 else 10
            s[1::2]=10 if (a-r.start)%2==0 else r.code
    return v
def _run_bytes(runs):
    # Fixed conservative per-run accounting; avoids mutable interpreter object-size effects.
    # Includes tuple, slotted record and integer objects; not total process RSS.
    return 40+192*len(runs)
def _repr_bytes(v):
    if isinstance(v,Binary):return int(sys.getsizeof(v.bits))+256
    return int(sys.getsizeof(v)) if isinstance(v,np.ndarray) else _run_bytes(v)
def _pack(v,ones):return Binary(np.packbits(v,bitorder="little"),len(v),ones)


class AdaptiveMemory:
    def __init__(self,capacity=10_000_000,max_resident_bytes=256*1024**2,max_runs=4096):
        if type(capacity)is not int or not 1<=capacity<=MAX_CAPACITY:raise ValueError("capacity")
        if type(max_resident_bytes)is not int or max_resident_bytes<4096:raise ValueError("resident budget")
        if type(max_runs)is not int or not 1<=max_runs<=16384:raise ValueError("run cap")
        self.capacity=capacity;self.max_resident_bytes=max_resident_bytes;self.max_runs=max_runs
        self._leases={};self._states={};self._intervals=[];self._next_epoch=1;self.active=0;self._bytes=0;self.native=configured()
    @property
    def resident_bytes(self):return self._bytes
    def _range(self,l,offset=0,count=None):
        if type(l)is not Lease or self._leases.get(l.epoch)!=l:raise ValueError("stale or foreign lease")
        if type(offset)is not int or offset<0:raise ValueError("offset")
        if count is None:count=l.count-offset
        if type(count)is not int or count<=0 or offset+count>l.count:raise ValueError("range")
        return offset,offset+count
    def _admit(self,n,old=0):
        if self._bytes-old+n>self.max_resident_bytes:raise MemoryError("resident representation budget")
    def allocate(self,start,count,owner):
        if any(type(x)is not int for x in (start,count,owner)) or start<0 or count<=0 or start+count>self.capacity or not 1<=owner<=MAX_EPOCH:raise ValueError("allocation")
        if self._next_epoch>MAX_EPOCH or len(self._leases)>=65536:raise ValueError("lease limit")
        i=bisect_left(self._intervals,(start,))
        if (i and self._intervals[i-1][1]>start) or (i<len(self._intervals) and self._intervals[i][0]<start+count):raise ValueError("overlap")
        runs=(Run(0,count,0),);cost=_repr_bytes(runs)+512 # fixed conservative lease/index accounting
        self._admit(cost)
        l=Lease(owner,start,count,self._next_epoch);self._next_epoch+=1
        self._leases[l.epoch]=l;self._states[l.epoch]=runs;self._intervals.insert(i,(start,start+count,l.epoch));self.active+=count;self._bytes+=cost
        return l
    def _set(self,l,v):
        old=_repr_bytes(self._states[l.epoch])
        if not isinstance(v,(np.ndarray,Binary)) and len(v)>self.max_runs:
            self._admit(l.count+128,old)
            v=_materialize(v,l.count)
        new=_repr_bytes(v);self._admit(new,old)
        self._states[l.epoch]=v;self._bytes+=new-old
    def materialize(self,l,offset=0,count=None):
        a,b=self._range(l,offset,count);v=self._states[l.epoch]
        if b-a>self.max_resident_bytes:raise MemoryError("materialization budget")
        if isinstance(v,Binary):return self._unpack(v,a,b)
        if isinstance(v,np.ndarray):return v[a:b].copy()
        if self.native:
            out=self.native.expand_runs(np.fromiter((r.stop for r in v),dtype="<u8"),np.fromiter((r.code for r in v),dtype=np.uint8),a,b-a)
            if out is not None:return out
        return _materialize(v,b-a,a)
    def _unpack(self,v,a,b):
        if self.native:return self.native.unpack_binary(v.bits,a,b-a,v.c0,v.c1)
        x=np.unpackbits(v.bits[a//8:(b+7)//8],bitorder="little")[a%8:a%8+b-a]
        return np.asarray([v.c0,v.c1],dtype=np.uint8)[x]
    def _dense(self,l,v):
        self._admit(l.count+128,_repr_bytes(v))
        return self._unpack(v,0,l.count) if isinstance(v,Binary) else _materialize(v,l.count)

    def lookup_handle(self,handle,owner):
        if type(handle)is not int or not 0<handle<1<<64 or type(owner)is not int:raise ValueError("handle")
        epoch,addr=handle>>32,handle&MAX_EPOCH;l=self._leases.get(epoch)
        if l is None or l.owner!=owner or not l.start<=addr<l.start+l.count:raise ValueError("stale or foreign handle")
        offset=addr-l.start;v=self._states[epoch]
        if isinstance(v,np.ndarray):return addr,int(v[offset])
        if isinstance(v,Binary):return addr,v.c1 if (int(v.bits[offset//8])>>(offset%8))&1 else v.c0
        # Runs capped at max_runs. Binary search without building auxiliary lists.
        lo,hi=0,len(v)
        while lo<hi:
            mid=(lo+hi)//2
            if v[mid].stop<=offset:lo=mid+1
            else:hi=mid
        r=v[lo]
        return addr,r.code if r.code<6 or (offset-r.start)%2==0 else 10
    def _hist(self,v):
        if isinstance(v,np.ndarray):return self.native.count_labels(v) if self.native else np.bincount(v,minlength=11).tolist()
        if isinstance(v,Binary):
            h=[0]*11;h[v.c0]=v.count-v.ones;h[v.c1]=v.ones;return h
        h=[0]*11
        for r in v:
            n=r.stop-r.start
            if r.code<6:h[r.code]+=n
            else:h[r.code]+=n//2;h[10]+=n//2
        return h
    def state_counts(self,l):
        self._range(l);return self._hist(self._states[l.epoch])
    def _mapping(self,l,mapping,offset=0,count=None):
        a,b=self._range(l,offset,count);v=self._states[l.epoch]
        if isinstance(v,Binary):
            if a==0 and b==l.count:
                self._set(l,Binary(v.bits,v.count,v.ones,int(mapping[v.c0]),int(mapping[v.c1])));return
            v=self._dense(l,v);self._set(l,v)
        if isinstance(v,np.ndarray):
            s=v[a:b]
            if np.any(s>=6):raise ValueError("entangled component")
            if self.native:self.native.apply_prevalidated(s,mapping)
            else:s[:]=mapping[s]
        else:
            if any(r.code>=6 for r in _selected(v,a,b)):raise ValueError("entangled component")
            self._set(l,_split_map(v,a,b,lambda c:int(mapping[c])))
    def apply(self,l,gate,offset=0,count=None):
        if type(gate)is not str or gate not in PRODUCT:raise ValueError("gate")
        self._mapping(l,PRODUCT[gate],offset,count)
    def apply_sequence(self,l,gates,offset=0,count=None):
        if not isinstance(gates,(tuple,list)) or not 1<=len(gates)<=128 or any(type(g)is not str or g not in PRODUCT for g in gates):raise ValueError("gate sequence")
        mapping=np.arange(6,dtype=np.uint8)
        for g in gates:mapping=PRODUCT[g][mapping]
        self._mapping(l,mapping,offset,count)
        return dict(logical_gates=len(gates),passes=1)
    def apply_program(self,l,operations):
        """Compile a batch of range-restricted product Clifford words jointly.
        Each disjoint interval receives the composition of all covering operations.
        Admission and gate validation precede any mutation.
        """
        self._range(l)
        if not isinstance(operations,(list,tuple)) or not 1<=len(operations)<=512:raise ValueError("program budget")
        ops=[];endpoints=[0,l.count]
        for item in operations:
            if not isinstance(item,(tuple,list)) or len(item)!=3:raise ValueError("range operation")
            a,b,gates=item
            if type(a)is not int or type(b)is not int or not 0<=a<b<=l.count or not isinstance(gates,(list,tuple)) or not 1<=len(gates)<=128 or any(type(g)is not str or g not in PRODUCT for g in gates):raise ValueError("range operation")
            z=np.arange(6,dtype=np.uint8)
            for g in gates:z=PRODUCT[g][z]
            ops.append((a,b,z));endpoints.extend((a,b))
        v=self._states[l.epoch]
        if isinstance(v,Binary):
            if all(a==0 and b==l.count for a,b,_ in ops):
                z=np.arange(6,dtype=np.uint8)
                for _,_,mp in ops:z=mp[z]
                self._mapping(l,z);return dict(range_operations=len(ops),intervals=1)
            v=self._dense(l,v);self._set(l,v)
        run_mode=not isinstance(v,np.ndarray)
        if run_mode:endpoints.extend(r.stop for r in v)
        bounds=np.unique(np.asarray(endpoints,dtype=np.int64))
        ij=np.searchsorted(bounds,np.asarray([(a,b) for a,b,_ in ops],dtype=np.int64))
        if run_mode:
            ends=np.fromiter((r.stop for r in v),dtype=np.int64)
            labs=np.fromiter((r.code for r in v),dtype=np.uint8)[np.searchsorted(ends,bounds[:-1],side="right")]
            has_bell=any(r.code>=6 for r in v)
            for (i,j),(_,_,z) in zip(ij,ops):
                if has_bell and np.any(labs[i:j]>=6):raise ValueError("entangled component")
                labs[i:j]=z[labs[i:j]]
            cut=np.r_[0,np.flatnonzero(labs[1:]!=labs[:-1])+1,len(labs)]
            self._set(l,tuple(Run(int(bounds[i]),int(bounds[j]),int(labs[i])) for i,j in zip(cut,cut[1:])))
        else:
            maps=np.tile(np.arange(6,dtype=np.uint8),(len(bounds)-1,1))
            touched=np.zeros(len(bounds)-1,dtype=bool)
            for (i,j),(_,_,z) in zip(ij,ops):
                maps[i:j]=z[maps[i:j]];touched[i:j]=True
            for i in np.flatnonzero(touched):
                if np.any(v[bounds[i]:bounds[i+1]]>=6):raise ValueError("entangled component")
            for i in np.flatnonzero(touched):
                p=v[bounds[i]:bounds[i+1]]
                if self.native:self.native.apply_prevalidated(p,maps[i])
                else:p[:]=maps[i][p]
        return dict(range_operations=len(ops),intervals=len(bounds)-1)
    def reset_product(self,l):
        self._range(l);v=self._states[l.epoch]
        if (False if isinstance(v,Binary) else np.any(v>=6) if isinstance(v,np.ndarray) else any(r.code>=6 for r in v)):raise ValueError("entangled component")
        self._set(l,(Run(0,l.count,0),))
    def _pair_range(self,l,offset,count):
        a,b=self._range(l,offset,count)
        if (l.start+a)%2 or (b-a)%2:raise ValueError("aligned full pairs required")
        return a,b
    def prepare_bell(self,l,offset=0,count=None):
        a,b=self._pair_range(l,offset,count);v=self._states[l.epoch]
        if isinstance(v,Binary):
            if np.any(self._unpack(v,a,b)!=0):raise ValueError("Bell preparation needs |00>")
            v=self._dense(l,v);self._set(l,v)
        if isinstance(v,np.ndarray):
            if np.any(v[a:b]!=0):raise ValueError("Bell preparation needs |00>")
            v[a:b:2]=6;v[a+1:b:2]=10
        else:
            if any(r.code!=0 for r in _selected(v,a,b)):raise ValueError("Bell preparation needs |00>")
            self._set(l,_split_map(v,a,b,lambda c:6))
    def _bell_check(self,l,offset,count):
        a,b=self._pair_range(l,offset,count);v=self._states[l.epoch]
        if isinstance(v,Binary):raise ValueError("not complete Bell pairs")
        if isinstance(v,np.ndarray):
            if np.any((v[a:b:2]<6)|(v[a:b:2]>9)) or np.any(v[a+1:b:2]!=10):raise ValueError("not complete Bell pairs")
        elif any(not 6<=r.code<=9 for r in _selected(v,a,b)):raise ValueError("not complete Bell pairs")
        return a,b,v
    def bell_pauli(self,l,gate,offset=0,count=None):
        if gate not in ("X","Z"):raise ValueError("Bell gate")
        a,b,v=self._bell_check(l,offset,count);bit=1 if gate=="X" else 2
        if isinstance(v,np.ndarray):v[a:b:2]=6+((v[a:b:2]-6)^bit)
        else:self._set(l,_split_map(v,a,b,lambda c:6+((c-6)^bit)))
    def bell_correlations(self,l,offset=0,count=None):
        a,b,v=self._bell_check(l,offset,count);h=[0]*4
        if isinstance(v,np.ndarray):h=np.bincount(v[a:b:2]-6,minlength=4).tolist()
        else:
            for r in _selected(v,a,b):h[r.code-6]+=(min(b,r.stop)-max(a,r.start))//2
        p,q,r,s=h
        return dict(pairs=sum(h),xx_plus=p+q,xx_minus=r+s,zz_plus=p+r,zz_minus=q+s,bell_counts=h)
    @staticmethod
    def _tape(tape,n):
        if not isinstance(tape,np.ndarray) or tape.dtype!=np.uint8 or tape.shape!=(n,) or not tape.flags.c_contiguous or np.any(tape>1):raise ValueError("binary measurement tape")
    def measure_product_tape(self,l,tape,offset=0,count=None):
        a,b=self._range(l,offset,count);self._tape(tape,b-a);v=self._states[l.epoch]
        if isinstance(v,Binary):
            if a==0 and b==l.count and v.c0<2 and v.c1<2:
                ones=v.ones if v.c1==1 else v.count-v.ones
                return dict(zero=b-a-ones,one=ones,shots=b-a)
            v=self._dense(l,v);self._set(l,v)
        if isinstance(v,np.ndarray):
            s=v[a:b]
            if np.any(s>=6):raise ValueError("entangled component")
            rand=s>=2;s[rand]=tape[rand];ones=int(np.count_nonzero(s))
            if a==0 and b==l.count:self._set(l,_pack(s,ones))
        else:
            runs=_selected(v,a,b)
            if any(r.code>=6 for r in runs):raise ValueError("entangled component")
            if all(r.code<2 for r in runs):
                ones=sum(min(b,r.stop)-max(a,r.start) for r in runs if r.code==1)
            else:
                self._admit(l.count+128,_repr_bytes(v))
                w=np.empty(l.count,dtype=np.uint8) if a==0 and b==l.count else _materialize(v,l.count)
                ones=0
                for r in runs:
                    x=max(a,r.start);y=min(b,r.stop)
                    if r.code<2:w[x:y].fill(r.code);ones+=(y-x)*r.code
                    else:
                        t=tape[x-a:y-a];w[x:y]=t;ones+=int(np.count_nonzero(t))
                self._set(l,_pack(w,ones) if a==0 and b==l.count else w)
        return dict(zero=b-a-ones,one=ones,shots=b-a)
    def measure_product_z(self,l,rng,offset=0,count=None):
        if not isinstance(rng,np.random.Generator):raise ValueError("rng")
        a,b=self._range(l,offset,count)
        if b-a>self.max_resident_bytes:raise MemoryError("measurement tape budget")
        return self.measure_product_tape(l,rng.integers(0,2,b-a,dtype=np.uint8),a,b-a)
    def measure_bell_tape(self,l,tape,offset=0,count=None):
        a,b,v=self._bell_check(l,offset,count);self._tape(tape,(b-a)//2)
        if isinstance(v,np.ndarray):
            parity=(v[a:b:2]-6)&1;v[a:b:2]=tape;v[a+1:b:2]=tape^parity
            h=np.bincount(2*v[a:b:2]+v[a+1:b:2],minlength=4).tolist()
            if a==0 and b==l.count:self._set(l,_pack(v,h[1]+h[2]+2*h[3]))
        else:
            self._admit(l.count+128,_repr_bytes(v))
            w=np.empty(l.count,dtype=np.uint8) if a==0 and b==l.count else _materialize(v,l.count)
            h=[0]*4
            for r in _selected(v,a,b):
                x=max(a,r.start);y=min(b,r.stop);t=tape[(x-a)//2:(y-a)//2];parity=(r.code-6)&1
                w[x:y:2]=t;w[x+1:y:2]=t^parity
                ones=int(np.count_nonzero(t));h[parity]+=len(t)-ones;h[3-parity]+=ones
            self._set(l,_pack(w,h[1]+h[2]+2*h[3]) if a==0 and b==l.count else w)
        return dict(outcomes=h,parity_violations=0)
    def measure_bell_z(self,l,rng,offset=0,count=None):
        if not isinstance(rng,np.random.Generator):raise ValueError("rng")
        a,b=self._pair_range(l,offset,count)
        if (b-a)//2>self.max_resident_bytes:raise MemoryError("measurement tape budget")
        return self.measure_bell_tape(l,rng.integers(0,2,(b-a)//2,dtype=np.uint8),a,b-a)
    def release(self,l,*,discard=False):
        self._range(l)
        if discard is not True:raise ValueError("explicit discard required")
        self._bytes-=_repr_bytes(self._states.pop(l.epoch))+512;del self._leases[l.epoch]
        self._intervals.remove((l.start,l.start+l.count,l.epoch));self.active-=l.count
    def inspect(self,start,count=64):
        if type(start)is not int or type(count)is not int or not 1<=count<=512 or start<0 or start+count>self.capacity:raise ValueError("bounded view")
        rows=[]
        for addr in range(start,start+count):
            i=bisect_right(self._intervals,(addr,self.capacity+1))-1
            l=self._leases[self._intervals[i][2]] if i>=0 and self._intervals[i][0]<=addr<self._intervals[i][1] else None
            rows.append(dict(address=addr,allocated=l is not None,state=LABELS[self.lookup_handle(l.handle(addr-l.start),l.owner)[1]] if l else None))
        return rows
    def stats(self):
        runs=sum(len(v) for v in self._states.values() if not isinstance(v,(np.ndarray,Binary)));dense=sum(v.nbytes for v in self._states.values() if isinstance(v,np.ndarray));packed=sum(v.bits.nbytes for v in self._states.values() if isinstance(v,Binary))
        return dict(capacity=self.capacity,active=self.active,resident_bytes=self.resident_bytes,resident_pages=0,leases=len(self._leases),runs=runs,dense_state_bytes=dense,packed_state_bytes=packed,mode="exact interval-compressed product Clifford / disjoint Bell; dense fallback",physical_qubits=0,product_kernel="adaptive-native" if self.native else "adaptive-numpy")
    def checkpoint(self,path):
        meta=dict(schema="vqc-adaptive-v2",capacity=self.capacity,max_resident_bytes=self.max_resident_bytes,max_runs=self.max_runs,next_epoch=self._next_epoch,leases=[])
        payload={}
        for epoch,l in self._leases.items():
            v=self._states[epoch];r=dict(lease=asdict(l),runs=None)
            if isinstance(v,np.ndarray):payload[f"s{epoch}"]=v
            elif isinstance(v,Binary):
                payload[f"s{epoch}"]=v.bits;r["binary"]=[v.count,v.ones,v.c0,v.c1]
            else:r["runs"]=[[x.start,x.stop,x.code] for x in v]
            meta["leases"].append(r)
        payload["meta"]=np.frombuffer(json.dumps(meta,sort_keys=True,separators=(",",":")).encode(),dtype=np.uint8)
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);fd,tmp=tempfile.mkstemp(prefix=".vqc2-",dir=path.parent)
        try:
            with os.fdopen(fd,"wb") as f:np.savez(f,**payload);f.flush();os.fsync(f.fileno())
            digest=hash_file(tmp);os.replace(tmp,path)
            dfd=os.open(path.parent,os.O_RDONLY)
            try:os.fsync(dfd)
            finally:os.close(dfd)
            return digest
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    @classmethod
    def restore(cls,path,expected_sha256,max_resident_bytes=256*1024**2):
        if type(expected_sha256)is not str or len(expected_sha256)!=64 or hash_file(path)!=expected_sha256:raise ValueError("checkpoint content binding")
        with zipfile.ZipFile(path) as a:
            ii=a.infolist()
            if len(ii)>65537 or len({i.filename for i in ii})!=len(ii) or any(i.compress_type!=zipfile.ZIP_STORED for i in ii) or sum(i.file_size for i in ii)>max_resident_bytes+32*1024**2:raise ValueError("archive budget")
        with np.load(path,allow_pickle=False) as d:
            meta=json.loads(d["meta"].tobytes())
            if meta["schema"]!="vqc-adaptive-v2":raise ValueError("schema")
            obj=cls(meta["capacity"],min(max_resident_bytes,meta["max_resident_bytes"]),meta["max_runs"])
            next_epoch=meta["next_epoch"]
            if type(next_epoch)is not int or not 1<=next_epoch<=MAX_EPOCH+1:raise ValueError("generation")
            seen=set();expected={"meta"}
            for entry in meta["leases"]:
                if set(entry) not in ({"lease","runs"},{"lease","runs","binary"}) or ("binary" in entry and entry["runs"] is not None):raise ValueError("checkpoint representation")
                l=Lease(**entry["lease"])
                if any(type(x)is not int for x in asdict(l).values()) or not 1<=l.epoch<next_epoch or l.epoch in seen:raise ValueError("lease generation")
                seen.add(l.epoch)
                obj._next_epoch=l.epoch;obj.allocate(l.start,l.count,l.owner)
                if "binary" in entry:
                    key=f"s{l.epoch}";expected.add(key);n,ones,c0,c1=entry["binary"]
                    if any(type(x)is not int for x in (n,ones,c0,c1)) or n!=l.count or not 0<=ones<=n or not 0<=c0<6 or not 0<=c1<6 or c0==c1:raise ValueError("packed metadata")
                    obj._admit((n+7)//8+384,_repr_bytes(obj._states[l.epoch]));bits=d[key]
                    if bits.dtype!=np.uint8 or bits.shape!=((n+7)//8,) or (n%8 and int(bits[-1])>>(n%8)) or int(np.bitwise_count(bits).sum(dtype=np.uint64))!=ones:raise ValueError("packed state")
                    v=Binary(bits,n,ones,c0,c1)
                elif entry["runs"] is None:
                    key=f"s{l.epoch}";expected.add(key);obj._admit(l.count+128,_repr_bytes(obj._states[l.epoch]));v=d[key]
                    if v.dtype!=np.uint8 or v.shape!=(l.count,) or np.any(v>10):raise ValueError("dense state")
                    starts=(v>=6)&(v<=9);partners=v==10
                    si=np.flatnonzero(starts);pi=np.flatnonzero(partners)
                    if not np.array_equal(si+1,pi) or np.any((si+l.start)%2):raise ValueError("Bell structure")
                else:
                    v=tuple(Run(*r) for r in entry["runs"])
                    if not v or len(v)>obj.max_runs or v[0].start!=0 or v[-1].stop!=l.count or any(type(x)is not int for r in v for x in (r.start,r.stop,r.code)) or any(not 0<=r.start<r.stop<=l.count or not 0<=r.code<=9 or (r.code>=6 and ((l.start+r.start)%2 or (r.stop-r.start)%2)) for r in v) or any(a.stop!=b.start or a.code==b.code for a,b in zip(v,v[1:])):raise ValueError("run structure")
                obj._set(l,v)
            if set(d.files)!=expected:raise ValueError("unexpected data")
            obj._next_epoch=next_epoch
            return obj

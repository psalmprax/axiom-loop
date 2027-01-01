"""Bounded virtual quantum memory: product Clifford states and independent Bell pairs.

These are symbolic, exact states modulo global phase, not a generic statevector.
A lease is a capability within one trusted single-writer runtime, not authentication.
No state is silently approximated. Full lease release is explicit discard.
"""
from dataclasses import dataclass,asdict
from pathlib import Path
import hashlib,json,os,tempfile,zipfile
import numpy as np

MAX_CAPACITY=1_000_000_000
MAX_EPOCH=(1<<32)-1
PRODUCT={"H":[2,3,0,1,5,4],"X":[1,0,2,3,5,4],"Z":[0,1,3,2,5,4],
         "S":[0,1,4,5,3,2],"SDG":[0,1,5,4,2,3]}
PRODUCT={k:np.asarray(v,dtype=np.uint8) for k,v in PRODUCT.items()}
LABELS=("0","1","+","-","+i","-i","Phi+","Psi+","Phi-","Psi-","Bell partner")
@dataclass(frozen=True)
class Lease:
    owner:int
    start:int
    count:int
    epoch:int
    def handle(self,offset):
        if type(offset)is not int or not 0<=offset<self.count:raise ValueError("offset")
        return (self.epoch<<32)|(self.start+offset)

@dataclass
class Page:
    generation:np.ndarray
    owner:np.ndarray
    state:np.ndarray
    @classmethod
    def create(cls,n):
        return cls(np.zeros(n,dtype="<u4"),np.zeros(n,dtype="<u4"),np.zeros(n,dtype="u1"))
    @property
    def size(self):return self.state.nbytes+self.generation.nbytes+self.owner.nbytes

def hash_file(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

class VirtualMemory:
    def __init__(self,capacity=10_000_000,page_size=65536,max_resident_bytes=256*1024**2):
        if type(capacity)is not int or not 1<=capacity<=MAX_CAPACITY:raise ValueError("capacity")
        if type(page_size)is not int or not 2<=page_size<=1<<20 or page_size%2:raise ValueError("even page size")
        if type(max_resident_bytes)is not int or max_resident_bytes<9*min(page_size,capacity):raise ValueError("resident budget")
        self.capacity=capacity;self.page_size=page_size;self.max_resident_bytes=max_resident_bytes
        self.pages={};self.leases={};self.next_epoch=1;self.active=0
        from .native import configured
        self.native=configured()
    def _range(self,start,count):
        if type(start)is not int or type(count)is not int or start<0 or count<=0 or start+count>self.capacity:raise ValueError("address range")
        return range(start//self.page_size,(start+count-1)//self.page_size+1)
    def _length(self,p):return min(self.page_size,self.capacity-p*self.page_size)
    def _slices(self,start,count):
        for p in self._range(start,count):
            base=p*self.page_size
            yield p,slice(max(0,start-base),min(self._length(p),start+count-base))
    @property
    def resident_bytes(self):return sum(p.size for p in self.pages.values())
    def allocate(self,start,count,owner):
        if type(owner)is not int or not 1<=owner<=MAX_EPOCH:raise ValueError("owner")
        if self.next_epoch>MAX_EPOCH:raise ValueError("generation exhausted")
        missing=[]
        for p,s in self._slices(start,count):
            if p not in self.pages:missing.append(p)
            elif np.any(self.pages[p].generation[s]):raise ValueError("overlapping allocation")
        if self.resident_bytes+9*sum(self._length(p) for p in missing)>self.max_resident_bytes:raise MemoryError("resident page budget")
        # Materialize complete new pages before publishing any allocation.
        new={p:Page.create(self._length(p)) for p in missing}
        self.pages.update(new)
        l=Lease(owner,start,count,self.next_epoch)
        for p,s in self._slices(start,count):
            a=self.pages[p];a.generation[s]=l.epoch;a.owner[s]=owner;a.state[s]=0
        self.leases[l.epoch]=l;self.next_epoch+=1;self.active+=count
        return l
    def _lease_slices(self,l,offset=0,count=None):
        if type(l)is not Lease or self.leases.get(l.epoch)!=l:raise ValueError("stale or foreign lease")
        if type(offset)is not int:raise ValueError("lease offset")
        if count is None:count=l.count-offset
        if type(offset)is not int or type(count)is not int or offset<0 or count<=0 or offset+count>l.count:raise ValueError("lease range")
        return list(self._slices(l.start+offset,count))
    def _checked(self,l,offset=0,count=None):
        slices=self._lease_slices(l,offset,count)
        for p,s in slices:
            a=self.pages[p]
            if not np.all(a.generation[s]==l.epoch) or not np.all(a.owner[s]==l.owner):raise ValueError("lease integrity")
        return slices
    def lookup_handle(self,handle,owner):
        if type(handle)is not int or not 0<handle<1<<64 or type(owner)is not int or not 1<=owner<=MAX_EPOCH:raise ValueError("handle")
        epoch,addr=handle>>32,handle&MAX_EPOCH
        l=self.leases.get(epoch)
        if l is None or l.owner!=owner or not l.start<=addr<l.start+l.count:raise ValueError("stale, invalid or foreign handle")
        p,idx=divmod(addr,self.page_size);a=self.pages[p]
        if a.generation[idx]!=epoch or a.owner[idx]!=owner:raise ValueError("stale handle")
        return addr,int(a.state[idx])
    def state_counts(self,l):
        result=np.zeros(11,dtype=np.int64)
        for p,s in self._checked(l):result+=np.bincount(self.pages[p].state[s],minlength=11)
        return result.tolist()
    def _apply_mapping(self,l,mapping,offset,count):
        if self.native:
            slices=self._lease_slices(l,offset,count)
            for p,s in slices:
                a=self.pages[p]
                if not self.native.check(a.generation[s],a.owner[s],a.state[s],l.epoch,l.owner):raise ValueError("lease integrity or entangled component")
            for p,s in slices:self.native.apply_prevalidated(self.pages[p].state[s],mapping)
        else:
            slices=self._checked(l,offset,count)
            if any(np.any(self.pages[p].state[s]>=6) for p,s in slices):raise ValueError("entangled component requires Bell operation or separate exact job")
            for p,s in slices:
                v=self.pages[p].state[s];v[:]=mapping[v]
    def apply(self,l,gate,offset=0,count=None):
        if type(gate)is not str or gate not in PRODUCT:raise ValueError("unsupported product gate")
        self._apply_mapping(l,PRODUCT[gate],offset,count)
    def apply_sequence(self,l,gates,offset=0,count=None):
        """Fuse a measurement-free, common product-Clifford gate sequence."""
        if not isinstance(gates,(tuple,list)) or not 1<=len(gates)<=128 or any(type(g)is not str or g not in PRODUCT for g in gates):raise ValueError("gate sequence")
        mapping=np.arange(6,dtype=np.uint8)
        for g in gates:mapping=PRODUCT[g][mapping]
        self._apply_mapping(l,mapping,offset,count)
        return dict(logical_gates=len(gates),passes=1)
    def measure_product_z(self,l,rng,offset=0,count=None):
        if not isinstance(rng,np.random.Generator):raise ValueError("rng")
        slices=self._checked(l,offset,count)
        if any(np.any(self.pages[p].state[s]>=6) for p,s in slices):raise ValueError("Bell components require paired measurement")
        ones=0;total=0
        for p,s in slices:
            v=self.pages[p].state[s];random=v>=2
            v[random]=rng.integers(0,2,int(np.count_nonzero(random)),dtype=np.uint8)
            ones+=int(np.count_nonzero(v));total+=len(v)
        return dict(zero=total-ones,one=ones,shots=total)
    def reset_product(self,l):
        slices=self._checked(l)
        if any(np.any(self.pages[p].state[s]>=6) for p,s in slices):raise ValueError("Bell components require paired measurement or explicit release")
        for p,s in slices:self.pages[p].state[s]=0
    def _pair_slices(self,l,offset=0,count=None):
        if type(offset)is not int:raise ValueError("lease offset")
        if count is None:count=l.count-offset
        slices=self._checked(l,offset,count)
        if (l.start+offset)%2 or count%2:raise ValueError("aligned full pairs required")
        return slices
    def prepare_bell(self,l,offset=0,count=None):
        slices=self._pair_slices(l,offset,count)
        if any(np.any(self.pages[p].state[s]!=0) for p,s in slices):raise ValueError("Bell preparation needs |00>")
        for p,s in slices:
            v=self.pages[p].state[s];v[::2]=6;v[1::2]=10
    def _bell_views(self,l,offset=0,count=None):
        slices=self._pair_slices(l,offset,count)
        views=[self.pages[p].state[s] for p,s in slices]
        if any(np.any((v[::2]<6)|(v[::2]>9)) or np.any(v[1::2]!=10) for v in views):raise ValueError("not complete Bell components")
        return views
    def bell_pauli(self,l,gate,offset=0,count=None):
        if gate not in ("X","Z"):raise ValueError("Bell endpoint gate")
        for v in self._bell_views(l,offset,count):
            v[::2]=6+((v[::2]-6)^(1 if gate=="X" else 2))
    def bell_correlations(self,l,offset=0,count=None):
        hist=np.zeros(4,dtype=np.int64)
        for v in self._bell_views(l,offset,count):hist+=np.bincount(v[::2]-6,minlength=4)
        a,b,c,d=map(int,hist)
        return dict(pairs=a+b+c+d,xx_plus=a+b,xx_minus=c+d,zz_plus=a+c,zz_minus=b+d,bell_counts=[a,b,c,d])
    def measure_bell_z(self,l,rng,offset=0,count=None):
        if not isinstance(rng,np.random.Generator):raise ValueError("rng")
        hist=np.zeros(4,dtype=np.int64);violations=0
        for v in self._bell_views(l,offset,count):
            parity=(v[::2]-6)&1
            first=rng.integers(0,2,len(parity),dtype=np.uint8);second=first^parity
            violations+=int(np.count_nonzero((first^second)!=parity))
            hist+=np.bincount(2*first+second,minlength=4)
            v[::2]=first;v[1::2]=second
        return dict(outcomes=hist.tolist(),parity_violations=violations)
    def release(self,l,*,discard=False):
        if discard is not True:raise ValueError("explicit discard required")
        slices=self._checked(l)
        for p,s in slices:
            a=self.pages[p];a.generation[s]=0;a.owner[s]=0;a.state[s]=0
            if not np.any(a.generation):del self.pages[p]
        del self.leases[l.epoch];self.active-=l.count
    def inspect(self,start,count=64):
        if type(count)is not int or not 1<=count<=512:raise ValueError("bounded view")
        rows=[]
        for p,s in self._slices(start,count):
            a=self.pages.get(p)
            for i in range(s.start,s.stop):
                addr=p*self.page_size+i
                rows.append(dict(address=addr,allocated=bool(a is not None and a.generation[i]),state=LABELS[int(a.state[i])] if a is not None and a.generation[i] else None))
        return rows
    def stats(self):
        return dict(capacity=self.capacity,active=self.active,resident_bytes=self.resident_bytes,resident_pages=len(self.pages),leases=len(self.leases),mode="exact product Clifford / disjoint Bell components",physical_qubits=0,product_kernel="native-c" if self.native else "numpy")
    def checkpoint(self,path):
        meta=dict(schema="vqc-memory-v1",capacity=self.capacity,page_size=self.page_size,max_resident_bytes=self.max_resident_bytes,next_epoch=self.next_epoch,leases=[asdict(l) for l in self.leases.values()],pages=sorted(self.pages))
        payload={"meta":np.frombuffer(json.dumps(meta,sort_keys=True,separators=(",",":")).encode(),dtype=np.uint8)}
        for p,a in self.pages.items():
            for field in ("generation","owner","state"):payload[f"{p}_{field}"]=getattr(a,field)
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(prefix=".vqc-",dir=path.parent)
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
        # Reject pathological archives before numpy allocations; only trusted digest accepted.
        with zipfile.ZipFile(path) as a:
            info=a.infolist()
            if len(info)>100000 or len({i.filename for i in info})!=len(info) or any(i.compress_type!=zipfile.ZIP_STORED for i in info) or sum(i.file_size for i in info)>max_resident_bytes+32*1024**2:raise ValueError("checkpoint archive budget")
        with np.load(path,allow_pickle=False) as data:
            meta=json.loads(data["meta"].tobytes())
            if meta["schema"]!="vqc-memory-v1":raise ValueError("schema")
            obj=cls(meta["capacity"],meta["page_size"],min(meta["max_resident_bytes"],max_resident_bytes))
            obj.next_epoch=meta["next_epoch"]
            if type(obj.next_epoch)is not int or not 1<=obj.next_epoch<=MAX_EPOCH+1:raise ValueError("generation")
            pages=meta["pages"]
            if not isinstance(pages,list) or any(type(p)is not int or not 0<=p< (obj.capacity+obj.page_size-1)//obj.page_size for p in pages) or sorted(set(pages))!=pages:raise ValueError("pages")
            if sum(9*obj._length(p) for p in pages)>obj.max_resident_bytes:raise MemoryError("restore resident budget")
            if set(data.files)!={"meta"}|{f"{p}_{f}" for p in pages for f in ("generation","owner","state")}:raise ValueError("archive entries")
            for p in pages:
                arrays=[data[f"{p}_{f}"] for f in ("generation","owner","state")]
                if any(a.shape!=(obj._length(p),) or a.dtype!=np.dtype(dt) for a,dt in zip(arrays,("<u4","<u4","u1"))):raise ValueError("page shape/type")
                a=Page(*arrays)
                if np.any(a.state>10) or np.any((a.generation==0)!= (a.owner==0)) or np.any((a.generation==0)&(a.state!=0)) or not np.any(a.generation):raise ValueError("page state")
                # Bell start and marker must be adjacent, in same lease and correctly aligned.
                starts=(a.state>=6)&(a.state<=9);partners=a.state==10
                if np.any(starts[1::2]) or np.any(partners[::2]) or (len(a.state)%2 and starts[-1]) or not np.array_equal(starts[:len(a.state)//2*2:2],partners[1::2]) or np.any(starts[:len(a.state)//2*2:2] & (a.generation[:len(a.state)//2*2:2]!=a.generation[1::2])):raise ValueError("Bell integrity")
                obj.pages[p]=a
            intervals=[]
            for row in meta["leases"]:
                l=Lease(**row)
                if any(type(x)is not int for x in asdict(l).values()) or not 1<=l.owner<=MAX_EPOCH or not 1<=l.epoch<obj.next_epoch or l.epoch in obj.leases:raise ValueError("lease")
                obj.leases[l.epoch]=l;obj._checked(l);obj.active+=l.count;intervals.append((l.start,l.start+l.count))
            intervals.sort()
            if any(a[1]>b[0] for a,b in zip(intervals,intervals[1:])) or obj.active!=sum(int(np.count_nonzero(p.generation)) for p in obj.pages.values()):raise ValueError("allocation census")
            return obj

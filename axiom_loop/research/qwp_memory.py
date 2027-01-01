"""Exact addressed classical register delta memory with optimistic journal.

Single-writer in-memory transactions; an external scheduler must serialize
writers. Hash chaining detects mutation relative to a trusted head, not an
authenticated writer or storage durability. Quantum amplitudes are not copied.
"""
import hashlib,json

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

class DeltaMemory:
    def __init__(self,registers,width):
        if type(registers)is not int or not 1<=registers<=65536 or type(width)is not int or not 1<=width<=8192:raise ValueError("memory budget")
        self.width=width;self._values=[0]*registers;self.version=0;self.head=digest(["qwp-delta-v1",registers,width])
    def read(self,index):
        if type(index)is not int or not 0<=index<len(self._values):raise ValueError("address")
        return self._values[index]
    def transact(self,expected,updates):
        if expected!=self.head:raise ValueError("stale transaction")
        changed=[]
        for i,v in updates:
            old=self.read(i)
            if type(v)is not int or not 0<=v<1<<self.width:raise ValueError("register value")
            changed.append([i,old,v,old^v])
        if not changed or len({r[0] for r in changed})!=len(changed):raise ValueError("empty or duplicate write")
        payload=dict(previous=self.head,version=self.version+1,changes=changed)
        head=digest(payload)
        for i,_,v,_ in changed:self._values[i]=v
        self.version+=1;self.head=head
        return dict(payload,head=head)
    def snapshot(self):return dict(width=self.width,registers=len(self._values),version=self.version,head=self.head,values=self._values.copy())

"""Certified binary chart for batched finite-field semilinear actions.
Inputs/outputs remain GF(2^d) coordinate arrays; packing cost is included.
"""
import numpy as np
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'shtuka-r8/frobenius'))
from semilinear import Field

class LogField:
    def __init__(self,d):
        self.f=Field(d);self.d=d;self.N=self.f.size;N=self.N
        for g in range(2,N):
            vals=[1]
            for i in range(1,N-1):vals.append(self.f.mul(vals[-1],g))
            if len(set(vals))==N-1:break
        else:raise ValueError('no primitive root')
        self.exp=np.array(vals+vals,dtype=np.uint16)
        self.log=np.zeros(N,dtype=np.int32);self.log[np.array(vals,dtype=np.int32)]=np.arange(N-1)
        self.twists=np.array([[self.f.sigma(a,k)for a in range(N)]for k in range(d)],dtype=np.uint16)
    def mul(self,a,b):
        aa=np.asarray(a,dtype=np.uint16);bb=np.asarray(b,dtype=np.uint16)
        return np.where((aa!=0)&(bb!=0),self.exp[self.log[aa]+self.log[bb]],0).astype(np.uint16)
    def compose(self,A,k,B,l):
        C=np.bitwise_xor.reduce(self.mul(A[:,:,None],self.twists[k%self.d,B][None,:,:]),axis=1)
        return C,(k+l)%self.d
    def power(self,A,k,n):
        A=np.array(A,dtype=np.uint16);R=np.eye(len(A),dtype=np.uint16);s=0
        while n:
            if n&1:R,s=self.compose(R,s,A,k)
            n>>=1
            if n:A,k=self.compose(A,k,A,k)
        return R,s
    def apply_log(self,A,k,X):
        Y=self.twists[k%self.d,X]
        return np.bitwise_xor.reduce(self.mul(A[None,:,:],Y[:,None,:]),axis=2)
    def build_field_lut(self,A,k):
        return self.mul(A[:,:,None],self.twists[k%self.d][None,None,:])
    @staticmethod
    def apply_field_lut(lut,X):
        # (rows,nout,nin) vectorized field lookup.
        n=lut.shape[0]
        return np.bitwise_xor.reduce(lut[np.arange(n)[None,:,None],np.arange(n)[None,None,:],X[:,None,:]],axis=2)

class PackedPlan:
    def __init__(self,F,A,k,chunk):
        self.d=F.d;self.n=len(A);self.chunk=chunk;self.width=self.n*self.d
        self.offset=np.arange(self.n,dtype=np.uint64)*self.d
        self.mask=np.uint64(F.N-1)
        # Exact linearity over GF(2): columns are images of field basis vectors.
        basis=np.zeros((self.width,self.n),dtype=np.uint16)
        for i in range(self.width):basis[i,i//self.d]=1<<(i%self.d)
        self.columns=self.pack(F.apply_log(A,k,basis));self.tables=[]
        for start in range(0,self.width,chunk):
            length=min(chunk,self.width-start);table=np.zeros(1<<length,dtype=np.uint64)
            for bit in range(length):table[1<<bit:1<<(bit+1)]=table[:1<<bit]^self.columns[start+bit]
            self.tables.append(table)
    def pack(self,X):return np.bitwise_or.reduce(np.asarray(X,dtype=np.uint64)<<self.offset,axis=1)
    def unpack(self,v):return ((v[:,None]>>self.offset)&self.mask).astype(np.uint16)
    def apply(self,X):
        p=self.pack(X);y=np.zeros(len(p),dtype=np.uint64)
        for idx,t in enumerate(self.tables):
            y^=t[(p>>np.uint64(idx*self.chunk))&np.uint64(len(t)-1)]
        return self.unpack(y)
    def bytes(self):return self.columns.nbytes+self.offset.nbytes+sum(t.nbytes for t in self.tables)

"""Direct syndrome-to-phase functional over GF(2^b).
The implementation never reconstructs error values or scans roots.
The caller supplies a primitive-element log/antilog table for the field.
"""
import numpy as np

class Field:
    def __init__(self, antilog):
        self.anti=np.asarray(antilog,dtype=np.int64)
        self.order=len(self.anti);self.degree=(self.order+1).bit_length()-1
        if self.order!=(1<<self.degree)-1 or self.anti[0]!=1 or set(self.anti)!=set(range(1,self.order+1)):
            raise ValueError("invalid log table")
        self.log=np.zeros(self.order+1,dtype=np.int64);self.log[self.anti]=np.arange(self.order)
    def mul(self,a,b):
        a,b=np.asarray(a),np.asarray(b)
        return np.where((a!=0)&(b!=0),self.anti[(self.log[a]+self.log[b])%self.order],0)
    def scalar(self,a,b):
        return int(self.anti[(int(self.log[a])+int(self.log[b]))%self.order]) if a and b else 0
    def div(self,a,b):
        if not b:raise ZeroDivisionError
        return int(self.anti[(int(self.log[a])-int(self.log[b]))%self.order]) if a else 0
    def trace(self,a):
        x=np.asarray(a,dtype=np.int64);y=x.copy()
        for _ in range(self.degree-1):
            x=self.mul(x,x);y^=x
        if np.any((y!=0)&(y!=1)):raise ValueError("invalid field trace")
        return y
    def mask_dual(self):
        v=np.arange(self.order+1,dtype=np.int64)
        masks=np.zeros_like(v)
        for j in range(self.degree):
            masks|=self.trace(self.mul(v,1<<j))<<j
        if len(set(masks))!=len(v):raise ValueError("degenerate pairing")
        dual=np.empty_like(v);dual[masks]=v
        return dual
    def fft(self,x,root_power=1):
        """Unnormalized nonzero-field DFT, with mixed-radix factorization.
        Forward and inverse have equal normalization: group order is odd,
        hence multiplication by its integer value in characteristic two is 1.
        """
        x=np.asarray(x,dtype=np.int64);n=x.shape[-1]
        if not n or (root_power*n)%self.order or self.order//np.gcd(root_power,self.order)!=n:
            raise ValueError("root is not primitive for transform length")
        def rec(v,p):
            n=v.shape[-1]
            if n==1:return v.copy()
            r=next((k for k in range(2,int(n**.5)+1) if n%k==0),n);h=n//r
            y=rec(v.reshape(*v.shape[:-1],h,r).swapaxes(-1,-2),p*r)
            tw=self.anti[(p*np.arange(r)[:,None]*np.arange(h)[None,:])%self.order]
            y=self.mul(y,tw)
            roots=self.anti[(p*h*np.arange(r)[:,None]*np.arange(r)[None,:])%self.order]
            z=np.bitwise_xor.reduce(self.mul(y[...,None,:,:],roots[:,:,None]),axis=-2)
            return z.reshape(*v.shape[:-1],n)
        return rec(x,root_power)
    def locator(self,syndrome):
        """Berlekamp–Massey on S1..Sn; return monic polynomial low-first."""
        s=list(map(int,syndrome));n=len(s);C=[1]+[0]*n;B=C.copy();L=0;m=1;b=1
        for k in range(n):
            d=s[k]
            for j in range(1,L+1):d^=self.scalar(C[j],s[k-j])
            if not d:m+=1;continue
            T=C.copy();c=self.div(d,b)
            for j in range(n+1-m):C[j+m]^=self.scalar(c,B[j])
            if 2*L<=k:L=k+1-L;B=T;b=d;m=1
            else:m+=1
        if 2*L>n:raise ValueError("syndrome exceeds correction budget")
        return np.array(C[:L+1][::-1],dtype=np.int64)
    def remainder(self,coeff,poly):
        """Horner reduction, no division by a data-dependent quantity."""
        if len(poly)<1 or poly[-1]!=1:raise ValueError("not monic")
        L=len(poly)-1
        if L==0:return np.empty(0,dtype=np.int64)
        r=np.zeros(L,dtype=np.int64)
        for c in np.asarray(coeff)[::-1]:
            head=r[-1];r[1:]=r[:-1];r[0]=c
            r^=self.mul(head,poly[:-1])
        return r
    def phase(self,syndrome,mask,*,dual=None):
        """Return parity of e dot mask, using only syndrome and classical mask.
        Supports the full nonzero-field set of evaluation points alpha**j.
        """
        if len(mask)!=self.order:raise ValueError("requires full evaluation set")
        s=np.asarray(syndrome,dtype=np.int64)
        P=self.locator(s);L=len(P)-1
        if L==0:return 0
        if P[0]==0:raise ValueError("zero locator root outside code evaluation set")
        d=(self.mask_dual() if dual is None else dual)[np.asarray(mask,dtype=np.int64)]
        c=self.fft(d,-1)
        # q(z)=p(z)/z modulo z**m-1; power sum basis starts at S1.
        q=np.roll(c,-1)
        a=self.remainder(q,P)
        return int(self.trace(np.bitwise_xor.reduce(self.mul(a,s[:L]))))

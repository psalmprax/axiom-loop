"""Exact sign gauges for real Givens-tree state preparation.

Each intermediate coordinate may carry a sign. Change the angle by
theta -> theta, -theta, pi-theta, pi+theta to propagate that gauge.
The terminal signs are constrained to a single global sign per state.
"""
import numpy as np

def gauge_words(words,edges,brot,target=None,weights=None):
    words=np.asarray(words,dtype=np.int64);edges=np.asarray(edges,dtype=np.int64)
    if words.ndim!=2 or edges.shape!=(words.shape[1],2) or brot<2:raise ValueError("invalid input")
    N=words.shape[1]+1;m=1<<brot;half=m//2;rows=len(words);ri=np.arange(rows)
    if np.any(words<0) or np.any(words>=m):raise ValueError("invalid angle words")
    ch=[[] for _ in range(N)];seen={0}
    for t,(p,c) in enumerate(edges):
        if int(p) not in seen or int(c) in seen or not 0<=c<N:raise ValueError("not a rooted ordered tree")
        seen.add(int(c));ch[p].append((t,int(c)))
    target=np.zeros_like(words) if target is None else np.asarray(target,dtype=np.int64)
    weights=np.ones(brot,dtype=np.int64) if weights is None else np.asarray(weights,dtype=np.int64)
    if target.shape!=words.shape or weights.shape!=(brot,) or (weights<0).any():raise ValueError("invalid cost")
    lut=((np.arange(m)[:,None]>>np.arange(brot))&1)@weights
    variants=np.stack([words,(-words)%m,(half-words)%m,(half+words)%m],axis=-1)
    cost=lut[variants^target[...,None]]
    solutions=[]
    for g in (0,1):
        choices={};dp={}
        def solve(p):
            for _,c in ch[p]:solve(c)
            z=np.full((rows,2),10**12,dtype=np.int64);z[:,g]=0
            for t,c in reversed(ch[p]):
                vals=np.empty((rows,2,4),dtype=np.int64)
                for pin in (0,1):
                    for pout in (0,1):
                        for cout in (0,1):
                            v=2*(pin^pout)+(pin^cout)
                            vals[:,pin,2*pout+cout]=cost[:,t,v]+z[:,pout]+dp[c][:,cout]
                choices[t]=vals.argmin(axis=-1)
                z=vals.min(axis=-1)
            dp[p]=z
        solve(0)
        out=np.empty_like(words)
        def walk(p,pin):
            for t,c in ch[p]:
                sel=choices[t][ri,pin];pout=sel//2;cout=sel%2
                v=2*(pin^pout)+(pin^cout)
                out[:,t]=variants[ri,t,v]
                walk(c,cout);pin=pout
        walk(0,np.zeros(rows,dtype=np.int64))
        scores=dp[0][:,0];assert np.array_equal(scores,lut[out^target].sum(axis=1))
        solutions.append((scores,out))
    s0,w0=solutions[0];s1,w1=solutions[1];choose=s1<s0
    return np.where(choose[:,None],w1,w0),choose.astype(np.int64)

def decode_words(words,edges,brot):
    """Independent forward Givens evaluation."""
    words=np.asarray(words);v=np.zeros((len(words),words.shape[1]+1));v[:,0]=1.
    for t,(p,c) in enumerate(edges):
        a=np.pi*words[:,t]/(1<<(brot-1));x=v[:,p].copy();y=v[:,c].copy()
        v[:,p]=np.cos(a)*x-np.sin(a)*y
        v[:,c]=np.sin(a)*x+np.cos(a)*y
    return v

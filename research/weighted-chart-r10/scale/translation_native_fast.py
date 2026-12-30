"""Coherent controlled weighted additive moment chart, actual native KMX.
841Q (840 syndrome + retained selector), 420 CCX per direction, no ancillas.
Does NOT implement selector computation or mask scan into complete decoder.
"""
from pathlib import Path
import sys,json,random,hashlib
import numpy as np
import kickmix as km
R=Path(__file__).resolve().parent;ROOT=R.parents[1]
sys.path[:0]=[str(ROOT/'shtuka-r7/decoder'),str(ROOT/'shtuka-r6-transfer/decoder')]
from chart_admission import mul,inv,ANTI,LOG
from translation_route import sshift
def subbits(j):
    k=j
    while True:
        yield k
        if not k:break
        k=(k-1)&j
def chart_ops():
    # Separate 35 even and odd moments. B=T35 (Lucas involution).
    # (E,O) -> (E+O+B O, B O), conjugates T70 to (a,b)->(a,b+a).
    ops=[(2*j+1,2*j)for j in range(35)]
    for bit in (1,2,4,8,16,32):
        for j in range(35):
            if j&bit:ops.append((2*(j^bit)+1,2*j+1))
    ops.extend((2*j+1,2*j)for j in range(35))
    return ops
def transpose(cols):
    return [sum(((v>>i)&1)<<j for j,v in enumerate(cols))for i in range(len(cols))]
def lin_ops(cols):
    n=len(cols);rows=transpose(cols);ops=[]
    for i in range(n):
        p=next(j for j in range(i,n)if rows[j]>>i&1)
        if p!=i:rows[p],rows[i]=rows[i],rows[p];ops.extend([(i,p),(p,i),(i,p)])
        for j in range(n):
            if j!=i and rows[j]>>i&1:rows[j]^=rows[i];ops.append((i,j))
    assert rows==[1<<i for i in range(n)]
    return list(reversed(ops))
def bscaling(b):
    ans=[]
    for j in range(70):
        # pre D_b^-1: term S_j multiplied by b^-j
        c=ANTI[(-j*LOG[b])%4095]
        for x,y in lin_ops([mul(c,1<<i)for i in range(12)]):ans.append((12*j+x,12*j+y))
    return ans
def build(b):
    builder=km.CircuitBuilder();q=builder.create_quantum_register(840,'syndrome');flag=builder.create_quantum_register(1,'selector')[0]
    scale=bscaling(b);chart=chart_ops()
    for a,c in scale:builder.cx(q[a],q[c])
    for a,c in chart:
        for i in range(12):builder.cx(q[12*a+i],q[12*c+i])
    for j in range(35):
        for i in range(12):builder.ccx(flag,q[24*j+i],q[24*j+12+i])
    for a,c in reversed(chart):
        for i in range(12):builder.cx(q[12*a+i],q[12*c+i])
    for a,c in reversed(scale):builder.cx(q[a],q[c])
    return builder.finish_circuit(),len(chart),len(scale)
def independent_expected(X,b):
    # Literal Lucas binomial coefficient test and independent GF multiplication.
    o=np.zeros_like(X)
    for i in range(70):
        for j in range(i+1):
            if (i&j)==j:
                coef=ANTI[((i-j)*LOG[b])%4095]
                if coef==1:o[:,i]^=X[:,j]
                else:o[:,i]^=np.array([mul(int(v),coef)for v in X[:,j]])
    return o
def test(c,b):
    rng=np.random.default_rng(10061020+b)
    n=840
    X=np.zeros((n,70),dtype=np.int64)
    for i in range(n):X[i,i//12]=1<<(i%12)
    X=np.concatenate([X,rng.integers(0,4096,(512,70),dtype=np.int64)],axis=0)
    expected=independent_expected(X,b)
    # Exact inverse and agreement of host implementation on all basis inputs plus random.
    assert np.array_equal(expected,np.array([sshift(row.tolist(),b)for row in X],np.int64))
    assert np.array_equal(independent_expected(expected,b),X)
    X=np.concatenate([X,X]);expected=np.concatenate([X[:len(expected)],expected]);flags=np.concatenate([np.zeros(len(X)//2,bool),np.ones(len(X)//2,bool)])
    bits=((X[:,:,None]>>np.arange(12))&1).reshape(len(X),840).T.astype(bool)
    want=((expected[:,:,None]>>np.arange(12))&1).reshape(len(X),840).T.astype(bool)
    q=c.register_data['syndrome'];flag=c.register_data['selector']
    results=[]
    for seed in (10061023,10061025):
        s=km.Simulator(batch_size=len(X),seed=seed,debug_print=False,counting_operations=True);s.use_same_registers_as(c)
        s.write_across_shots(q,bits);s.write_across_shots(flag,flags[None,:]);s.do(c)
        value=int(np.count_nonzero(np.any(s.read_across_shots(q)!=want,axis=0)))
        fl=int(np.count_nonzero(s.read_across_shots(flag)!=flags[None,:]))
        phase=int(np.count_nonzero(s.read_phase_flipped_across_shots()))
        assert value==fl==phase==0;results.append(dict(seed=seed,shots=len(X),value=value,flag=fl,phase=phase,mean_active_T=s.operation_statistics().num_toffoli_like/len(X)))
    return results
def main():
    out=[]
    for b in (1,4,53):
        c,n,s=build(b);p=R/f'translation-fast-{b}.kmx';c.to_file(str(p),format='kmx')
        r=dict(b=b,qubits=c.num_qubits,instructions=len(c),static_tlike=c.operation_statistics().num_toffoli_like,paired_word_chart_CX=2*n*12,paired_scalar_CX=2*s,source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),tests=test(c,b))
        out.append(r);print(r,flush=True)
    (R/'native-translation-fast-receipt.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()

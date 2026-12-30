"""Complete native fixed weighted-additive b=1 chart conjugation of actual R13.
This is a fixed coherent transformation (no host reads), NOT guarded universal decoder.
Input mask address permutation is compiled into ALL original classical operands,
including writes/conditions, not only phase gates. Original external ABI retained.
"""
import json,struct,mmap,hashlib
from pathlib import Path
import numpy as np
R=Path(__file__).parent;BASE=R.parents[1];RAW=BASE/'shtuka-r8/decoder-input/r13.kmb'
OUT=R/'r13-fixed-additive-b1.kmb'
Q=4096;M=4095
def mul(a,b):
    v=0
    while b:
        if b&1:v^=a
        a<<=1
        if a&Q:a^=0x1053
        b>>=1
    return v
ANTI=[1]
for _ in range(M-1):ANTI.append(mul(ANTI[-1],2))
LOG={v:i for i,v in enumerate(ANTI)};assert len(LOG)==M
def inv(x):return ANTI[(-LOG[x])%M]
def transpose(cols):return [sum(((v>>i)&1)<<j for j,v in enumerate(cols))for i in range(len(cols))]
def lin_ops(cols):
    n=len(cols);rows=transpose(cols);ops=[]
    for i in range(n):
        p=next(j for j in range(i,n)if rows[j]>>i&1)
        if p!=i:rows[p],rows[i]=rows[i],rows[p];ops.extend([(i,p),(p,i),(i,p)])
        for j in range(n):
            if j!=i and rows[j]>>i&1:rows[j]^=rows[i];ops.append((i,j))
    assert rows==[1<<i for i in range(n)]
    out=list(reversed(ops))
    for j in range(n):
        v=1<<j
        for a,b in out:v^=((v>>a)&1)<<b
        assert v==cols[j]
    return out
def sha(p):
    with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def masks(b=1):
    perm=np.arange(55262,dtype=np.uint32);ops=[];cert=[]
    for j,x in enumerate(ANTI):
        y=x^b
        if not y:y=b # support x=b forbidden. Complete address bijection with placeholder fixed.
        k=LOG[y];perm[12*j:12*j+12]=np.arange(12*k,12*k+12,dtype=np.uint32)
        # Input at original x gets inverse-primal transpose M_{(x+b)/x}^T.
        coef=mul(y,inv(x))
        pc=[mul(coef,1<<a)for a in range(12)]
        dc=transpose(pc);o=lin_ops(dc)
        ops.extend((12*j+a,12*j+d)for a,d in o)
        cert.append(dict(row=j,point=x,dest=k,inverse_primal=coef,primal_columns=pc,dual_columns=dc,ops=o))
    assert np.array_equal(perm[perm],np.arange(len(perm),dtype=np.uint32))
    return perm,ops,cert
def quantum():
    # moment indices i=k-1; Lucas transform T1.
    ops=[]
    for bit in (1,2,4,8,16,32,64):
        for i in range(70):
            if i&bit:
                for j in range(12):ops.append((12*(i^bit)+j,12*i+j))
    # independent all 840 column check (literal binomial parity).
    cols=[1<<i for i in range(840)]
    for a,b in ops:cols[b]^=cols[a]
    for i,r in enumerate(cols):
        w,b=divmod(i,12);want=sum(1<<(12*j+b)for j in range(w+1)if j&w==j)
        assert r==want
    return ops
def main():
    perm,cops,cert=masks();qops=quantum()
    (R/'mask-certificate.json').write_text(json.dumps(cert,separators=(',',':'))+'\n')
    pfx=bytes([33])*len(qops)+bytes([194])*len(cops)
    sfx=bytes([194])*len(cops)+bytes([33])*len(qops)
    i32=lambda vals:np.asarray(vals,dtype='<u4').tobytes()
    cp={1:pfx,5:i32([a for a,b in qops]),6:i32([b for a,b in qops]),8:i32([b for a,b in cops]),9:i32([a for a,b in cops])}
    cs={1:sfx,5:i32([a for a,b in reversed(qops)]),6:i32([b for a,b in reversed(qops)]),8:i32([b for a,b in reversed(cops)]),9:i32([a for a,b in reversed(cops)])}
    with open(RAW,'rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as m:
        nq,nb,nreg=struct.unpack_from('<3I',m,20);assert nq==889 and nb==55262
        p=104
        for _ in range(nreg):
            code,n=struct.unpack_from('<QQ',m,p);assert code==0;p+=16+n
        regend=p;sec={}
        while p<len(m):
            code,n=struct.unpack_from('<QQ',m,p);assert code not in sec;sec[code]=(p+16,n);p+=16+n
        hdr=bytearray(m[:104]);counts=list(struct.unpack_from('<9Q',hdr,32))
        counts[0]+=2*(len(qops)+len(cops));counts[2]+=2*len(qops);counts[4]+=2*len(cops);counts[5]+=2*len(cops)
        struct.pack_into('<9Q',hdr,32,*counts)
        with open(OUT,'wb')as out:
            out.write(hdr);out.write(m[104:regend])
            for k,(off,n)in sorted(sec.items()):
                prefix=cp.get(k,b'');suffix=cs.get(k,b'');out.write(struct.pack('<QQ',k,n+len(prefix)+len(suffix)));out.write(prefix)
                for start in range(off,off+n,4<<20):
                    z=min(off+n,start+(4<<20));data=m[start:z]
                    if k in (8,9):
                        a=np.frombuffer(data,dtype='<u4');assert a.max(initial=0)<nb
                        data=perm[a].astype('<u4').tobytes()
                    out.write(data)
                out.write(suffix)
        # Check all columns by independent literal byte readback; remapped bit operands invert exactly.
        with open(OUT,'rb')as g:
            assert g.read(104)==hdr and g.read(regend-104)==m[104:regend]
            for k,(off,n)in sorted(sec.items()):
                prefix=cp.get(k,b'');suffix=cs.get(k,b'');assert struct.unpack('<QQ',g.read(16))==(k,n+len(prefix)+len(suffix))
                assert g.read(len(prefix))==prefix
                for start in range(off,off+n,4<<20):
                    z=min(off+n,start+(4<<20));data=g.read(z-start)
                    if k in (8,9):data=perm[np.frombuffer(data,dtype='<u4')].astype('<u4').tobytes()
                    assert data==m[start:z]
                assert g.read(len(suffix))==suffix
            assert g.read()==b''
    out=dict(source_sha256=sha(RAW),candidate_sha256=sha(OUT),qubits=889,classical_bits=55262,source_ops=57372776,candidate_ops=counts[0],source_static_T=334768,candidate_static_T=counts[1],prefix_quantum_CX=len(qops),prefix_classical_XOR=len(cops),all840_binary_basis_columns=True,exact49140_dual_basis_checks=True,all_raw_classical_operands_remapped=True,original_registers_preserved=True,byte_readback=True,scope='fixed b1 weighted chart only; illegal x=b and nonregular charts expected to fail')
    (R/'build-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2),flush=True)
if __name__=='__main__':main()

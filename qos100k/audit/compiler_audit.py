"""Independent exact ANF and dirty bitplane validation of 100k compiler panel."""
import gzip,hashlib,json,time
from pathlib import Path
import numpy as np
from oracle import AuditError,require,gate_list,resource_metrics
from verify import sha
P=Path(__file__).resolve().parent
SRC=P.parent/'compiler/output'
PINS={
'source':'be1d38270462448e48df89f5e9cadaeb959fbc3b1ec1f238c19fc0dafa586cc0',
'optimized':'bf3606c826fad5bb45b897eae87e57934a7f06f1e04a341868314183197c5442',
'strong':'9093add2511962b11594b10a597c90da9d37339edd4f9f2efc9a0f32a8bee409'}

def rank(rows):
    piv={}
    for v in rows:
        a=v
        while a:
            k=a.bit_length()-1
            if k in piv:a^=piv[k]
            else:piv[k]=a;break
    return len(piv)

def anf(width,gates):
    state=[{(q,)}for q in range(width)]
    max_terms=1;max_degree=1
    for op,*q in gates:
        if op=="X":state[q[0]]^={()}
        elif op=="CX":state[q[1]]^=state[q[0]]
        elif op=="CCX":
            A,B=state[q[0]],state[q[1]]
            require(len(A)*len(B)<=100_000,"ANF product exceeds bounded verifier")
            p=set()
            for a in A:
                for b in B:
                    t=tuple(sorted(set(a+b)))
                    require(len(t)<=2,"degree beyond exact bounded quadratic verifier")
                    if t in p:p.remove(t)
                    else:p.add(t)
            state[q[2]]^=p
        else:raise AuditError("compiler basis permutation outside audited gate library")
        y=state[q[-1]];max_terms=max(max_terms,len(y));max_degree=max(max_degree,max(map(len,y),default=0))
        require(len(y)<=4096,"ANF support exceeds verifier")
    return state,max_terms,max_degree

def block_expected(width,blocks):
    expected=[{(q,)}for q in range(width)];used=set();rs=[];termcount=0;dims=[]
    for b in blocks:
        c=b['control'];A=b['inputs'];B=b['outputs'];rows=b['rows']
        local=[c,*A,*B]
        require(all(type(q) is int and 0<=q<width for q in local)and len(set(local))==len(local)and not used.intersection(local),"block wires overlap")
        used.update(local)
        require(len(rows)==len(B)and all(type(x)is int and 0<=x<1<<len(A)for x in rows),"bad block matrix")
        r=rank(rows);rs.append(r)
        require(r==b['rank'],"claimed block rank mismatch")
        dims.append(len(local))
        for y,v in zip(B,rows):
            for i,x in enumerate(A):
                if v>>i&1:expected[y].add(tuple(sorted((c,x))));termcount+=1
    require(len(used)==width,"100k wire coverage not established")
    return expected,dict(block_count=len(blocks),rank_sum=sum(rs),matrix_quadratic_terms=termcount,largest_block=max(dims),all_wires_partitioned=True)

def bitplane(width,gates,initial):
    s=initial.copy()
    for op,*q in gates:
        if op=="X":s[q[0]]^=np.uint64(0xffffffffffffffff)
        elif op=="CX":s[q[1]]^=s[q[0]]
        elif op=="CCX":s[q[2]]^=s[q[0]]&s[q[1]]
        else:raise AuditError("not a supported basis permutation")
    return s

def block_bitplane(initial,blocks):
    s=initial.copy()
    for b in blocks:
        A=b['inputs'];C=initial[b['control']]
        for y,v in zip(b['outputs'],b['rows']):
            t=np.uint64(0)
            for i,x in enumerate(A):
                if v>>i&1:t^=initial[x]
            s[y]^=C&t
    return s

def run(root=SRC,out=P/'compiler-independent-receipt.json',tag='primary',pins=PINS):
    width=100_000;blocks=json.load(open(root/f'{tag}-blocks.json'))
    exp,info=block_expected(width,blocks)
    rows=[]
    for name,pin in pins.items():
        path=root/f'{tag}-{name}.json.gz'
        with gzip.open(path,'rt')as f:c=json.load(f)
        require(sha(c)==pin and c['qubits']==width and c['version']=="qos.circuit.v1" and c['measure']==[],"unbound compiler source")
        g=gate_list(c['gates'],width);m=resource_metrics(width,g)
        require(m['touched_wires']==width,"allocation-only compiler")
        t0=time.monotonic();state,mt,md=anf(width,g)
        require(len(state)==len(exp)and all(a==b for a,b in zip(state,exp)),"exact source/candidate ANF mismatch")
        elapsed=time.monotonic()-t0;del state
        controls=[]
        for seed in [20261231022,20261231077]:
            a=np.random.default_rng(seed).integers(0,np.iinfo(np.uint64).max, size=width,dtype=np.uint64,endpoint=True)
            b=bitplane(width,g,a);e=block_bitplane(a,blocks)
            require(np.array_equal(b,e),"dirty-basis differential failed")
            controls.append(dict(seed=seed,lanes=64,all_wires_equal=True,digest=hashlib.sha256(b.tobytes()).hexdigest()))
        rows.append(dict(name=name,circuit_sha256=pin,resources=m,all_100000_anf_outputs_equal=True,max_intermediate_terms=mt,max_degree=md,proof_ms=round(elapsed*1000),dirty_basis_controls=controls))
        print(name,m['static_toffoli_like'],m['gate_count'],m['largest_connected_component'],flush=True)
        del c,g
    require(rows[1]['resources']['static_ccx']==info['rank_sum'],"optimized rank count mismatch")
    result=dict(passed=True,scope="actual 100k-wire block-partitioned measurement-free reversible basis permutation; exact quadratic ANF equality implies same coherent permutation unitary; no global connected-circuit or arbitrary universal optimality claim",
                block_partition=info,restricted_lower_bound="rank sum is also lower bound for any measurement-free X/CX/SWAP/CCX implementation of these exact Boolean outputs: affine gates preserve span of nonlinear quotient classes, each CCX adds at most one class, disjoint block monomials independent; not unrestricted quantum lower bound",
                rows=rows)
    Path(out).write_text(json.dumps(result,indent=2))
    return result
if __name__=="__main__":run()

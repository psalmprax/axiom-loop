"""Existing APEDP exact cyclotomic DenseExact verifies every local matrix
of SCIENTIA-X's candidate; independent integer contraction of frozen 10M queries.
No SCIENTIA-X search code imported.
"""
from pathlib import Path
import sys,json,hashlib,copy
from adapter import ROOT,P,REPO,COMMIT,pinned_verifier,require,digest,load
CAMPAIGN='dea7b8386f11fca637b6f82559c279273157a7432e8396e21fb9b89d354c68c8'
PHASE_PIN='79b5dbff5e1c72234fc7a7d1c6a5c88c1a728e421b13532191a453ad3c9ec336'
ORACLE_PIN='685f7752bdc218ea147dd419bd5fa0d4b78bb5b8528af4141253957f03aca01c'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def square(a):
    p,q,r,s=a;return [p*p+q*r,p*q+q*s,r*p+s*r,r*q+s*s]
def bits(query,j,n,k):
    x={0:j==0,1:j==n-2,2:j%3==1,3:True,4:False,5:j in(0,1),6:j==0,7:True,8:j==n-2}[query]
    z={4:True,5:j in(0,1),6:j==0,7:(j in(0,n-1))^(j<3*k and j%3==2)^(0<j<=3*k and j%3==0),8:j in(n-3,n-1)}.get(query,False)
    return int(x),int(z)
def chart(query,t,n,k):
    a=3*t;v=[bits(query,a+j,n,k)for j in range(4)]
    return int(t<k),sum(x<<j for j,(x,z)in enumerate(v)),sum(z<<j for j,(x,z)in enumerate(v[:3]))
def runs(query,n,k):
    m=(n-1)//3
    # Every descriptor except finite boundary wires and prefix cutoff is
    # period-3 in physical wires, hence constant within each tile interval.
    # Split the unique containing tiles for endpoint events; for shared
    # endpoint on d/a boundary include both adjacent tiles.
    cuts={0,m,k}
    for wire in{0,1,2,n-1,n-2,n-3,3*k,3*k+1}:
        for t in (wire//3-1,wire//3,wire//3+1):
            if 0<=t<=m:cuts.add(t)
    rr=[]
    for a,b in zip(sorted(cuts),sorted(cuts)[1:]):
        if not a<b:continue
        key=chart(query,a,n,k);require(key==chart(query,b-1,n,k),'descriptor interval mismatch')
        if rr and rr[-1][0]==key:rr[-1]=(key,rr[-1][1]+b-a)
        else:rr.append((key,b-a))
    require(sum(c for _,c in rr)==m,'run coverage')
    return rr
def evaluate(tables,n,k):
    rows=[];products=skips=run_count=0
    for query in range(9):
        rr=runs(query,n,k);run_count+=len(rr);v=[1,1];power=0
        for key,length in rr:
            a,e,lam=tables[key]
            if not any(v)or not any(a)or(lam==0 and length>1):
                v=[0,0];skips+=1;continue
            u,w=v;v=[u*a[0]+w*a[2],u*a[1]+w*a[3]];products+=1
            if lam<0 and length%2==0:v=[-x for x in v]
            power+=e*length
            if length>1 and lam:power+=(abs(lam).bit_length()-1)*(length-1)
            if any(v):
                q=min((abs(x)&-abs(x)).bit_length()-1 for x in v if x)
                v=[x>>q for x in v];power+=q
        final=bits(query,n-1,n,k)[1];s=v[0]+(-1 if final else 1)*v[1]
        ov={5:2,6:1,7:2*k+2-2*(3*k==n-1)}.get(query,0)
        if ov%2:require(s==0,'odd-Y real phase contradiction')
        if s:
            e=(abs(s)&-abs(s)).bit_length()-1;require(abs(s)==1<<e,'unexpected nondyadic normalized value')
            numerator=(1 if s>0 else-1)*(-1 if ov%4==2 else 1);denominator=n-power-e;require(denominator>=0,'unnormalized probability')
        else:numerator=denominator=0
        rows.append(dict(query=query,numerator=numerator,denominator_exponent=denominator))
    return dict(observables=rows,run_count=run_count,vector_matrix_products=products,zero_run_skips=skips,matrix_matrix_products=0)
def verify(cert,receipt):
    pinned_verifier();require(sha(REPO/'apedp_dyn/vqc_exact_oracle.py')==ORACLE_PIN,'APEDP DenseExact source mismatch')
    from apedp_dyn.vqc_exact_oracle import DenseExact
    require(set(cert)=={'schema','parent_sha256','problem_id','records'}and cert['schema']=='scientia-x.qos.phase.recurrence.v1'and cert['problem_id']==CAMPAIGN and cert['parent_sha256']==PHASE_PIN,'candidate identity/scope')
    require(receipt['problem_id']==CAMPAIGN and receipt['candidate_sha256']==digest(cert),'candidate receipt digest')
    require(receipt['request']==dict(version='qos.stream.phasechain.v1',qubits=10000000,cubic_tiles=50000),'request mismatch')
    require(sha(ROOT/'qos-r2/phase/10m-chart.json')==PHASE_PIN,'phase parent digest mismatch')
    tbl={}
    for rec in cert['records']:
        require(type(rec)is dict and set(rec)=={'cubic','x','z','dyadic_shift','finite_field','heldout_steps','lambda','matrix','proposer_lags','train_steps'},'recurrence schema')
        c,x,z=[rec[k]for k in('cubic','x','z')];require(all(type(v)is int for v in(c,x,z))and c in(0,1)and 0<=x<16 and 0<=z<8,'chart coordinate')
        key=c,x,z;require(key not in tbl,'duplicate chart')
        g=[['CZ',0,1],['CZ',1,2],['CZ',2,3]]
        if c:g += [['CCZ',0,1,2],['CCZ',0,1,3]]
        flip=[['X',j]for j in range(4)if x>>j&1]
        tape=[['Z',j]for j in range(3)if z>>j&1]+g+flip+g+flip
        mat=[0]*4
        for basis in range(16):
            state=DenseExact(4,basis).run(tape);a=state.v[basis]
            require(a.k==0 and a.c[0]in(-1,1)and a.c[1:]==(0,0,0)and all(v.c==(0,0,0,0)for i,v in enumerate(state.v)if i!=basis),'not a signed basis return')
            mat[2*(basis&1)+(basis>>3)]+=a.c[0]
        shift=min((abs(a)&-abs(a)).bit_length()-1 for a in mat if a)if any(mat)else 0
        normal=[a>>shift for a in mat]
        require(type(rec['dyadic_shift'])is int and rec['dyadic_shift']==shift and type(rec['matrix'])is list and all(type(a)is int for a in rec['matrix'])and rec['matrix']==normal,'APEDP reconstructed matrix mismatch')
        lam=rec['lambda'];require(type(lam)is int and (lam==0 or abs(lam)&(abs(lam)-1)==0),'unsupported recurrence eigenvalue')
        require(square(normal)==[a*lam for a in normal],'exact recurrence identity mismatch')
        if not any(normal):require(lam==0,'noncanonical zero recurrence')
        tbl[key]=normal,shift,lam
    require(len(tbl)==256,'incomplete chart coverage')
    got=evaluate(tbl,10000000,50000)
    require(got['observables']==receipt['candidate']['observables'],'independent compact contraction observable mismatch')
    require(got['vector_matrix_products']<=receipt['candidate']['vector_matrix_products'],'independent compaction unexpectedly worse')
    # Fresh exhaustive practical-width panel: uncompressed transfer on every
    # actual tile, using APEDP reconstructed full matrices, not recurrence.
    comparisons=0
    for m in range(1,35):
      n=3*m+1
      for k in range(1,m+1):
        fresh=evaluate(tbl,n,k)['observables']
        for q,row in enumerate(fresh):
            p0,p1=1,1
            for t in range(m):
                a,e,_=tbl[chart(q,t,n,k)]
                p0,p1=(p0*a[0]+p1*a[2])<<e,(p0*a[1]+p1*a[3])<<e
            v=p0+((-1)**bits(q,n-1,n,k)[1])*p1
            ov=sum(x*z for x,z in (bits(q,j,n,k)for j in range(n)))
            if v:
                require(ov%2==0,'literal odd-Y mismatch')
                if ov%4==2:v=-v
                require(abs(v)&(abs(v)-1)==0,'unexpected non-power result')
                expect=dict(query=q,numerator=1 if v>0 else-1,denominator_exponent=n-(abs(v).bit_length()-1))
            else:expect=dict(query=q,numerator=0,denominator_exponent=0)
            require(row==expect,'fresh literal comparison failed')
            comparisons+=1
    archived=load(ROOT/'qos100k/stream10m/receipt-10m.json')
    require(got['observables']==[{k:r[k]for k in('query','numerator','denominator_exponent')}for r in archived['observables']],'literal archived observables differ')
    return dict(passed=True,schema='qos.nexus.apedp.phase.recurrence.v1',problem_id=CAMPAIGN,apedp_commit=COMMIT,apedp_oracle_sha256=ORACLE_PIN,parent_sha256=PHASE_PIN,candidate_sha256=digest(cert),source_receipt_sha256=digest(receipt),independent_apedp_exact_basis_replays=4096,verified_recurrence_charts=256,actual_query_results=got,scientia_claimed_query_results=receipt['candidate'],fresh_uncompressed_descriptor_query_comparisons=comparisons,baseline_matrix_products=receipt['baseline']['matrix_products'],no_new_backend_samples=True,scope='exact signed local matrix derivation by APEDP DenseExact plus integer recurrence and fixed nine 10M descriptors; no gate savings, no arbitrary state or physical speed claim')
def main():
    directory=P.parent/'scientia/results'
    c=load(directory/'certificate.json');r=load(directory/'receipt.json')
    out=verify(c,r)
    # Verify the exact SCIENTIA coalesced artifact's own partition, rather than
    # merely matching its displayed result. All run keys and boundaries must match.
    a=load(directory/'coalesced-artifact.json');b=load(directory/'coalesced-receipt.json')
    require(a['schema']=='scientia-x.qos.phase.coalesced.v1'and a['problem_id']==b['problem_id']==CAMPAIGN and a['request']==r['request'],'coalesced request identity')
    require(a['parent_sha256']==sha(directory/'receipt.json')==b['parent_sha256'] and a['certificate_sha256']==sha(directory/'certificate.json')==b['certificate_sha256'] and digest(a)==b['artifact_sha256'],'coalesced artifact pins')
    expected=[]
    for q in range(9):
        pos=0;z=[]
        for key,length in runs(q,10000000,50000):
            z.append([pos,pos+length,list(key)]);pos+=length
        expected.append(dict(query=q,runs=z))
    require(a['partitions']==expected,'coalesced partition mismatch')
    require(out['actual_query_results']==b['candidate'],'coalesced candidate result mismatch')
    out.update(coalesced_candidate_sha256=digest(a),coalesced_receipt_sha256=digest(b),coalesced_artifact_raw_sha256=sha(directory/'coalesced-artifact.json'),coalesced_candidate_independently_admitted=True)
    (P/'phase-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()

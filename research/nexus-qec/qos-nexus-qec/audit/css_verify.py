"""Independent exact CSS matrix and bounded distance verifier using APEDP.
CSS binary row bitmasks; no decoder/extraction claim from code-distance proof.
"""
import argparse,json,hashlib,subprocess,sys,itertools,importlib
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[1];REPO=ROOT/'qos-nexus/repos/science'
COMMIT='c21bfb37d480104425bac447fd7571a894779f3b'
PINS={'apedp_dyn/__init__.py':'2df3df26c50344a5dd394cfc9ce1a149bb9978be2fa942f8d27446a045d84582','apedp_dyn/_lazy.py':'35dc1abdb15de31e46f5799cdcb926721f2e797f8e39be937d667b79ba903b49',
'apedp_dyn/omega_qdc_qec.py':'06a307f469c5b580c1c14ef15a6a1415d7a28c2127d39b5b050396a0dd8e054e',
'apedp_dyn/omega_qdc_certificate.py':'1aacafe07291d9506647874af55cc91484dd329be4c0831a12c93c3eb9b3e375',
'apedp_dyn/omega_qdc_scalable.py':'9876efd140fb2e04a04332bfb13abbe77050dd17ea1a3d8b2b8b51587b11ca1f'}
def require(v,msg):
    if not v:raise ValueError(msg)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def apedp():
    require(subprocess.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()==COMMIT,'APEDP revision mismatch')
    for f,h in PINS.items():
        p=REPO/f;require(p.is_file()and not p.is_symlink()and hashlib.sha256(p.read_bytes()).hexdigest()==h,'APEDP source mismatch')
    if str(REPO)not in sys.path:sys.path.insert(0,str(REPO))
    mod=importlib.import_module('apedp_dyn.omega_qdc_qec')
    require(Path(mod.__file__).resolve()==(REPO/'apedp_dyn/omega_qdc_qec.py').resolve(),'APEDP import provenance')
    return mod
def reduce_rows(rows):
    # Independent low-pivot elimination (APEDP uses highest pivots).
    basis={}
    for v in rows:
        while v:
            q=v&-v
            if q in basis:v^=basis[q]
            else:basis[q]=v;break
    return basis
def member(x,b):
    while x:
        q=x&-x
        if q not in b:return False
        x^=b[q]
    return True
def orth(x,rows):return not any((x&y).bit_count()%2 for y in rows)
def axis_distance(n,opposite,same,max_distance,cap):
    cols=[sum(((r>>j)&1)<<i for i,r in enumerate(opposite))for j in range(n)]
    b=reduce_rows(same);tested=0
    for w in range(1,max_distance+1):
        for support in itertools.combinations(range(n),w):
            tested+=1
            require(tested<=cap,'distance search resource cap, refuse exact distance')
            mask=sum(1<<j for j in support);sy=0
            for j in support:sy^=cols[j]
            if not sy and not member(mask,b):
                return dict(exact_distance=w,lower_bound=w,witness=mask,patterns_examined=tested)
    return dict(exact_distance=None,lower_bound=max_distance+1,witness=None,patterns_examined=tested)
def verify(n,hx,hz,claimed_k,claimed_distance,*,max_patterns=3000000):
    m=apedp()
    require(type(n)is int and 3<=n<=256 and type(claimed_k)is int and type(claimed_distance)is int and 1<=claimed_distance<=8,'scope bounds')
    for H in(hx,hz):
        require(type(H)is list and all(type(r)is int and 0<r<1<<n for r in H),'strict binary matrix')
    rx,rz=len(reduce_rows(hx)),len(reduce_rows(hz))
    require(rx==len(m.basis(hx))and rz==len(m.basis(hz)),'APEDP rank disagreement')
    require(all((x&z).bit_count()%2==0 and not m.symplectic(n,x,z<<n)for x in hx for z in hz),'anticommuting CSS checks')
    k=n-rx-rz;require(k==claimed_k and k>0,'wrong logical dimension')
    # APEDP verify_code requires independent stabilizer generators; select
    # actual independent row-space basis (same signed + CSS generators).
    checks=list(reduce_rows(hx).values())+[r<<n for r in reduce_rows(hz).values()]
    apedp_dist=None
    if n<=16 and claimed_distance<=4:
        apedp_dist=m.verify_code(n,checks,max_distance=claimed_distance)
        require(apedp_dist['k']==k and apedp_dist['distance']==claimed_distance,'APEDP exact stabilizer distance mismatch')
    # Independently pure X / pure Z normalizer logical search. CSS mixed
    # logical support cannot be smaller than its nontrivial pure component.
    x=axis_distance(n,hz,hx,claimed_distance,max_patterns)
    z=axis_distance(n,hx,hz,claimed_distance,max_patterns)
    lows=[a['lower_bound']for a in(x,z)]
    exact=[a['exact_distance']for a in(x,z)if a['exact_distance']is not None]
    require(bool(exact)and min(exact)==claimed_distance and min(lows)==claimed_distance,'claimed distance not exactly certified')
    for row,opp,same in((x,hz,hx),(z,hx,hz)):
        if row['witness']is not None:require(orth(row['witness'],opp)and not member(row['witness'],reduce_rows(same))and row['witness'].bit_count()==row['exact_distance'],'invalid independent logical witness')
    return dict(passed=True,schema='qos.nexus.apedp.css-proof.v1',apedp_commit=COMMIT,apedp_source_pins=PINS,n=n,k=k,distance=claimed_distance,rank_hx=rx,rank_hz=rz,hx_sha256=digest(hx),hz_sha256=digest(hz),code_sha256=digest(dict(n=n,hx=hx,hz=hz)),commutation_pairs_checked=len(hx)*len(hz),x_axis=x,z_axis=z,apedp_full_pauli_verification=apedp_dist,scope='exact CSS stabilizer commutation, encoded dimension and bounded complete CSS distance; APEDP rank/symplectic, full APEDP Pauli distance only n<=16,d<=4; no syndrome circuit-noise guarantee')
def hamming(m):
    n=(1<<m)-1
    H=[sum(1<<j for j in range(n)if ((j+1)>>i)&1)for i in range(m)]
    return n,H,H,n-2*m,3
def main():
    a=argparse.ArgumentParser();a.add_argument('--hamming',nargs='+',type=int);a.add_argument('--code',type=Path);a.add_argument('--out',type=Path,required=True);r=a.parse_args()
    args=[hamming(m)for m in r.hamming]if r.hamming else[]
    if r.code:
        x=json.loads(r.code.read_text());args.append((x['n'],x['hx'],x['hz'],x['k'],x['d']))
    out=[verify(*x)for x in args];r.out.write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()

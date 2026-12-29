"""Recover field and Frobenius-paired geometries from independently scrambled
binary tensor coordinates. A label, polynomial and splitting map are never
supplied to the recognition engine. Source rank42/62 fixtures are user
research evidence extracted from the credited Apache-2.0 public generator.
"""
import argparse,json,random,time,subprocess
from pathlib import Path
from axiom_loop.geometry.field_geometry import *
from axiom_loop.geometry.charts import Basis,combine

def scramble(n,rng):
    # product of invertible shears and swaps; each side independently hidden
    c=[1<<i for i in range(n)]
    for _ in range(5*n):
        i,j=rng.sample(range(n),2);c[i]^=c[j]
    return c

def transform(table,A,B,C):
    m=len(A);n=len(B)
    return [[combine(C,combine([combine(r,b)for r in table],a))for b in B]for a in A]
def paired_table(p):
    n=p.bit_length()-1
    return [[pmul(1<<i,1<<j,p)|(pmul(1<<i,pmul(1<<j,1<<j,p),p)<<n)for j in range(n)]for i in range(n)]
def slices(table,m):
    n=len(table);return [[sum(((table[i][j]>>k)&1)<<j for j in range(n))for i in range(n)]for k in range(m)]
from axiom_loop.geometry.paired_geometry import recover_pair,verify_pair
def main(o):
    rng=random.Random(532235);reports=[];start=time.monotonic()
    for n in (6,8,12,16,24):
        p=modulus(n);g=field_grid(p)
        for k in range(o.cases):
            A,B,C=(scramble(n,rng)for _ in range(3));table=transform(g,A,B,C)
            r=discover_tensor(table)
            assert r['recognized']and verify_field(table,r['certificate'])and verify_terms(table,r['terms'])
            reports.append(dict(n=n,case=k,hidden_input=table,baseline_schoolbook=n*n,baseline_symmetric=n*(n+1)//2,**r))
        print('degree',n,'rank',r['rank'],'subfields',list(r['subfields']),flush=True)
    source42=json.loads(Path(o.field42).read_text());source62=json.loads(Path(o.paired62).read_text())['terms']
    actual42=from_terms(12,source42);actual62=from_terms(12,source62,24)
    assert actual42==field_grid(0x1053) and actual62==paired_table(0x1053)
    r42=discover_tensor(actual42);assert r42['recognized']
    # An altered table that breaks the commutative normalized field algebra
    # must not be accepted. Test independent mutations.
    refused=0
    for _ in range(32):
        A,B,C=(scramble(12,rng)for _ in range(3));t=transform(actual42,A,B,C)
        i,j=rng.randrange(12),rng.randrange(12);t[i][j]^=1<<rng.randrange(12)
        if recover_field(t) is None:refused+=1
    assert refused==32
    # A full 24-output chart is hidden independently from the input bases.
    A,B=(scramble(12,rng)for _ in range(2));C=scramble(24,rng);joint=transform(actual62,A,B,C)
    M=slices(joint,24);Path(o.spectrum_in).write_text('24 12\n'+''.join(' '.join(map(str,row))+'\n'for row in M))
    r=subprocess.run([o.native,o.spectrum_in,o.spectrum_out],check=True,capture_output=True,text=True)
    full=list(map(int,Path(o.spectrum_out).read_text().split()));joint_geometry=recover_pair(joint,full)
    assert joint_geometry is not None and joint_geometry['relative_frobenius']in (1,11) and verify_pair(joint,joint_geometry)
    receipt=dict(seed=532235,randomized_fields=len(reports),negative_refused=refused,fields=reports,actual42=r42,paired62=dict(input=joint,geometry=joint_geometry,rank_spectrum=r.stderr.strip(),baseline_terms=62),seconds=time.monotonic()-start)
    Path(o.output).write_text(json.dumps(receipt,indent=2)+'\n');print('actual42',r42['rank'],'paired split',joint_geometry['relative_frobenius'],r.stderr.strip(),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('field42');p.add_argument('paired62');p.add_argument('native');p.add_argument('spectrum_in');p.add_argument('spectrum_out');p.add_argument('output');p.add_argument('--cases',type=int,default=5);main(p.parse_args())

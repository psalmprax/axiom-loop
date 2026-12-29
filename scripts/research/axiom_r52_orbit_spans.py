"""Generate all 2D subspaces of the 9 GF64 semilinear translates of the
baseline inverse residual after quotient by each representative frame."""
from pathlib import Path
import itertools,argparse,json
from axiom_r52_frame_orbits import gf,permute,power,combine,solve_basis,reduce_coord
def main(frames,target,baseline,output):
    rows=[list(map(int,l.split()))for l in Path(frames).read_text().splitlines()]
    target=list(map(int,Path(target).read_text().split()))
    old=list(map(int,Path(baseline).read_text().split()))
    perms={tuple(gf(c,power(x,1<<i,67))for x in range(64)) for c in range(1,64) for i in range(6)}
    allspans=[]
    for f in rows:
        B=solve_basis([(1<<64)-1]+f[16:]+target);spans=set();rspaces=set()
        for p in perms:
            R=solve_basis([reduce_coord(permute(y,p),B)[0]for y in old]);dirs=[x for x,m in R.values()];assert len(dirs)==3
            r=[combine(dirs,j)for j in range(1,8)];rspaces.add(tuple(sorted(r)))
            spans.update(tuple(sorted((a,b,a^b)))for a,b in itertools.combinations(r,2))
        assert len(rspaces)==9 and len(spans)==63
        allspans.append(sorted(spans))
    Path(output).write_text(''.join(f'{i} '+ ' '.join(map(str,s))+'\n'for i,rs in enumerate(allspans)for s in rs))
    print('permutations',len(perms),'representatives',len(rows),'residual subspaces',sum(map(len,allspans)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('frames');p.add_argument('target');p.add_argument('baseline');p.add_argument('output');a=p.parse_args();main(a.frames,a.target,a.baseline,a.output)

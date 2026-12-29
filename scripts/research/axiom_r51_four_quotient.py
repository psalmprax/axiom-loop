"""Create the exact packed quotient input and coordinate ledger for four-circuit search."""
import argparse,json
from pathlib import Path
from axiom_r51_rank_escape import outer,solve_basis,reduce_coord,verify
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('packed',type=Path);p.add_argument('ledger',type=Path);a=p.parse_args();inc=json.loads(a.baseline.read_text());assert verify(inc);b=solve_basis([outer(x)for x,_,_ in inc]);positions=[j for j in range(78)if j not in b];assert len(positions)==36
 rows=[]
 for x in range(1,4096):
  c,m=reduce_coord(outer(x),b)
  if c:rows.append((x,sum(((c>>j)&1)<<i for i,j in enumerate(positions)),m))
 assert len(rows)==len(set(c for x,c,m in rows))==4046
 a.packed.write_text(''.join(f'{c}\n'for x,c,m in rows));a.ledger.write_text(json.dumps(rows)+'\n')

"""Independent scalar GF64 verification of actual truth-table XAG receipts."""
from pathlib import Path
import json,hashlib
def parse(p):
    rows=p.read_text().splitlines();n,k=map(int,rows[0].split());g=[tuple(map(int,r.split()))for r in rows[1:n+1]];o=list(map(int,rows[n+1].split()));assert len(o)==k
    return dict(gates=g,output_masks=o)
def evaluate(net,x):
    bits=[1]+[(x>>j)&1 for j in range(6)]
    def linear(m):
        assert not m>>len(bits)
        return sum(v for i,v in enumerate(bits)if m>>i&1)%2
    for a,b in net['gates']:bits.append(linear(a)&linear(b))
    return sum(linear(m)<<i for i,m in enumerate(net['output_masks']))
def mul(a,b):
    # Independent carryless product and long division by x^6+x+1.
    z=0
    for i in range(6):
        if b>>i&1:z^=a<<i
    while z>=64:z^=67<<(z.bit_length()-7)
    return z
def inverse(x):
    if not x:return 0
    return next(y for y in range(1,64)if mul(x,y)==1)
def main():
    source=parse(Path('inverse-source.txt'));want=[inverse(x)for x in range(64)]
    assert [evaluate(source,x)for x in range(64)]==want
    data=json.loads(Path('inverse-omission-wide.json').read_text());final=data['final'];assert [evaluate(final,x)for x in range(64)]==want
    bad={**final,'output_masks':list(final['output_masks'])};bad['output_masks'][0]^=1
    assert [evaluate(bad,x)for x in range(64)]!=want
    control=json.loads(Path('inverse-redundant.json').read_text());old=parse(Path('inverse-redundant.txt'))
    assert control['final_and']==1 and [evaluate(old,x)for x in range(64)]==[evaluate(control['final'],x)for x in range(64)]
    return dict(baseline_and=len(source['gates']),final_and=len(final['gates']),exact_values=64,negative_rejected=True,control_old=2,control_final=1,control_exact_values=64,rounds=data['rounds'],total_probes=data['total_probes'],scope='XAG AND scaffold only; no new native CCX reduction or full decoder improvement',source_sha=hashlib.sha256(Path('inverse-source.txt').read_bytes()).hexdigest())
if __name__=='__main__':
    d=main();Path('inverse-review.json').write_text(json.dumps(d,indent=2)+'\n');print(d)

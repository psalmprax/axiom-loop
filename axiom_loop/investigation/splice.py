"""Public-example-only native whole-word repair and independent replay."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from ..research.verify import execute

@contextmanager
def engine():
    with TemporaryDirectory() as tmp:
        path=Path(tmp); exe=path/'splice'
        prefix,entry,_=(Path(__file__).resolve().parents[1]/'deep/frontier.cpp').read_text().partition('\nint main() {')
        if not entry:raise ValueError('frontier interpreter layout changed')
        (path/'frontier_impl.hpp').write_text(prefix)
        subprocess.run(['c++','-O3','-std=c++17','-I',tmp,str(Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
        yield exe

def propose(exe,tasks,*,width=384,depth=25,budget=240000,seed=28):
    if (type(width) is not int or not 2<=width<=4096 or type(depth) is not int or not 1<=depth<=25 or
        type(budget) is not int or not 100<=budget<=6000000 or type(seed) is not int or not 0<=seed<=2**32-1
        or not 1<=len(tasks)<=10000):raise ValueError('invalid repair settings')
    stream=[len(tasks)]
    for i,(xs,ys) in enumerate(tasks):
        stream.extend((width,depth,budget,(seed+i)%2**32))
        for rows in (xs,ys):
            if len(rows)!=5:raise ValueError('five rows required')
            for row in rows:
                if len(row)>9 or any(type(v) is not int or abs(v)>10**9 for v in row):raise ValueError('invalid row')
                stream.extend((len(row),*row))
    proc=subprocess.run([str(exe)],input=' '.join(map(str,stream)),capture_output=True,check=True,text=True,timeout=600)
    records=[]
    for line,(xs,ys) in zip(proc.stdout.splitlines(),tasks,strict=True):
        steps,*words=line.split()
        fits=[tuple(ord(v)-97 for v in w) for w in words]
        if (not 0<=int(steps)<=budget or len(fits)>64 or any(not 1<=len(p)<=depth or
            any(execute(p,q)!=list(y) for q,y in zip(xs,ys)) for p in fits)):raise ArithmeticError('native repair mismatch')
        records.append(dict(steps=int(steps),fits=fits))
    return records

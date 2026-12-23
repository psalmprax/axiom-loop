"""Reconstruct a list pipeline from instrumented intermediate observations."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from ..research.verify import execute


@contextmanager
def engine():
    with TemporaryDirectory() as tmp:
        exe=Path(tmp)/'segments'
        prefix,entry,_=(Path(__file__).resolve().parents[1]/'deep/frontier.cpp').read_text().partition('\nint main() {')
        if not entry:
            raise ValueError('frontier interpreter layout changed')
        (Path(tmp)/'frontier_impl.hpp').write_text(prefix)
        subprocess.run(['c++','-O3','-std=c++17','-I',tmp,str(Path(__file__).with_suffix('.cpp')),
                        '-o',str(exe)],check=True)
        yield exe


def reconstruct(exe,panels,spans,*,budget=400000):
    """Use ordered snapshots only. Missing evidence is reported as unresolved."""
    if (len(panels)!=len(spans)+1 or not spans or any(type(n) is not int or not 1<=n<=4 for n in spans)
            or sum(spans)>25 or type(budget) is not int or not 1<=budget<=500000):
        raise ValueError('invalid segmentation')
    n=len(panels[0])
    if not 1<=n<=64 or any(len(panel)!=n for panel in panels):
        raise ValueError('inconsistent observation panels')
    stream=[len(spans)]
    for i,depth in enumerate(spans):
        stream.extend((n,depth,budget))
        for panel in panels[i:i+2]:
            for row in panel:
                if row is None or len(row)>9 or any(type(x) is not int or abs(x)>10**9 for x in row):
                    raise ValueError('invalid bounded snapshot')
                stream.extend((len(row),*row))
    proc=subprocess.run([str(exe)],input=' '.join(map(str,stream)),text=True,
                        capture_output=True,check=True,timeout=60)
    steps=0
    pieces=[]
    for i,(line,width) in enumerate(zip(proc.stdout.splitlines(),spans,strict=True)):
        cost,word=line.split()
        if not 0<=int(cost)<=budget:
            raise ArithmeticError('invalid native work count')
        steps+=int(cost)
        if word=='?':
            pieces.append(None)
            continue
        p=() if word=='_' else tuple(ord(x)-97 for x in word)
        if len(p)>width or any(execute(p,row)!=list(y) for row,y in zip(panels[i],panels[i+1])):
            raise ArithmeticError('segment replay failed')
        pieces.append(p)
    report=dict(steps=steps,segments=pieces,intermediate_labels=n*(len(spans)-1),
                final_labels=n,answer=None,status='unresolved')
    if None in pieces:
        return report
    candidate=sum(pieces,())
    if not candidate:
        # Empty segments mean local identity. Supply a legal whole-word identity.
        if sum(spans)<2:return report
        candidate=(0,0)
    if any(execute(candidate,row)!=list(y) for row,y in zip(panels[0],panels[-1])):
        raise ArithmeticError('end-to-end replay failed')
    report.update(answer=candidate,status='sample_consistent')
    return report

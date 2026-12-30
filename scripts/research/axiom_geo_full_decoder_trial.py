"""Experimental full public R50 raw rebuild with one R9 reciprocal child.

Uses pinned archive and original source hash verification; modifies only a
copy of frozen_entry so the original verified split_finish module is patched
after extraction. No official files or submitted artifacts are changed.
"""
import argparse,hashlib,json,shutil,subprocess,zipfile
from pathlib import Path
SHA='9fe082e0d22e3b95b802b0c0ba548c6798ebd869cff503446af2fb82ea11148e'
ENTRY='repo/runs/20261119T035200Z-dqi-split-finish/jet_terminal17_kit/frozen_entry.py'
def run(archive,official,chart,workspace,cpu):
    assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()==SHA
    workspace.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(archive)as z:
        for name in z.namelist():
            if name.startswith('generators/dqi/')and '..' not in Path(name).parts:z.extract(name,workspace)
    kit=workspace/'generators/dqi';entry=kit/ENTRY;s=entry.read_text()
    text=chart.read_text()
    import re
    width=max(map(int,re.findall(r'\bq(\d+)\b',text)))+1
    # Guard the original source and use local KMX literal. Register lines
    # are not injected: the parent's source, target and workspace are mapped.
    replacement="""    import compact_inverse22 as _r9_mod
    if not getattr(_r9_mod, '_r9_installed', False):
        import kickmix as _r9_km
        _r9_original=_r9_mod.inverse_six_cubic
        _r9_text=CHART_LITERAL
        _r9_width=CHART_WIDTH
        def _r9_child(builder,source,target=None,zero_flag=None):
            if zero_flag is not None:
                return _r9_original(builder,source,target,zero_flag)
            if target is None:target=builder.alloc_qubits(6)
            assert len(source)==len(target)==6 and not set(source)&set(target)
            workspace=builder.alloc_qubits(_r9_width-12)
            wires=list(source)+list(target)+list(workspace)
            bits={}
            for line in _r9_text.splitlines():
                p=line.split();op=p[0]
                if op in ('APPEND_TO_REGISTER','REGISTER'):continue
                def q(i):return wires[int(p[i][1:])]
                if op=='X':builder.x(q(1))
                elif op=='CX':builder.cx(q(1),q(2))
                elif op=='CCX':builder.ccx(q(1),q(2),q(3))
                elif op=='HMR':
                    m=builder.alloc_bits(1)[0];bits[p[2]]=m;builder.hmr(q(1),m)
                elif op=='CZ':
                    assert p[3]=='if' and p[4] in bits
                    builder.ccz(q(1),q(2),bits[p[4]])
                else:raise ValueError(op)
            if bits:builder.free(_r9_km.array(list(bits.values())))
            builder.free(workspace)
            return target
        _r9_mod.inverse_six_cubic=_r9_child
        _r9_mod._r9_installed=True
    from compact_inverse22 import compact_inverse_twelve
"""
    replacement=replacement.replace('CHART_LITERAL',repr(text)).replace('CHART_WIDTH',str(width))
    anchor="source=frozen/'runs/20261119T035200Z-dqi-split-finish/terminal_jet_latest.py'"
    assert s.count(anchor)==1
    patch="""trial=frozen/'runs/20261119T035200Z-dqi-split-finish/split_finish.py'
original=trial.read_text()
needle='    from compact_inverse22 import compact_inverse_twelve\\n'
assert original.count(needle)==1
trial.write_text(original.replace(needle,REPLACEMENT))
""".replace('REPLACEMENT',repr(replacement))
    s=s.replace(anchor,patch+anchor);assert s.count("--fuse-phase'.split()")==1
    entry.write_text(s.replace("--fuse-phase'.split()","--fuse-phase --raw-only --profile'.split()"))
    out=workspace/'built'
    r=subprocess.run(['/usr/bin/python3.13',str(kit/'rebuild.py'),'--official',str(official.resolve()),'--python','/usr/bin/python3.13','--out',str(out),'--cpu',cpu,'--no-sandbox'])
    receipt=json.loads((out/'rebuild.json').read_text())
    artifact=out/'build/full.kmb'
    print('outer status',r.returncode,'child',receipt['exit_code'],'raw exists',artifact.exists())
    if receipt['exit_code'] or not artifact.exists():raise RuntimeError('raw generator failed')
    import sys
    sys.path.insert(0,str(official.resolve()/'kickmix'))
    import kickmix as km
    c=km.Circuit.from_file(str(artifact));stat=c.operation_statistics()
    result=dict(source_archive_sha=SHA,chart_sha=hashlib.sha256(text.encode()).hexdigest(),build=receipt,
        raw_sha=hashlib.file_digest(artifact.open('rb'),'sha256').hexdigest(),
        qubits=c.num_qubits,static=int(stat.num_toffoli_like),operations=len(c))
    (workspace/'trial.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('archive','official','chart','workspace'):p.add_argument(x,type=Path)
    p.add_argument('--cpu',default='2');a=p.parse_args()
    run(a.archive.resolve(),a.official.resolve(),a.chart.resolve(),a.workspace.resolve(),a.cpu)

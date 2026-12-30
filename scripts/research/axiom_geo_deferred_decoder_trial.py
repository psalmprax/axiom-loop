"""Rebuild actual deferred reciprocal path with a width-guarded R9 child.

The public child consumes its input and returns old entry tower masks. The
adapter therefore swaps the exact XOR inverse into the original register
and measures the old source in the same tower basis. It is not substituted
at tight sites: the caller's live-qubit counter gates allocation.
"""
import argparse,hashlib,json,subprocess,zipfile
from pathlib import Path
from axiom_geo_full_decoder_trial import SHA,ENTRY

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
    addition="""    import kickmix as _r9_km
    _r9_prior=op.A.Prior
    _r9_old=getattr(_r9_prior,'inverse_six_deferred',None)
    _r9_calls={'provider':getattr(_r9_prior,'__name__',str(_r9_prior)),'admitted':0,'retained':0,'live':[]}
    _r9_text=CHART_LITERAL
    _r9_width=CHART_WIDTH
    if _r9_old is not None:
        def _r9_child(b,source):
            live=b.num_allocated_qubits
            _r9_calls['live'].append(live)
            if live+(_r9_width-6)>889:
                _r9_calls['retained']+=1
                return _r9_old(b,source)
            _r9_calls['admitted']+=1
            target=b.alloc_qubits(6)
            workspace=b.alloc_qubits(_r9_width-12)
            wires=list(source)+list(target)+list(workspace)
            bits={}
            for line in _r9_text.splitlines():
                p=line.split();op=p[0]
                if op in ('APPEND_TO_REGISTER','REGISTER'):continue
                def q(i):return wires[int(p[i][1:])]
                if op=='X':b.x(q(1))
                elif op=='CX':b.cx(q(1),q(2))
                elif op=='CCX':b.ccx(q(1),q(2),q(3))
                elif op=='HMR':
                    m=b.alloc_bits(1)[0];bits[p[2]]=m;b.hmr(q(1),m)
                elif op=='CZ':
                    assert p[3]=='if' and p[4] in bits
                    b.ccz(q(1),q(2),bits[p[4]])
                else:raise ValueError(op)
            if bits:b.free(_r9_km.array(list(bits.values())))
            b.free(workspace)
            b.swap(source,target)
            _r9_prior.apply_inplace_linear(b,target,_r9_prior.quadratic_basis(6)['to_tower'])
            masks=[]
            for half in (target[:3],target[3:]):
                mask=b.alloc_bits(3);b.hmr(half,mask);masks.append(mask)
            b.free(target)
            return tuple(masks)
        _r9_prior.inverse_six_deferred=_r9_child
"""
    addition=addition.replace('CHART_LITERAL',repr(text)).replace('CHART_WIDTH',str(width))
    anchor="source=frozen/'runs/20261119T035200Z-dqi-split-finish/terminal_jet_latest.py'"
    patch="""trial=frozen/'runs/20261118T032100Z-dqi-outer-splice/held_scalar_handoffs.py'
original=trial.read_text()
needle='    op=V.P.DirectArithmetic\\n'
assert original.count(needle)==1
original=original.replace(needle,needle+ADDITION)
needle='    def verify():\\n'
assert original.count(needle)==1
original=original.replace(needle,needle+"        (out/'r9_child_calls.json').write_text(json.dumps(_r9_calls,indent=2)+'\\\\n')\\n")
trial.write_text(original)
""".replace('ADDITION',repr(addition))
    assert s.count(anchor)==1;s=s.replace(anchor,patch+anchor);assert s.count("--fuse-phase'.split()")==1
    entry.write_text(s.replace("--fuse-phase'.split()","--fuse-phase --raw-only --profile'.split()"))
    out=workspace/'built'
    r=subprocess.run(['/usr/bin/python3.13',str(kit/'rebuild.py'),'--official',str(official.resolve()),'--python','/usr/bin/python3.13','--out',str(out),'--cpu',cpu,'--no-sandbox'])
    receipt=json.loads((out/'rebuild.json').read_text());artifact=out/'build/full.kmb'
    print('outer status',r.returncode,'child',receipt['exit_code'],'raw exists',artifact.exists())
    if receipt['exit_code'] or not artifact.exists():raise RuntimeError('raw generator failed')
    import sys
    sys.path.insert(0,str(official.resolve()/'kickmix'))
    import kickmix as km
    c=km.Circuit.from_file(str(artifact));stat=c.operation_statistics()
    result=dict(source_archive_sha=SHA,chart_sha=hashlib.sha256(text.encode()).hexdigest(),build=receipt,
        calls=json.loads((out/'build/r9_child_calls.json').read_text()),raw_sha=hashlib.file_digest(artifact.open('rb'),'sha256').hexdigest(),
        qubits=c.num_qubits,static=int(stat.num_toffoli_like),operations=len(c))
    (workspace/'trial.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('archive','official','chart','workspace'):p.add_argument(x,type=Path)
    p.add_argument('--cpu',default='2');a=p.parse_args()
    run(a.archive.resolve(),a.official.resolve(),a.chart.resolve(),a.workspace.resolve(),a.cpu)

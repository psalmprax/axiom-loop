"""Install independently verified public A14 consuming20 transfer at actual
nested_norm_inverse call site in a copied pinned R50 decoder build."""
import argparse,hashlib,json,subprocess,zipfile
from pathlib import Path
SHA='9fe082e0d22e3b95b802b0c0ba548c6798ebd869cff503446af2fb82ea11148e'
ENTRY='repo/runs/20261119T035200Z-dqi-split-finish/jet_terminal17_kit/frozen_entry.py'
def run(archive,official,chart,workspace,cpu):
    assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()==SHA
    workspace.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(archive)as z:
        for name in z.namelist():
            if name.startswith('generators/dqi/')and '..' not in Path(name).parts:z.extract(name,workspace)
    kit=workspace/'generators/dqi';entry=kit/ENTRY;s=entry.read_text();text=chart.read_text();assert s.count('--first-tail 17')==1;s=s.replace('--first-tail 17','--first-tail 1')
    h=kit/'repo/tools/dqi_pair_v12/confluent_ext.py';old=h.read_text()
    for a,b in (
        ('viewB(0, True); make_T(0); shareB(0); inplace0(True); drop_T(0); viewB(0, False)','viewB(0, True); make_T(0); shareB(0); inplace0(True); viewB(0, False)'),
        ('viewB(0, True); make_T(0); inplace0(False); drop_T(0); viewB(0, False)','viewB(0, True); inplace0(False); drop_T(0); viewB(0, False)')):
        assert old.count(a)==1;old=old.replace(a,b)
    # The original zero-pivot-free R1 identity is conditional. At f1=1
    # n_original=0 implies Y=P0^-1, PA1=0 and carry=inv(Y)=P0, not kappa.
    # Normalize to the old relation before measurement; undo when rebuilding.
    for a,b in (
        ('def carry_erase(self, words, carry):','def carry_erase(self, words, carry, flag):'),
        ('def carry_rebuild(self, words, carry):','def carry_rebuild(self, words, carry, flag):'),
        ('self.carry_erase(words, carry)','self.carry_erase(words, carry, E)'),
        ('self.carry_rebuild(words, carry)','self.carry_rebuild(words, carry, E)')):
        assert old.count(a)==1;old=old.replace(a,b)
    adjust='''        assert flag is not None
        for i in range(24): b.ccx(flag, words[0][i], carry[i])
        for i in range(12):
            if k >> i & 1: b.cx(flag, carry[i])
'''
    a='        self.carry_term(words)\n        for i in range(12):'
    assert old.count(a)==1;old=old.replace(a,'        self.carry_term(words)\n'+adjust+'        for i in range(12):')
    a='            if k >> i & 1: b.x(carry[i])\n        self.carry_term(words)\n\n    def old_double'
    assert old.count(a)==1;old=old.replace(a,'            if k >> i & 1: b.x(carry[i])\n'+adjust+'        self.carry_term(words)\n\n    def old_double')
    h.write_text(old)

    addition="""    import kickmix as _r10_km
    _r10_prior=op.A.Prior
    _r10_old=getattr(_r10_prior,'inverse_six_deferred',None)
    _r10_native_three=getattr(_r10_prior,'inverse_three',None)
    _r10_calls={'provider':getattr(_r10_prior,'__name__',str(_r10_prior)),'admitted':0,'retained':0,'hook_retained':0,'width_retained':0,'live':[]}
    _r10_text=CHART_LITERAL
    if _r10_old is not None:
        def _r10_child(b,source):
            live=b.num_allocated_qubits
            _r10_calls['live'].append(live)
            if _r10_prior.inverse_three is not _r10_native_three:
                # The actual full decoder intercepts inverse_three to pay
                # a live zero-test phase debt. Preserve that hook and its
                # calls==1 assertion by retaining the original child.
                _r10_calls['retained']+=1
                _r10_calls['hook_retained']+=1
                return _r10_old(b,source)
            if live+6>889:
                _r10_calls['retained']+=1
                _r10_calls['width_retained']+=1
                return _r10_old(b,source)
            _r10_calls['admitted']+=1
            scratch=b.alloc_qubits(6)
            wires=list(source)+list(scratch)
            bits=b.alloc_bits(10)
            for line in _r10_text.splitlines():
                p=line.split();op=p[0]
                if op in ('APPEND_TO_REGISTER','REGISTER'):continue
                def q(i):return wires[int(p[i][1:])]
                def bit(i):return bits[int(p[i][1:])]
                if op=='CX':b.cx(q(1),q(2))
                elif op=='SWAP':b.swap(q(1),q(2))
                elif op=='X':b.x(q(1))
                elif op=='CCX':b.ccx(q(1),q(2),q(3))
                elif op=='HMR':b.hmr(q(1),bit(2))
                elif op=='Z':
                    assert p[2]=='if';b.cz(q(1),bit(3))
                elif op=='CZ':
                    assert p[3]=='if';b.ccz(q(1),q(2),bit(4))
                elif op=='BIT_STORE0':b.bit_store(bit(1),False)
                elif op=='BIT_INVERT':
                    assert p[2]=='if';b.cx(bit(3),bit(1))
                else:raise ValueError(op)
            b.free(scratch);b.free(bits[6:])
            return bits[:3],bits[3:6]
        _r10_prior.inverse_six_deferred=_r10_child
""".replace('CHART_LITERAL',repr(text))
    anchor="source=frozen/'runs/20261119T035200Z-dqi-split-finish/terminal_jet_latest.py'"
    rolling = r'''r11_path=frozen/'runs/20261118T033800Z-dqi-block-source/emit_source.py'
r11_src=r11_path.read_text()
r11_a=r11_src.index('def xform(b,dest,unit,other,delta,reverse):')
r11_b=r11_src.index('\n\ndef flat',r11_a)
r11_body=r11_src[r11_a:r11_b]
r11_body=r11_body.replace('    for i,t in enumerate(dest):','    ws=[q.id for rows in (dest,unit,other) for row in rows for q in row]\n    assert len(ws)==len(set(ws))\n    prev=0\n    for i,t in enumerate(dest):')
r11_point='        axpy(b,unit[1],unit[0],point)'
assert r11_body.count(r11_point)==2
r11_body=r11_body.replace(r11_point,'        axpy(b,unit[1],unit[0],point ^ prev); prev=point',1).replace(r11_point+'\n','',1)
r11_body += '\n    axpy(b,unit[1],unit[0],prev)\n'
r11_path.write_text(r11_src[:r11_a]+r11_body+r11_src[r11_b:])
'''
    patch=rolling+"""trial=frozen/'runs/20261118T032100Z-dqi-outer-splice/held_scalar_handoffs.py'
original=trial.read_text()
needle='    op=V.P.DirectArithmetic\\n'
assert original.count(needle)==1
original=original.replace(needle,needle+ADDITION)
needle='    def verify():\\n'
assert original.count(needle)==1
original=original.replace(needle,needle+"        (out/'r10_child_calls.json').write_text(json.dumps(_r10_calls,indent=2)+'\\\\n')\\n")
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
        calls=json.loads((out/'build/r10_child_calls.json').read_text()),raw_sha=hashlib.file_digest(artifact.open('rb'),'sha256').hexdigest(),
        qubits=c.num_qubits,static=int(stat.num_toffoli_like),operations=len(c))
    (workspace/'trial.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('archive','official','chart','workspace'):p.add_argument(x,type=Path)
    p.add_argument('--cpu',default='2');a=p.parse_args()
    run(a.archive.resolve(),a.official.resolve(),a.chart.resolve(),a.workspace.resolve(),a.cpu)

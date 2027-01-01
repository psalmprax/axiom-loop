"""CLI: python -m axiom_loop.nexusq compile|run|capabilities|studio."""
import argparse
import json
from pathlib import Path
from . import Program, compile_source, execute, capabilities
from .language import MAX_SOURCE

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('capabilities')
    c=sub.add_parser('compile'); c.add_argument('source')
    o=sub.add_parser('optimize'); o.add_argument('source')
    eq=sub.add_parser('export-qasm'); eq.add_argument('source')
    iq=sub.add_parser('import-qasm'); iq.add_argument('source')
    r=sub.add_parser('run'); r.add_argument('source'); r.add_argument('--ir',action='store_true'); r.add_argument('--shots',type=int)
    r.add_argument('--seed',type=int,default=0); r.add_argument('--batch',type=int,default=250000); r.add_argument('--certify',action='store_true')
    s=sub.add_parser('studio'); s.add_argument('--port',type=int,default=8751)
    from .scientific_dispatch import add_cli
    add_cli(sub)
    a=p.parse_args()
    try:
        if a.command=='scientific':
            from .scientific_dispatch import cli
            raise SystemExit(cli(a))
        if a.command=='studio':
            from .studio import serve
            return serve(a.port)
        if a.command=='capabilities': out=capabilities()
        else:
            path=Path(a.source)
            with path.open('rb') as f: source=f.read((500000 if getattr(a,'ir',False) else MAX_SOURCE)+1)
            if len(source)>(500000 if getattr(a,'ir',False) else MAX_SOURCE): raise ValueError('input size budget')
            if a.command=='import-qasm':
                from .qasm import import_qasm
                print(json.dumps(import_qasm(source.decode('utf-8')).to_dict(),indent=2)); return
            program=Program.from_dict(json.loads(source)) if getattr(a,'ir',False) else compile_source(source.decode('utf-8'))
            if a.command=='export-qasm':
                from .qasm import export_qasm
                print(export_qasm(program),end=''); return
            if a.command=='compile':out=program.to_dict()
            elif a.command=='optimize':
                from .optimizer import optimize,verify
                candidate,proof=optimize(program)
                out={'original':program.to_dict(),'optimized':candidate.to_dict(),'proof':proof,'verification':verify(program,candidate,proof)}
            else:out=execute(program,shots=a.shots,seed=a.seed,batch=a.batch,certify=a.certify)
        print(json.dumps(out,indent=2,allow_nan=False))
    except (ValueError,TypeError,ArithmeticError,ImportError,OSError) as exc:
        p.exit(2,f'nexus-q: {exc}\n')
if __name__=='__main__':main()

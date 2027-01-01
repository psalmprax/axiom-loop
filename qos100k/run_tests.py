"""Portable suite launcher; keeps legacy backend-local imports separate."""
from pathlib import Path
import os,subprocess,sys
def main():
    root=Path(__file__).resolve().parent.parent;q=root/'qos100k'
    for name in ('compiler','stabilizer','tensor','qec','audit'):
        files=sorted((q/name).glob('test*.py'))
        if not files:continue
        env=os.environ.copy();env['PYTHONPATH']=os.pathsep.join((str(q/name),str(root),env.get('PYTHONPATH','')));env.setdefault('OPENBLAS_NUM_THREADS','1')
        p=subprocess.run([sys.executable,'-m','pytest','-q',*[str(x)for x in files]],cwd=root,env=env)
        if p.returncode:return p.returncode
    for subdir in (q/'stabilizer'/'large10m',q/'tensor'/'large10m'):
        files=sorted(subdir.glob('test*.py'))
        if files:
            env=os.environ.copy();env['PYTHONPATH']=os.pathsep.join((str(subdir),str(root),env.get('PYTHONPATH','')))
            p=subprocess.run([sys.executable,'-m','pytest','-q',*[str(x)for x in files]],cwd=root,env=env)
            if p.returncode:return p.returncode
    p=subprocess.run([sys.executable,'-m','pytest','-q','qos100k/oslayer/test_runtime.py','qos100k/hypergraph/test_engine.py','qos100k/hypergraph/test_observables.py','qos100k/stream10m/test_service.py'],cwd=root)
    return p.returncode
if __name__=='__main__':raise SystemExit(main())

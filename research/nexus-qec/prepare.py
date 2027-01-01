"""Create an isolated R6 run from staged sources and two hash-pinned data bundles."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import zipfile

HERE = Path(__file__).resolve().parent


def check(archive, expected):
    with archive.open('rb') as src:
        if hashlib.file_digest(src, 'sha256').hexdigest() != expected:
            raise ValueError(f'wrong archive digest for {archive.name}')


def prepare(destination, r5, r6):
    pins = json.loads((HERE / 'archives.json').read_text())
    check(r5, pins['AXIOM-NEXUS-QOS-QEC-R5.zip'])
    check(r6, pins['AXIOM-NEXUS-QOS-QEC-R6.tar.gz'])
    if destination.resolve().is_relative_to(HERE):
        raise ValueError('choose a new run directory outside the source tree')
    destination.mkdir(parents=True, exist_ok=False)
    for name, expected in json.loads((HERE / 'sources.json').read_text()).items():
        if name.startswith('qos-nexus-qec'):
            if '..' in Path(name).parts:
                raise ValueError('invalid source path')
            check(HERE / name, expected)
            out = destination / name
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(HERE / name, out)
    # Copy only the pinned mathematical inputs. No binaries, checkpoints or executable files.
    with zipfile.ZipFile(r5) as z:
        prefix = 'AXIOM-NEXUS-QOS-QEC-R5/qos-nexus-qec-r5/'
        for name in z.namelist():
            if not name.startswith(prefix):
                continue
            path = Path(name[len(prefix):])
            if path.is_absolute() or '..' in path.parts:
                raise ValueError('invalid member name')
            if ((path.parent == Path('composition/optimized') and path.suffix in ('.json', '.txt'))
                or (path.parent == Path('certificate') and path.name.startswith('optimized-graph-')
                    and path.suffix == '.json')):
                out = destination / 'qos-nexus-qec-r5' / path
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(z.read(name))
    with tarfile.open(r6, 'r:gz') as tar:
        for basis in 'xz':
            name = f'qos-nexus-qec-r6/certificate/optimized-graph-{basis}51.json'
            member = tar.getmember(name)
            if not member.isfile():
                raise ValueError('expected graph data')
            (destination / name).write_bytes(tar.extractfile(member).read())
    print('Prepared a new run at', destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('destination', 'r5', 'r6'):
        parser.add_argument(name, type=Path)
    prepare(**vars(parser.parse_args()))

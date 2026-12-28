"""Lossless checkpoint for the guided blind full-batch NumPy Adam trainer.

The dataset and initialization are regenerated deterministically; the seal
pins their exact byte order, runtime and source. No pickle or arbitrary code.
"""
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import platform
import struct
import sys
import zipfile

import numpy as np
from threadpoolctl import threadpool_info

from ..checkpoint_io import atomic_bytes

MAGIC = b"AXLOOP-GUIDED\x01"
SHAPES = ((32,16),(32,),(32,),(),(24,32),(24,))
KEYS = {f"{kind}{i}" for kind in ("p","m","v") for i in range(len(SHAPES))} | {"metadata"}
MAX_BYTES = 2*1024*1024


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",",":"), allow_nan=False).encode()


def array_digest(arrays):
    h = sha256()
    for array in arrays:
        a = np.asarray(array)
        shape = canonical([a.dtype.str, list(a.shape)])
        h.update(struct.pack("<Q", len(shape))); h.update(shape)
        h.update(a.tobytes(order="C"))
    return h.hexdigest()


def identity(seed, n_traj, max_depth, steps, dataset, params):
    here = Path(__file__).resolve().parent
    paths = [here/"guided_blind.py", here/"guided_checkpoint.py", here.parent/"research"/"verify.py",
             here.parent/"checkpoint_io.py"]
    return {"version":1,"seed":seed,"n_traj":n_traj,"max_depth":max_depth,"steps":steps,
            "data_sha256":array_digest(dataset),"data_shapes":[list(a.shape) for a in dataset],
            "initial_model_sha256":array_digest(params), "optimizer":"full-batch Adam 0.025/0.9/0.999",
            "runtime":{"python":list(sys.version_info[:3]), "numpy":np.__version__,
                       "machine":platform.machine(),"blas":threadpool_info(),
                       "numpy_config":np.show_config(mode="dicts")},
            "code":{str(p.relative_to(here.parent)):sha256(p.read_bytes()).hexdigest() for p in paths}}


def save(path, ident, step, params, moments, variances):
    meta = canonical({"identity":ident,"step":step})
    fields = {"metadata":np.frombuffer(meta,dtype=np.uint8)}
    for kind, group in zip(("p","m","v"),(params,moments,variances),strict=True):
        fields.update({f"{kind}{i}":np.asarray(a) for i,a in enumerate(group)})
    buffer = io.BytesIO()
    np.savez(buffer, **fields)
    data = buffer.getvalue()
    if len(data)>MAX_BYTES:
        raise ValueError("guided checkpoint exceeds size limit")
    atomic_bytes(path, MAGIC+struct.pack("<Q",len(data))+sha256(data).digest()+data)


def load(path):
    with Path(path).open("rb") as f:
        header = f.read(len(MAGIC)+40)
        if len(header)!=len(MAGIC)+40 or not header.startswith(MAGIC):
            raise ValueError("guided checkpoint header mismatch")
        (size,) = struct.unpack("<Q",header[len(MAGIC):len(MAGIC)+8])
        if size>MAX_BYTES or os.fstat(f.fileno()).st_size!=len(header)+size:
            raise ValueError("guided checkpoint length mismatch")
        payload=f.read(size)
        if sha256(payload).digest()!=header[-32:]:
            raise ValueError("guided checkpoint checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        members=archive.infolist()
        if (len(members)!=len(KEYS) or {m.filename for m in members}!={k+".npy" for k in KEYS}
            or sum(m.file_size for m in members)>MAX_BYTES):
            raise ValueError("guided checkpoint archive schema mismatch")
    with np.load(io.BytesIO(payload), allow_pickle=False) as data:
        if data["metadata"].dtype != np.uint8 or data["metadata"].ndim!=1:
            raise ValueError("guided checkpoint metadata mismatch")
        metadata=json.loads(data["metadata"].tobytes())
        if set(metadata)!={"identity","step"}:
            raise ValueError("guided checkpoint metadata schema mismatch")
        groups=[]
        for kind in ("p","m","v"):
            group=[]
            for i, shape in enumerate(SHAPES):
                a=data[f"{kind}{i}"]
                if a.shape!=shape or a.dtype!=np.float64 or not np.isfinite(a).all() or (kind=="v" and (a<0).any()):
                    raise ValueError("guided checkpoint optimizer/model array mismatch")
                group.append(a)
            groups.append(group)
    return metadata, groups


def restore(path, ident, initial):
    meta, groups=load(path)
    step=meta["step"]
    if canonical(meta["identity"])!=canonical(ident) or type(step) is not int or not 0<=step<=ident["steps"]:
        raise ValueError("guided checkpoint identity/cursor mismatch")
    if step==0 and (array_digest(groups[0])!=array_digest(initial) or any(np.any(a) for g in groups[1:] for a in g)):
        raise ValueError("guided checkpoint initial optimizer/model mismatch")
    return step, *groups

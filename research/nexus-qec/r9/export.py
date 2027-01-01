"""Portable circuit binaries, exact R8 compact replay, and ideal QPY export."""
from __future__ import annotations

import argparse
import hashlib
import json
import lzma
import os
from pathlib import Path
import tempfile
import subprocess
import sys

import stim
from qiskit import QuantumCircuit,qasm3,qpy
from hardware import HERE, native, physical, require

BIN=HERE/"binaries"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def qiskit_circuit(src):
    lowered,counts=physical(src)
    active=sorted(src.get_final_qubit_coordinates())
    label={q:i for i,q in enumerate(active)}
    qc=QuantumCircuit(len(active),src.num_measurements)
    k=0
    for op in lowered:
        name=op.name
        if name in {"QUBIT_COORDS","DETECTOR","OBSERVABLE_INCLUDE","SHIFT_COORDS"}:
            continue
        if name=="TICK":
            qc.barrier()
            continue
        ids=[label[t.value] for t in op.targets_copy()]
        if name=="CX":
            for u,v in zip(ids[::2],ids[1::2],strict=True):qc.cx(u,v)
        elif name=="H":qc.h(ids)
        elif name=="R":qc.reset(ids)
        elif name=="M":
            for q in ids:
                qc.measure(q,k);k+=1
        else:raise ValueError(name)
    require(k==src.num_measurements,"measurement order")
    qc.metadata=dict(stim_labels=active,measurement_order="identical to source Stim record order",
                     circuit_scope="ideal lowered circuit; no noise channel or pulse calibration")
    return qc,counts


def write_qpy(qc,path):
    with path.open("wb") as f:qpy.dump(qc,f)
    with path.open("rb") as f:restored,=qpy.load(f)
    require(restored==qc,"QPY binary roundtrip")
    return digest(path)


def flattened_hash(c):
    """Stream canonical flattened Stim text through a FIFO, no 3GB temp file."""
    with tempfile.TemporaryDirectory() as d:
        fifo=Path(d)/"stream"
        os.mkfifo(fifo)
        # Stim's C++ file writer can hold the GIL, so the hash reader must
        # be a separate process, not a Python thread.
        flat=c.flattened()
        script="""import hashlib,sys
h=hashlib.sha256();last=b''
with open(sys.argv[1],'rb') as f:
    for part in iter(lambda:f.read(1<<20),b''):
        if last:h.update(last)
        h.update(part[:-1]);last=part[-1:]
if last!=bytes([10]):raise ValueError('Stim canonical newline')
print(h.hexdigest())
"""
        reader=subprocess.Popen([sys.executable,"-c",script,str(fifo)],stdout=subprocess.PIPE,text=True)
        try:
            flat.to_file(fifo)
            stdout,_=reader.communicate(timeout=180)
            require(reader.returncode==0 and len(stdout.strip())==64,"flattened hash reader")
            return stdout.strip()
        finally:
            if reader.poll() is None:reader.kill();reader.wait()


def verify_large(basis,full=True):
    path=BIN/f"{basis}251.stim.xz"
    raw=lzma.decompress(path.read_bytes())
    c=stim.Circuit(raw.decode())
    require(str(c).encode()==raw,"noncanonical compressed Stim")
    a=json.loads((HERE.parent/"r8/evidence"/f"{basis}251.json").read_text())
    require(len(c.get_final_qubit_coordinates())==a["physical_qubits"] and c.num_observables==1,
            "artifact geometry")
    # Full streamed flattened identity reproduces the exact original R8 circuit hash.
    if full:
        h=flattened_hash(c)
        require(h==a["circuit_sha256"],"R8 frozen flattened hash mismatch")
    else:h=a["circuit_sha256"]
    return dict(basis=basis,distance=251,file=path.name,file_sha256=digest(path),
                compact_sha256=hashlib.sha256(raw).hexdigest(),
                r8_flattened_circuit_sha256=h,full_flattened_hash_checked=full,
                physical_qubits=a["physical_qubits"],measurements=c.num_measurements,detectors=c.num_detectors,
                format="LZMA/XZ-compressed compact Stim circuit, not provider pulse code")


def export_small():
    rows=[]
    for d in (3,5,7):
        for b in "xz":
            src=native(b,d)
            name=f"{b}{d}"
            sp=BIN/(name+".stim")
            sp.write_text(str(src)+"\n")
            require(stim.Circuit.from_file(sp)==src,"Stim roundtrip")
            qc,counts=qiskit_circuit(src)
            qp=BIN/(name+".qpy")
            sha=write_qpy(qc,qp)
            if d==3:
                (BIN/(name+".qasm")).write_text(qasm3.dumps(qc))
            rows.append(dict(basis=b,distance=d,physical_qubits=qc.num_qubits,
                             measurements=src.num_measurements,stim_file_sha256=digest(sp),
                             qpy_file_sha256=sha,operations=dict(qc.count_ops()),lowered=counts))
    return rows


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--large",choices=["x","z"])
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    res=verify_large(a.large) if a.large else export_small()
    a.out.write_text(json.dumps(res,indent=2)+"\n")
    print(json.dumps(res,indent=2))

"""NEG is a real signed-permutation operation, including active guard scopes."""
import json
import pathlib
import shutil
import struct
import subprocess
import numpy as np

def test_neg_literal_native_and_official(tmp_path):
    try:import kickmix as km
    except ImportError:
        import pytest
        pytest.skip("official Kickmix unavailable")
    compiler=shutil.which("g++")
    if compiler is None:
        import pytest
        pytest.skip("g++ unavailable")
    source=pathlib.Path(__file__).resolve().parents[1]/"scripts/native/axiom_r45_native_kmb_replay.cpp"
    binary=tmp_path/"replay"
    subprocess.run([compiler,"-O2","-std=c++17",str(source),"-o",str(binary)],check=True)
    circuit=km.Circuit("""X q0
X q0
NEG
NEG if b0
PUSH_CONDITION if b0
PUSH_CONDITION if b1
NEG
POP_CONDITION
POP_CONDITION
""")
    kmb=tmp_path/"neg.kmb";circuit.to_file(kmb,format="kmb")
    a,b=0xaaaaaaaaaaaaaaaa,0xcccccccccccccccc
    expected=0xffffffffffffffff^a^(a&b)
    inp=tmp_path/"input.bin";inp.write_bytes(struct.pack("<QQQQ",0,a,b,expected))
    got=json.loads(subprocess.check_output([str(binary),str(kmb),str(inp)]))
    assert got["restoration_errors"]==got["phase_errors"]==0
    assert got["phase_bits"]==expected
    sim=km.Simulator(batch_size=64,seed=1)
    sim.use_same_registers_as(circuit)
    bits=np.array([[(v>>i)&1 for i in range(64)] for v in (a,b)],dtype=bool)
    sim.write_across_shots(km.array([km.b(0),km.b(1)]),bits)
    sim.do(circuit)
    phase=sim.read_phase_flipped_across_shots()
    assert sum(int(x)<<i for i,x in enumerate(phase))==expected

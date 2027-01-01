"""Actual independent error draws and hierarchical CSS memory across 100k logical blocks; ideal recovery."""
import numpy as np
from pathlib import Path
import json,time,hashlib
from validate_qec import css_decoder

def lut():
    return np.array([css_decoder([(i>>(2*j))&3 for j in range(7)]) for i in range(4**7)],np.uint8)
def reduce_level(a,table):
    keys=np.zeros(a.shape[:-1],dtype=np.uint16)
    for j in range(7):
        keys |= a[...,j].astype(np.uint16)<<(2*j)
    return table[keys]
def run(pnum,pden,seed,blocks=100000):
    rng=np.random.default_rng(seed); table=lut()
    # unconditionally draws all individual physical Pauli errors with 1-bit X/Z encodings.
    # integer uniform avoids float approximation to p and X/Y/Z equiprobability.
    errors=rng.integers(0,pden*3,size=(blocks,7,7),dtype=np.uint16)
    pauli=np.where(errors < pnum*3, errors%3+1, 0).astype(np.uint8)
    l1=reduce_level(pauli,table)
    l2=reduce_level(l1,table)
    return {"physical_model_probability":f"{pnum}/{pden}","seed":seed,"logical_blocks":blocks,
      "physical_draws":blocks*49,"physical_nonzero":int(np.count_nonzero(pauli)),
      "level1_nonzero":int(np.count_nonzero(l1)),"level2_nonzero":int(np.count_nonzero(l2)),
      "level2_pauli_counts":[int(np.sum(l2==i)) for i in range(4)],
      "pauli_digest":hashlib.sha256(pauli.tobytes()).hexdigest(),"logical_digest":hashlib.sha256(l2.tobytes()).hexdigest()}
if __name__=="__main__":
    start=time.monotonic()
    rows=[run(1,1000,81200+j) for j in range(12)] + [run(1,20,84100+j) for j in range(3)]
    result={"scope":"Ideal recovery only, independent single-time-step data depolarizing noise. 100k logical CSS level2 blocks per run, actual 4.9M physical data errors sampled each; no physical gates or hardware. Sample outcomes not a statistical joint-100k guarantee.","rows":rows,"elapsed_seconds":time.monotonic()-start}
    Path(__file__).with_name("fullwidth_receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    for p in ["1/1000","1/20"]:
        a=[x for x in rows if x["physical_model_probability"]==p]
        print(p, "runs",len(a),"physical draws",sum(x["physical_draws"] for x in a),"physical failures",sum(x["physical_nonzero"] for x in a),"inner failures",sum(x["level1_nonzero"] for x in a),"outer failures",sum(x["level2_nonzero"] for x in a))

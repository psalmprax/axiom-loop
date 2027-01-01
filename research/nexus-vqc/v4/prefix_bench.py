"""Cross-alphabet exact prefix dispatch comparison, same tape and strong reference."""
import json,time,statistics,hashlib
from pathlib import Path
import numpy as np
from portfolio import make,independent

def run():
    rows=[]
    for k in (2,8,32,128,256):
        c=make(k);tape=np.random.default_rng(20270101+k).bit_generator.random_raw(250000)
        ref=independent(c,tape)
        arms={'native_binary':lambda:c.decode_tape(tape,np.random.default_rng(42),method='binary'),
              'native_prefix':lambda:c.decode_tape(tape,np.random.default_rng(42),method='prefix'),
              'native_default':lambda:c.decode_tape(tape,np.random.default_rng(42)),
              'numpy_reference':lambda:independent(c,tape),
              'numpy_compare':lambda:c.decode_tape(tape,np.random.default_rng(42),native=False,method='compare')}
        times={a:[] for a in arms};order=list(arms)
        for f in arms.values():assert np.array_equal(f(),ref)
        for i in range(13):
            for a in order[i%len(order):]+order[:i%len(order)]:
                t=time.perf_counter_ns();out=arms[a]();times[a].append(time.perf_counter_ns()-t)
                assert np.array_equal(out,ref)
        med={a:statistics.median(v)/1e6 for a,v in times.items()}
        rows.append(dict(alphabet=k,words=len(tape),ms=med,prefix_vs_binary=med['native_binary']/med['native_prefix'],
            default_vs_best_numpy=min(med['numpy_reference'],med['numpy_compare'])/med['native_default'],
            same_tape_sha256=hashlib.sha256(ref.tobytes()).hexdigest()))
        print(rows[-1],flush=True)
    return rows
if __name__=='__main__':
    rows=run();(Path(__file__).parent/'evidence'/'prefix.json').write_text(json.dumps(rows,indent=2)+'\n')

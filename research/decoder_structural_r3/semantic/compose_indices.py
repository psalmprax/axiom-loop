from pathlib import Path
import numpy as np,sys,json
P=Path(__file__).parent
for tag in sys.argv[1:]:
 a=np.fromfile(P/f'{tag}-remove.bin',dtype='<u4').astype(np.int64)
 b=np.fromfile(P/f'{tag}-fixed-remove.bin',dtype='<u4').astype(np.int64)
 meta=json.loads((P/f'{tag}-build.json').read_text())
 assert len(a)>0 and len(b)>0 and np.all(a[1:]>a[:-1]) and np.all(b[1:]>b[:-1]) and b[-1]<meta['candidate_instructions']
 # Original deletion position in the retained stream; ties represent adjacent removals.
 cut=a-np.arange(len(a));assert np.all(cut[1:]>=cut[:-1])
 bm=b+np.searchsorted(cut,b,side='right')
 assert bm[-1]<meta['old_instructions'] and not np.intersect1d(a,bm).size
 # Independent inverse map verifies exact rank/select identity.
 assert np.array_equal(bm-np.searchsorted(a,bm,side='left'),b)
 out=np.sort(np.concatenate([a,bm])).astype('<u4')
 assert len(out)==len(a)+len(b)
 out.tofile(P/f'{tag}-all-remove.bin')
 print(tag,len(a),len(b),len(out),flush=True)

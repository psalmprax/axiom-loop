"""Equivalent sparse Monte Carlo of level-1 decoded ideal CSS block channels.

Each trial represents 490M independent level-1 block channels to form 10M level-3
logical blocks, but samples only the nonidentity outputs. It never simulates
3.43 billion physical Pauli draws directly. Probabilities are exact fractions
for analysis and converted to float64 only for Monte Carlo sampling.
"""
from pathlib import Path
from fractions import Fraction
import numpy as np
import hashlib,json,time
from validate_qec import css_census,step,css_decoder
from fullwidth_css import lut

N=10_000_000

def sparse_reduce(pos,pauli,table):
    if not len(pos):return pos,pauli
    groups=pos//7; shifts=2*(pos%7)
    is_first=np.r_[True,groups[1:]!=groups[:-1]]
    starts=np.flatnonzero(is_first)
    keys=np.bitwise_or.reduceat((pauli.astype(np.uint16)<<shifts).astype(np.uint16),starts)
    logical=table[keys]; ids=groups[starts]
    keep=logical!=0
    return ids[keep],logical[keep]

def trial(p,seed,n=N):
    probs=step((1-p,p/3,p/3,p/3),css_census())
    q=1-probs[0]
    rng=np.random.default_rng(seed)
    represented=n*49
    errors=int(rng.binomial(represented,float(q)))
    # Given total faulty channels, their uniformly sampled distinct indices
    # are distributed as the conditional independent Bernoulli model.
    pos=np.sort(rng.choice(represented,size=errors,replace=False,shuffle=False))
    pauli=rng.choice(np.array([1,2,3],np.uint8),size=errors,p=[float(z/q) for z in probs[1:]])
    digest=hashlib.sha256(pos.tobytes()+pauli.tobytes()).hexdigest()
    table=lut()
    p2,e2=sparse_reduce(pos,pauli,table)
    p3,e3=sparse_reduce(p2,e2,table)
    assert np.all(p3<n)
    return dict(logical_blocks=n,physical_probability=str(p),seed=seed,
         independent_level1_channels_represented=represented,physical_data_qubits_represented=n*343,
         raw_physical_draws=0,actual_sampled_nonidentity_level1_channels=errors,level2_nonidentity=len(e2),
         level3_nonidentity=len(e3),level3_pauli_counts=[int(np.count_nonzero(e3==j)) for j in (1,2,3)],
         sparse_input_hash=digest,output_hash=hashlib.sha256(p3.tobytes()+e3.tobytes()).hexdigest())

if __name__=='__main__':
    start=time.monotonic()
    rows=[trial(Fraction(1,1000),153100+j) for j in range(12)]
    rows += [trial(Fraction(1,20),153200+j,n=100_000) for j in range(3)]
    result={'scope':'Compressed equivalent Monte Carlo of independent level1 decoded CSS channels (float64 sampling from exact probabilities), then actual sparse hierarchical error decoding. No raw physical draws and no claim to full circuit-level noise. Adverse 5% rows run 100k logical blocks each.', 'rows':rows,'elapsed_seconds':time.monotonic()-start}
    Path(__file__).with_name('fullwidth_10m_compressed_receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    for p in ['1/1000','1/20']:
        x=[r for r in rows if r['physical_probability']==p]
        print(p,'runs',len(x),'represented L1 channels',sum(r['independent_level1_channels_represented'] for r in x),'actual nonidentity samples',sum(r['actual_sampled_nonidentity_level1_channels'] for r in x),'L2 failures',sum(r['level2_nonidentity'] for r in x),'L3 failures',sum(r['level3_nonidentity'] for r in x))

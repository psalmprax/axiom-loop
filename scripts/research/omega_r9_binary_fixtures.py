"""Extract authentic scalar bilinear coefficient matrices from DQI models."""
import argparse, json, struct
from pathlib import Path
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument('models');p.add_argument('out');a=p.parse_args()
    models=json.load(open(a.models))
    for n in (12,24):
        matrices=[r['model']['tensor'] for r in models if r['model']['degree']==n]
        packed=[sum((x&1)<<j for j,x in enumerate(row)) for T in matrices for row in T]
        Path(f'{a.out}-{n}.bin').write_bytes(struct.pack(f'<{2+len(packed)}I',len(matrices),n,*packed))

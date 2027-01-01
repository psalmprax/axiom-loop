"""Compile actual NEXUS-Q sources to native, immutable pilot program presets."""
import argparse
from pathlib import Path
from axiom_loop.nexusq.language import compile_source
OPS=['H','X','Y','Z','S','SDG','T','TDG','CX','CZ','SWAP','CCX','CCZ']
ROOT=Path(__file__).resolve().parents[1]

def generate(path):
    rows=['/* Generated from NEXUS-Q by the hosted validated parser; do not edit. */']
    for stem,kind,shots,seed in [('stream_10m',1,250000,42),('entangle',0,8192,7),('phase',0,8192,19)]:
        p=compile_source((ROOT/'examples'/f'{stem}.nq').read_text());gates=','.join('{'+','.join(map(str,[OPS.index(g[0])+1,*g[1:],*([0]*(3-len(g[1:])))]))+'}' for g in p.gates)
        if len(p.gates)>64 or (p.copies is not None and p.copies!=shots):raise ValueError('native ABI budget')
        rows.append(f'static const NxJob preset_{stem}={{.abi=NX_ABI,.kind={kind},.width={p.width},.ngates={len(p.gates)},.target={shots},.seed={seed},.rng={seed},.hash=UINT64_C(14695981039346656037),.gates={{{gates}}}}};')
        rows.append(f'static const char digest_{stem}[]="{p.digest}";')
    path.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);generate(p.parse_args().output)

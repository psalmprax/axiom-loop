"""Proof-carrying phase geometry portfolio CLI, exact Z8 phase plus linear map."""
import argparse,json
from pathlib import Path
from joint_chart import metrics,verify
from phase_bank import optimize_selective,optimize_bank
from atom_walk import optimize_atoms
from phase_float import optimize_float

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--bank',action='store_true',help='also try simultaneous bank (more compile work)');p.add_argument('--depth-first',action='store_true',help='favor logical depth among strictly nonregressing candidates');a=p.parse_args();d=json.loads(a.input.read_text());n=d['n'];g=d['gates'];off=d.get('global_phase',0)
 if type(n)!=int or not 1<=n<=128 or type(off)!=int or not 0<=off<8 or len(g)>20000:raise ValueError('input bound')
 widths={'CX':2,'SWAP':2,'P8':1,'CZ':2,'CCZ':3}
 for q in g:
  if not isinstance(q,list) or not q or q[0] not in widths:raise ValueError('gate alphabet')
  op=q[0];w=widths[op];v=q[1:1+w]
  if len(q)!=1+w+(op=='P8') or len(set(v))!=len(v) or any(type(i)!=int or not 0<=i<n for i in v):raise ValueError('wire bounds')
  if op=='P8' and (type(q[-1])!=int or not 0<=q[-1]<8):raise ValueError('phase bounds')
 g=[tuple(q) for q in g];best=g;bm=metrics(n,g);m0=bm;kind='source';attempts=[];key=('depth','entanglers','t','native') if a.depth_first else ('entanglers','t','native','depth')
 def admit(name,c,r):
  nonlocal best,bm,kind
  m=metrics(n,c);verify(n,g,c);eligible=all(m[z]<=m0[z] for z in ('cx','native','entanglers','depth','t'));attempts.append({'method':name,'metrics':m,'eligible':eligible,'trace':r['trace']})
  if eligible and tuple(m[z] for z in key)<tuple(bm[z] for z in key):best,bm,kind=c,m,name
 c,r=optimize_selective(n,g);admit('selective',c,r)
 if n<=7:c,r=optimize_atoms(n,g);admit('atom_walk',c,r)
 if a.bank:c,r=optimize_bank(n,g,search=8);admit('simultaneous_bank',c,r)
 c,r=optimize_float(n,g);admit('phase_float',c,r)
 if best!=g and n<=64:c,r=optimize_float(n,best);admit(kind+'+phase_float',c,r)
 a.output.write_text(json.dumps({'n':n,'global_phase':off,'selected_gates':best,'method':kind,'baseline':m0,'selected':bm,'certificate':verify(n,g,best),'attempts':attempts},indent=2)+'\n')
if __name__=='__main__':main()

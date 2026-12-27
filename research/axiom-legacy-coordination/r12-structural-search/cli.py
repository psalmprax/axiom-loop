"""R12 JSON entrypoint; bounded proof failures emit no selected circuit."""
import argparse,json
from pathlib import Path
from structural_search import compile_structural
from parity_portfolio import compile_portfolio
from axiom_loop.quantum import symbolic_reversible_designer as r6

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args();d=json.loads(a.input.read_text())
 try:
  if set(d)-{'n','circuit','incumbent'} or not {'n','circuit'}<=set(d):raise ValueError('input schema')
  b=d.get('incumbent');n=d['n'];g=d['circuit']
  if b is None:
   prior=compile_portfolio(n,g)
   if prior['status']=='BOUNDED_STOP':r=prior
   else:r=compile_structural(n,g,prior['selected'])
  else:r=compile_structural(n,g,b)
 except r6.SymbolicLimit as e:r={'status':'BOUNDED_STOP','reason':str(e)}
 except ValueError as e:
  if any(k in str(e) for k in ('budget','term cap','work cap','gate cap')):r={'status':'BOUNDED_STOP','reason':str(e)}
  else:raise
 a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(r['status']);return 2 if r['status']=='BOUNDED_STOP' else 0
if __name__=='__main__':raise SystemExit(main())

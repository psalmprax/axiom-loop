"""Select verified chart windows without regressing measured scoped depth.
Uses independent native overlay depth screen. Always re-splice and recheck
the final whole binary. Search is bounded and does not prove global optimum.
"""
from pathlib import Path
import tempfile,subprocess,argparse,json

def select(source,proof,tool,bound,*,budget=64):
    wins=sorted(proof['wins'],key=lambda x:x['start']);calls=0;trials=[]
    with tempfile.TemporaryDirectory()as d:
        path=Path(d)/'overlay.tsv'
        def depth(rows,omit=None):
            nonlocal calls
            path.write_text(''.join(f"W {x['start']} {x['end']}\n"+''.join(' '.join(map(str,g))+'\n'for g in x['ops'])for x in rows))
            args=[str(tool),str(source),str(path)]+([str(i)for i in omit]if omit else [])
            v=subprocess.check_output(args,text=True).split();calls+=1
            q,n,s=map(int,v)
            trials.append(dict(depth=q,windows=n,saving=s,omit=omit))
            return q,n,s
        full=depth(wins);assert len(wins)==full[1]
        if full[0]<=bound:return proof,dict(full_depth=full[0],selected_depth=full[0],trials=trials)
        # Find a removable contiguous chunk restoring bound. Then bisect the
        # rejected segment, restoring either half whenever actual depth allows.
        # If both halves incompatible, retain the more valuable feasible half.
        lo,hi=0,len(wins);best=[]
        while calls+2<=budget and hi-lo>1:
            mid=(lo+hi)//2
            left=depth(wins,(lo,mid));right=depth(wins,(mid,hi))
            good=[(v,l,h)for v,l,h in [(left,lo,mid),(right,mid,hi)]if v[0]<=bound]
            if not good:break
            v,lo,hi=max(good,key=lambda t:t[0][2]);best=wins[:lo]+wins[hi:]
        if not best:
            # Guaranteed fallback: use one depth-admissible subset, or retain
            # original if neither is admissible. Test whole binary again.
            mid=len(wins)//2
            options=[(depth(wins[:mid]),wins[:mid]),(depth(wins[mid:]),wins[mid:])]
            good=[x for x in options if x[0][0]<=bound]
            best=max(good,key=lambda x:x[0][2])[1]if good else []
        end=depth(best)
        if end[0]>bound:raise AssertionError('selection depth')
        data={**proof,'wins':best,'saved_ops':sum(x['old_ops']-len(x['ops'])for x in best),'saved_t':sum(x['old_cost']-x['ccx']for x in best)}
        return data,dict(full_depth=full[0],selected_depth=end[0],selected_windows=end[1],trials=trials)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('source','proof','overlay','output','receipt'):p.add_argument(x,type=Path)
    p.add_argument('--bound',required=True,type=int);a=p.parse_args()
    d,r=select(a.source,json.loads(a.proof.read_text()),a.overlay,a.bound)
    a.output.write_text(json.dumps(d,separators=(',',':'))+'\n');a.receipt.write_text(json.dumps(r,indent=2)+'\n');print(r)

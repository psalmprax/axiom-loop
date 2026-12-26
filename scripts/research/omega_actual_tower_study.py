"""Reproduce actual source tensor identification + tower replacement.
Requires the pinned R7 exact extraction/synthesis helpers from benchmark workspace.
"""
import argparse,json,sys,time,collections
from pathlib import Path
from axiom_gtc.omega_actual_tower import recover_terms
from scientia_x.omega_field_isotopy import discover
from apedp_dyn.omega_field_isotopy_certificate import verify,verify_terms
def run(root,output,limit=0):
    sys.path.insert(0,str(root/'r7'))
    from dqi_region_anf import extract
    from affine_bilinear import identify,semantic
    from bilinear_frame import synth
    r=json.loads((root/'r7'/'dqi-region-anf.json').read_text())['regions'];rows=[];isotopies=[];fails=collections.Counter();t=time.monotonic()
    for a,b,_,g in extract(root/'r2'/'dqi-optimized.kmb',[(x['start'],x['end']) for x in r]):
        try:z=identify(g)
        except OverflowError:continue
        if z is None:continue
        m,old,tail,qs,v=z
        try:c=discover(m['tensor']);s=verify(m['tensor'],c);tr=recover_terms(c);pr=verify_terms(m['tensor'],tr)
        except ValueError as e:fails[str(e)]+=1;continue
        # Independently compare actual arbitrary block inputs, including affine tail.
        candidate=synth(tr,m,4813,lookahead=4,policy='greedy')+tail
        if semantic(candidate,qs)!=v:raise ValueError('whole block ANF differs')
        row={'start':a,'end':b,'degree':m['degree'],'source_ops':len(g),'candidate_ops':len(candidate),'source_costed':len(old),'candidate_costed':sum(o==49 for o,_ in candidate),'certificate':s,'tensor_proof':pr}
        # Only preserve an exact and strictly smaller (gate-count) replacement.
        if len(candidate)<len(g) and row['candidate_costed']<=row['source_costed']:row['replacement']=candidate
        rows.append(row)
        isotopies.append({'start':a,'end':b,'source_rank':len(old),'proof':s,'certificate':c})
        if len(rows)%20==0:print('verified',len(rows),'ops wins',sum('replacement'in x for x in rows),flush=True)
        if limit and len(rows)>=limit:break
    z={'status':'EXACT_ACTUAL_BLOCK_TOWER_TRANSFER_NOT_WIDTH_REDUCTION','rows':rows,'failures':dict(fails),'elapsed_s':time.monotonic()-t}
    output.write_text(json.dumps(z,separators=(',',':'))+'\n')
    output.with_name('isotopy.json').write_text(json.dumps({'rows':isotopies,'failures':dict(fails)},separators=(',',':'))+'\n')
    print('degree counts',collections.Counter(x['degree'] for x in rows),'strict ops wins',sum('replacement' in x for x in rows),'savings',sum(x['source_ops']-x['candidate_ops'] for x in rows if 'replacement' in x),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('root',type=Path);a.add_argument('output',type=Path);a.add_argument('--limit',type=int,default=0);x=a.parse_args();run(x.root.resolve(),x.output,x.limit)

"""Summarize conservative R50 interval certificates. No width is inferred."""
from pathlib import Path
import argparse,json,bisect

def intervals(values):
    out=[]
    for a,b in sorted(values):
        if a>=b:continue
        if out and a<=out[-1][1]:out[-1]=(out[-1][0],max(out[-1][1],b))
        else:out.append((a,b))
    return out

def coverage(gaps,spans):
    spans=intervals(spans);j=0;covered=full=0
    for a,b in gaps:
        while j<len(spans) and spans[j][1]<=a:j+=1
        k=j;here=0
        while k<len(spans) and spans[k][0]<b:
            x,y=spans[k];here+=max(0,min(b,y)-max(a,x));k+=1
        covered+=here;full+=here==b-a
    return {'positions':covered,'complete_gaps':full}

def main():
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);args=p.parse_args();d=args.folder
    gaps=[tuple(map(int,l.split())) for l in (d/'r50-zero-gaps.tsv').read_text().splitlines()]
    prefixes=[tuple(map(int,l.split()[:3])) for l in (d/'r50-prefixes.tsv').read_text().splitlines()]
    modes={}
    for l in (d/'r50-prefix-relations.tsv').read_text().splitlines():
        pos,q,mode,*_=l.split();modes[int(pos),int(q)]=mode
    assert len(modes)==len(prefixes)==5931
    counted={m:sum(x==m for x in modes.values()) for m in set(modes.values())}
    result={'gaps':len(gaps),'gap_positions':sum(b-a for a,b in gaps),'prefixes':len(prefixes),'formula_status':counted,
            'all_candidates':coverage(gaps,[(a,b) for q,a,b in prefixes])}
    for name,accepted in [('affine',{'LINEAR','AFFINE','ZERO'}),('affine_or_product',{'LINEAR','AFFINE','ZERO','PRODUCT'})]:
        result[name]=coverage(gaps,[(a,b) for q,a,b in prefixes if modes[b,q] in accepted])
    duplicate_log=d/'r50-retain2.log'
    if duplicate_log.exists():
        ends=[b for a,b in gaps];pairs=[tuple(map(int,l.split()[1:])) for l in duplicate_log.read_text().splitlines() if l.startswith('DUP ')]
        hit=0
        for a,b,*_ in pairs:
            j=bisect.bisect_right(ends,a)
            hit+=j<len(gaps) and gaps[j][0]<=b
        result['retention_hopping']={'pairs':len(pairs),'overlap_zero_free_cut':hit,'no_overlap':len(pairs)-hit}
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()

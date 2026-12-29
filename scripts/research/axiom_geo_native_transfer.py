"""Original simulator, matched learned atlas vs hidden construction and
fresh fixed policy on the same held-out functions and dirty output panel."""
import json,random,argparse
from pathlib import Path
from axiom_geo_native_validation import check,fromdict
def main(inp,out):
    r=json.loads(Path(inp).read_text());rows=[]
    for i,x in enumerate(r['rows']):
        # Same seed gives same dirty inputs and measurement seed across arms.
        rows.append({k:check(fromdict(x['certificate' if k=='candidate' else k+'_certificate']),x['target'],random.Random(530825+i))for k in ('candidate','hidden','fixed')})
    d=dict(rows=rows,channels=3*len(rows),shots=sum(t['shots']for x in rows for t in x.values()),candidate_sum=sum(x['candidate']['actual_active_per_shot']for x in rows),hidden_sum=sum(x['hidden']['actual_active_per_shot']for x in rows),fixed_sum=sum(x['fixed']['actual_active_per_shot']for x in rows))
    Path(out).write_text(json.dumps(d,indent=2)+'\n');print({k:v for k,v in d.items()if k!='rows'})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args();main(a.input,a.output)

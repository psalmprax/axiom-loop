"""Screen branch packet carries on pinned actual R4 source frames."""
import json,sys,collections,time
from pathlib import Path
from axiom_gtc.omega_chart_packets import compile_packets
from axiom_gtc.omega_triple_pivot import advance_three
from axiom_gtc.omega_chart_compiler import compile_chart,cost,Unsupported
from axiom_gtc.omega_quadratic_decoder import synthesize_decoder
from apedp_dyn.omega_packet_certificate import verify_packets
from apedp_dyn.omega_chart_certificate import check_affine_entry,verify_decoder
sys.path.insert(0,'r25')
from compile_checkpoints import op_counts,window
def main():
    root=Path('../omega-r4/local');out=Path('../omega-r6/local')
    frames=[]
    for f in root.glob('chart-frame-*.json'):
        z=json.loads(f.read_text());frames.append((z['record']['start'],f,z))
    old=0;off=[0]*5;rows=[];fails=collections.Counter();t=time.monotonic()
    for a,f,z in sorted(frames):
        off=[x+y for x,y in zip(off,op_counts(old,a))];old=a
        j=z['record']['source_ops'];src=window(a,min(a+j+250,170659752),off)
        entry={int(q):p for q,p in z['entry'].items()}
        check_affine_entry(900,z['rows'],entry)
        plain=compile_chart(900,entry,src,partial=True,random_base=200000,pivot_limit=4,max_pivots=2)
        r=compile_packets(900,entry,src,partial=True,random_base=200000,advance_fn=advance_three)
        try:
            cert=verify_packets(900,entry,src,r)
            final={q:p for q,p in r['final']['relations']}
            dec=synthesize_decoder(final,max_rounds=2);dc=verify_decoder(900,final,dec['operations'])
            v={'start':a,'frame':f.name,'plain_steps':plain['source_steps'],'packet_steps':r['source_steps'],'width':r['width'],'guard_packets':sum(x['kind']=='guard' for x in r['packets']),'net_saved':r['source_costed']-r['costed']-dc['costed'],'proof':cert,'stop':r['stop']}
            rows.append(v)
        except (ValueError,Unsupported) as e:fails[str(e)]+=1
    result={'status':'LOCAL_SCREEN_NOT_FULL_ALLOCATION','frames':len(frames),'certified':len(rows),'extended':sum(x['packet_steps']>x['plain_steps'] for x in rows),'strict_net_wins':sum(x['net_saved']>0 for x in rows),'guard_packets':sum(x['guard_packets'] for x in rows),'rows':rows,'failures':dict(fails),'seconds':time.monotonic()-t}
    (out/'packet-screen.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items() if k!='rows'},flush=True)
if __name__=='__main__':main()

"""Exercise the user's actual scientific CLI and independently check scoped outputs."""
from __future__ import annotations
import argparse,hashlib,json,sys,subprocess,tempfile
from pathlib import Path
from axiom_loop.nexusq.scientific_dispatch import descriptor,digest
from fractions import Fraction

def main():
    p=argparse.ArgumentParser();p.add_argument('--native-dir',type=Path,required=True);p.add_argument('--gtc-root',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--fleet-work',type=Path);p.add_argument('--fleet-anchor');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    root=Path(__file__).resolve().parents[4];examples=root/'research/nexus-os/v02/examples/scientific';rows={};hostile=[]
    with tempfile.TemporaryDirectory(prefix='nexus-scientific-reference-') as td:
        d=Path(td)
        def cli(name,r,*,cp=None,good=True,extra=()):
            src=d/(name+'-request.json');dst=d/(name+'-result.json');src.write_text(json.dumps(r))
            args=[sys.executable,'-m','axiom_loop.nexusq','scientific',str(src),'--output',str(dst),'--native-dir',str(a.native_dir)]
            if cp:args.extend(['--checkpoint',str(cp)])
            args.extend(extra);proc=subprocess.run(args,cwd=root,capture_output=True,text=True,timeout=240)
            if good:
                assert proc.returncode==0,(name,proc.stderr);out=json.loads(dst.read_text());assert out['verified'] and out['input_sha256']==r['input_sha256'] and out['operation']==r['operation'];h=out.pop('result_sha256');assert h==digest(out);out['result_sha256']=h;assert out['proof']['exact_result_sha256']==digest(out['exact_result']);rows[name]=out;return out
            assert proc.returncode!=0,(name,proc.stdout,proc.stderr)
            if dst.exists():assert not json.loads(dst.read_text())['verified'] and json.loads(dst.read_text())['exact_result'] is None
            hostile.append(name)
        req=lambda n:json.loads((examples/(n+'.json')).read_text())
        x=cli('structured',req('structured'));assert x['exact_result']['zero_probability_per_preparation']=={'a':1,'b':0,'exp':32};assert x['exact_result']['all_zero_event']['factors']==[{'base':{'a':1,'b':0,'exp':1},'power':320000000}];assert x['metrics']['distinct_component_evaluations']==1 and x['metrics']['component_count']==32 and x['metrics']['actual_preparations_sampled']==0
        r=req('matrix');x=cli('matrix',r);assert x['exact_result']==[[sum(u*v for u,v in zip(row,inp)) for row in r['params']['weights']] for inp in r['params']['inputs']]
        r=req('inference');x=cli('inference',r);q=r['params'];h=[[max(0,sum(u*v for u,v in zip(row,inp))) for row in q['weights1']] for inp in q['inputs']];logits=[[sum(u*v for u,v in zip(row,inp)) for row in q['weights2']] for inp in h];assert x['exact_result']=={'logits':logits,'classes':[r.index(max(r)) for r in logits]}
        r=req('discovery');cp=d/'discovery-checkpoint.json';x=cli('discovery',r,cp=cp);y=cli('discovery-resume',r,cp=cp);assert x['exact_result']==y['exact_result'] and y['metrics']['checkpoint_reused']
        r=req('qec');x=cli('qec',r);q=x['exact_result'];assert Fraction(q['failure_numerator'],q['denominator'])==Fraction(1,10) and sum(v for _,v in q['masses'])==q['denominator'];assert len(q['masses'])==4
        r=req('compiler');cp=d/'compiler-checkpoint.json';x=cli('compiler',r,cp=cp);y=cli('compiler-resume',r,cp=cp);assert x['exact_result']==y['exact_result'] and y['metrics']['checkpoint_reused'];old=x['metrics']['strongest_admitted_incumbent'];assert all(x['metrics']['selected'][k]<=old[k] for k in old)
        r=req('optimization');x=cli('optimization',r);assert x['exact_result']['distances']==[0,1,3,4];q=dict(r['params']);q['edges']=[[2,3,1],[0,2,1],[0,1,1],[1,2,2]];q['checkpoint']=x['exact_result']['checkpoint'];y=cli('optimization-resume',descriptor('optimization.shortest_paths',q));assert y['exact_result']['distances']==[0,1,1,2] and y['status']=='baseline_retained'
        e=['--gtc-root',str(a.gtc_root),'--rustc',str(a.rustc)]
        if a.fleet_work is not None:
            assert a.fleet_anchor;e+=['--workdir',str(a.fleet_work)];r=descriptor('recursive.improvement',{'max_jobs':0,'anchor':a.fleet_anchor});x=cli('recursive-anchored',r,extra=e);assert x['metrics']['fresh_jobs']==0 and x['metrics']['reused_jobs']==6 and x['exact_result']['anchor']==a.fleet_anchor
        else:
            e+=['--workdir',str(d/'fleet')];x=cli('recursive-fresh',req('recursive'),extra=e);y=cli('recursive-continue',descriptor('recursive.improvement',{'max_jobs':4,'anchor':x['exact_result']['anchor']}),extra=e);z=cli('recursive-anchored',descriptor('recursive.improvement',{'max_jobs':0,'anchor':y['exact_result']['anchor']}),extra=e);assert [v['metrics']['fresh_jobs'] for v in (x,y,z)]==[2,4,0] and z['metrics']['reused_jobs']==6
        for name,params in [('bad-count',{'width':2,'gates':[],'preparations':0,'event':'all_zero'}),('bad-alias',{'width':2,'gates':[['CX',0,0]],'preparations':1,'event':'all_zero'}),('cross-component-cap',{'width':9,'gates':[['CX',0,i] for i in range(1,9)],'preparations':1,'event':'all_zero'})]:cli(name,descriptor('simulation.structured_terminal',params),good=False)
        r=req('matrix');r['input_sha256']='0'*64;cli('stale-input-hash',r,good=False)
        cli('type-violation',descriptor('gtc.matrix_exact',{'weights':[[True]],'inputs':[[1]]}),good=False)
        cli('unknown-gate',descriptor('quantum.compiler.optimize',{'width':2,'gates':[['CNOT',0,1]],'budget':4}),good=False)
        r=req('qec');r['params']['locations']=[[10,[[1,11]]]];cli('overweight-categorical',descriptor(r['operation'],r['params']),good=False)
        # Explicit CLI refusal before replacing the original request or checkpoint.
        original=d/'alias.json';original.write_text(json.dumps(req('optimization')));before=original.read_bytes();p=subprocess.run([sys.executable,'-m','axiom_loop.nexusq','scientific',str(original),'--output',str(original)],cwd=root,capture_output=True);assert p.returncode and original.read_bytes()==before;hostile.append('output-input-alias')
        cp=d/'collision-checkpoint.json';cp.write_text('{}');before=cp.read_bytes();p=subprocess.run([sys.executable,'-m','axiom_loop.nexusq','scientific',str(original),'--checkpoint',str(cp),'--output',str(cp)],cwd=root,capture_output=True);assert p.returncode and cp.read_bytes()==before;hostile.append('output-checkpoint-alias')
        duplicate=d/'duplicate.json';duplicate.write_text('{"schema":"a","schema":"b"}');p=subprocess.run([sys.executable,'-m','axiom_loop.nexusq','scientific',str(duplicate)],cwd=root,capture_output=True);assert p.returncode;hostile.append('duplicate-key')
        badnum=d/'nonfinite.json';badnum.write_text('{"x":1e1000}');p=subprocess.run([sys.executable,'-m','axiom_loop.nexusq','scientific',str(badnum)],cwd=root,capture_output=True);assert p.returncode;hostile.append('nonfinite-number')
    report={'scope':'actual public scientific CLI host execution and independent exact bounded oracles; no hardware claim','verified_routes':sorted(rows),'hostile_refusals':hostile,'receipts':rows};a.output.write_text(json.dumps(report,indent=2)+'\n');print('Scientific CLI reference:',len(rows),'verified calls;',len(hostile),'refusals')
if __name__=='__main__':main()

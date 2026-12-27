"""Certify rank-search outputs and GF64→GF24 alternative on real DQI tensor."""
import argparse,json
from pathlib import Path
from scientia_x.omega_field_isotopy import discover
from axiom_gtc.omega_r11_subfield import tower_from_gf64
from axiom_gtc.omega_actual_tower import mul
from axiom_gtc.omega_dataflow_frames import compile_shared
from apedp_dyn.omega_field_isotopy_certificate import verify_terms
from apedp_dyn.omega_trace_certificate import verify_compiled
from apedp_dyn.omega_r11_rank_bound import verify_nonsingular_six
def run(root,models,out):
    T=json.loads(models.read_text())[0]['model']['tensor'];assert len(T)==24;c=discover(T)
    gf64=[[mul(1<<i,1<<j,67) for j in range(6)] for i in range(6)];results=[];inner=None
    for name,tensor in [('flip-a',T),('flip-b',T),('gf64-a',gf64),('gf64-b',gf64)]:
        lines=(root/f'{name}.txt').read_text().splitlines();rank,steps,flips,expansions=map(int,lines[0].split());terms=[tuple(map(int,l.split())) for l in lines[1:]]
        assert len(terms)==rank
        certificate=verify_terms(tensor,terms);results.append({'name':name,'steps':steps,'flips':flips,'expansions':expansions,'certificate':certificate,'terms':terms})
        if len(tensor)==6 and (inner is None or len(terms)<len(inner)):inner=terms
    bound=verify_nonsingular_six(gf64)
    candidate=tower_from_gf64(c,inner);proof=verify_terms(T,candidate)
    gates=compile_shared(24,24,candidate,policy='original',seed=4813);compiled=verify_compiled(T,[1<<i for i in range(24)],gates)
    out.write_text(json.dumps({'actual_tensor_degree':24,'prior_rank':99,'runs':results,'alternative':{'gf64_rank':len(inner),'gf64_rank_lower_bound':bound,'gf64_rank14_path':'EXCLUDED_BY_BINARY_BILINEAR_BOUND','gf24_rank':len(candidate),'certificate':proof,'compiled':compiled,'terms':candidate},'best_new_rank':min([len(candidate),*(r['certificate']['rank'] for r in results if r['name'].startswith('flip'))]),'global_optimality_claimed':False},indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('root','models','out'):p.add_argument(name,type=Path)
    a=p.parse_args();run(a.root,a.models,a.out)

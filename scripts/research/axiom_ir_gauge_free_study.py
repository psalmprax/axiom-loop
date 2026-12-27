"""Independent chart-routing and homogeneous end-node model, no external code execution."""
import argparse,hashlib,io,json,random,zipfile
from itertools import product
from pathlib import Path
from axiom_loop.ir.ff import Field
from axiom_loop.ir.gauge import immutable_route,seqend_values,power


def run(archive):
    p=Path(archive); end='generators/dqi/repo/tools/dqi_pair_v12/endnode.py'; nested='generators/dqi/repo/tools/dqi_public_syed_v12/dqi_source_zip'; syn='dqi_source/src/controller_work/night_c27/synthesis/fused_crt_synthesis.py'
    with zipfile.ZipFile(p) as z,zipfile.ZipFile(io.BytesIO(z.read(nested))) as inner:
        source={end:hashlib.sha256(z.read(end)).hexdigest(),nested+':'+syn:hashlib.sha256(inner.read(syn)).hexdigest()}
    f=Field(2,7);routed=0;branch=0
    for a,b,c,t in product(range(4),repeat=4):
        if not (a or b):continue
        out,bit=immutable_route(f,a,b,c,t)
        if out!=t^f.mul(a or b,c):raise ValueError('route mismatch')
        for m in (0,1):
            if (m*bit)^(m*int(a==0)):raise ValueError('phase mismatch')
            branch+=1
        routed+=1
    A=((1,2,3),(2,3,1),(3,1,2));B=((3,1,1),(1,3,1),(2,2,1));checked=0; normalized={};d2_zero=0
    for x in product(range(4),repeat=4):
        base=seqend_values(f,x,1,A,B,2)
        d2_zero+=not base[-1]
        pivot=next((v for v in reversed(base) if v),0)
        key=tuple(f.mul(v,power(f,pivot,2)) for v in base) if pivot else base
        normalized.setdefault(key,[]).append(x)
        for l in (1,2,3):
            if seqend_values(f,x,l,A,B,2)!=tuple(f.mul(l,y) for y in base):raise ValueError('GF4 covariance failure')
            checked+=1
    rng=random.Random(874);f12=Field(12,4179);gf12_checked=0
    for i in range(128):
        xs=tuple(rng.randrange(4096) for _ in range(4));A=tuple((rng.randrange(4096),rng.randrange(4096),rng.randrange(1,4096)) for _ in range(33));B=tuple((rng.randrange(4096),rng.randrange(4096),1) for _ in range(33));l=rng.randrange(1,4096)
        base=seqend_values(f12,xs,1,A,B,2048)
        if seqend_values(f12,xs,l,A,B,2048)!=tuple(f12.mul(l,y) for y in base):raise ValueError('GF12 covariance failure')
        gf12_checked+=1
    return {'scope':'source-equation word-level covariance and immutable control routing; no physical width or full phase proof','source_member_sha256':source,'GF4_route_value_cases':routed,'GF4_route_measurement_branches':branch,'mutation_current_low_after_xor':{'initial_low':1,'initial_high':0,'xor_control':1,'old_chart':0,'recomputed_bad_chart':1},'GF4_exhaustive_seqend_model':checked,'GF4_projective_unique_outputs':len(normalized),'GF4_projective_collisions':sum(len(v)-1 for v in normalized.values()),'GF4_D2_zero_count':d2_zero,'GF4_projective_collision_witness':next({'normalized':k,'inputs':v[:2]} for k,v in normalized.items() if len(v)>1),'GF4096_33_head_modeled_cases':gf12_checked,'all_scale_tags':{'PA_triplet':1,'PB_triplet':-1,'normalized_quotient_words':0,'N_D_output_coefficients':1},'transient_zero_flag_work':{'flag_and_inner':11,'zero_xor_and_erase_costed':21,'controlled_arithmetic_extra_cost':'unmeasured'},'physical_lambda_aliasing':'selected carry low participates in mutable Pass n/d and later N/D; immutable routing not a drop-in','covariant_synthesis_prefix':'linears and product with unscaled head preserve coefficient scale by induction','open_phase_obligation':'rederive every HMR payback and key measurement in changed coordinates','whole_decoder_emitted':False}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('generator_archive',type=Path);a.add_argument('output',type=Path);p=a.parse_args();r=run(p.generator_archive);p.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print({k:r[k] for k in ('GF4_route_value_cases','GF4_route_measurement_branches','GF4_exhaustive_seqend_model','GF4096_33_head_modeled_cases')})

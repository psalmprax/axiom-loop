"""Source-motif-pinned bounded exact projective root-phase consumer experiment."""
import argparse,hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
from axiom_loop.ir.ff import Field
from axiom_loop.ir.projective_phase import emit,emit_factored,emit_echo_factored,guarded_echo,poly,oracle,resources,positive_phase,compressed_mask_rows,matrix_to_cx
from apedp_dyn.omega_qdc_virtual import simulate,V


def check(field,mask,degree,gates):
    n=4*field.degree
    # Independent APEDP signed ANF propagation and all dirty bits restored.
    vals,phase=simulate(gates,{})
    if any(vals.get(q,V(q))!=V(q) for q in range(n)) or phase!=poly(field,mask,degree):raise ValueError('independent ANF mismatch')
    # Separate exhaustive truth oracle, including every arbitrary input bit.
    x=np.arange(1<<n,dtype=np.uint32);v=x.copy();sign=np.zeros(len(v),np.uint8)
    for op,qs,_,_ in gates:
        controls=qs[:-1] if op&1 else qs
        act=np.ones(len(v),dtype=np.uint8)
        for q in controls:act&=(v>>q)&1
        if op&1:v^=act.astype(np.uint32)<<qs[-1]
        else:sign^=act
    expect=np.array([oracle(field,mask,degree,int(i)) for i in x],dtype=np.uint8)
    if np.any(v!=x) or np.any(sign!=expect):raise ValueError('exhaustive state/phase mismatch')
    return {'status':'EXACT_ARBITRARY_INPUT_SIGNED_ANF_AND_EXHAUSTIVE','assignments':len(x),'nonzero_carry_assignments':len(x)-(1<<(2*field.degree)),'phase_terms':len(phase),'resources':resources(gates),'width':n,'additional_scratch':0}


def run(archive):
    parent='generators/dqi/repo/tools/dqi_public_syed_v12/dqi_source_zip';members=['dqi_source/src/controller_work/night_schedule/scan10.py','dqi_source/src/controller_work/after_v3/scan/zero_mask_scan.py','dqi_source/src/controller_work/after_v3/blocks/transpose_handoff_outer.py','dqi_source/src/controller_work/after_c5/arithmetic_t/projective_finish_infinity3.py']
    with zipfile.ZipFile(archive) as outer,zipfile.ZipFile(io.BytesIO(outer.read(parent))) as z:source={parent+':'+n:hashlib.sha256(z.read(n)).hexdigest() for n in members}
    rows=[];negative={};total=0
    for f in (Field(2,7),Field(3,11)):
        for d in (0,1,2):
            for m in range(1,1<<f.degree):
                g=emit(f,m,d);cert=check(f,m,d,g);fac=emit_factored(f,m,d);fcert=check(f,m,d,fac);rows.append({'field':[f.degree,f.modulus],'degree':d,'mask':m,'expanded':cert,'factored':fcert,'expanded_gate_count':len(g),'factored_gate_count':len(fac),'echo':check(f,m,d,emit_echo_factored(f,m,d)),'echo_gate_count':len(emit_echo_factored(f,m,d))});total+=3*cert['assignments']
                if d and m==1 and f.degree==2:
                    try:check(f,m,d,g[:-1]);raise AssertionError('missing final phase/toggle accepted')
                    except ValueError:negative['omitted_final_gate_rejected']=True
                if d and m==1:
                    wrong=next(i for i in range(1<<(4*f.degree)) if i&((1<<(2*f.degree))-1) and oracle(f,m,d,i)!=oracle(f,m,0,i));negative[f'GF{1<<f.degree}_degree{d}_discard_scale_witness']=wrong
    # At the 48-wire GF4096 geometry verify primitive macros independently,
    # NOT the exponentially expanded final polynomial or actual SE aliasing.
    f=Field(12,4179);n=48;macros=[]
    root=tuple(range(24,36));low=tuple(range(12))
    for cs in (root+(36,),root+(0,36),root+low+(12,36)):
        g=positive_phase(n,cs);v,p=simulate(g,{})
        if p!={sum(1<<i for i in cs)} or any(v.get(q,V(q))!=V(q) for q in range(n)):raise ValueError('GF12 macro ANF')
        macros.append({'controls':len(cs),'resources':resources(g),'extra_scratch':0,'status':'EXACT_ARBITRARY_INPUT_MACRO_ANF'})
    # Borrowed shared conjunction macros have smaller ANF than the
    # expanded negative-control full polynomial and are independently exact.
    mac_echo=[]
    for guard,terms,dirty in [(root,[(36,)],0),(root,[(i,36+i) for i in range(12)],12),(root+low,[(12+i,36+i) for i in range(11)],23),(root+low,[(23,47)],12)]:
        g=guarded_echo(n,guard,terms,dirty);v,p=simulate(g,{})
        expected={sum(1<<i for i in (*guard,*term)) for term in terms}
        if p!=expected or any(v.get(q,V(q))!=V(q) for q in range(n)):raise ValueError('GF12 shared phase macro ANF')
        mac_echo.append({'guard':len(guard),'terms':len(terms),'resources':resources(g),'extra_scratch':0,'status':'EXACT_SHARED_DIRTY_PHASE_MACRO_ANF'})
    target=[]
    for degree in (0,1,2):
        for mask in (1,0x555,0xfff):
            g=emit_factored(f,mask,degree);echo=emit_echo_factored(f,mask,degree)
            if degree:
                rows12=compressed_mask_rows(f,mask,degree);cv,_=simulate(matrix_to_cx(rows12,36),{})
                if any(cv.get(36+i,V(36+i))!={1<<(36+j) for j in range(12) if rows12[i]>>j&1} for i in range(12)):raise ValueError('GF12 pairing transformation')
            target.append({'degree':degree,'mask':mask,'width':48,'extra_scratch':0,'resources':resources(g),'gates':len(g),'echo_resources':resources(echo),'echo_gates':len(echo),'scope':'structured synthesis from exact independently checked primitive macros; whole expanded ANF not attempted'})
    return {'GF4096_primitive_phase_macro_certificates':macros,'GF4096_shared_echo_phase_macro_certificates':mac_echo,'GF4096_factored_resource_examples':target,'scope':'source scan root/parity motif; exact bounded direct signed phase consumer given independent read-only base words and carry, not whole outer/finish degree proof','source_member_sha256':source,'total_exhaustive_assignments':total,'rows':rows,'negative_controls':negative,'source_consumer_degree_admitted':False,'whole_decoder_emitted':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('output',type=Path);a=p.parse_args();d=run(a.archive);a.output.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n');print({k:v for k,v in d.items() if k!='rows'})

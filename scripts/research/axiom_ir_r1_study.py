"""Reproducible, source-pinned local IR study. No official-width or score claim."""
from dataclasses import asdict
import hashlib,json
from pathlib import Path
from axiom_loop.ir.ff import Field,Bilinear
from axiom_loop.ir.rev import Node,Program,search,emit,verify_program
from axiom_loop.ir.compiler import optimize,certify


def run(root):
    p=root/'omega-gf12-rank42-baseline.json'; raw=json.loads(p.read_bytes())
    ff=Bilinear(Field(12,raw['modulus']),tuple(tuple(t) for t in raw['terms']))
    results=[]
    for budget in range(3):
        c,plan=optimize(ff,budget)
        results.append({'budget':budget,'plan':plan,'circuit':c.data(),'certificate':certify(ff,c)})
    dag=Program(3,(Node('and',0,1),Node('xor',1,3),Node('and',2,4),Node('xor',0,5)),(6,))
    rev=[]
    for budget in range(2,5):
        plan=search(dag,budget); r={'budget':budget,'plan':plan}
        if plan['status']=='OPTIMAL':
            c=emit(dag,plan['actions'],budget);r.update(circuit=c.data(),certificate=verify_program(dag,c))
        rev.append(r)
    width_path=root/'omega-r11-width.json'; width=json.loads(width_path.read_bytes())
    return {'schema':'axiom.ir.r1.local/v1','field':asdict(ff.field),'terms':ff.terms,
      'source_terms_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'ff':results,'program':asdict(dag),'rev':rev,
      'source_width_receipt_sha256':hashlib.sha256(width_path.read_bytes()).hexdigest(),
      'width_scope':{'fixed_registers':width['fixed_registers'],'fixed_lifetime_peak':width['original']['peak_slots'],
      'target':width['width_target'],'whole_decoder_emitted':False,'raw_decoder_replayed':False}}

def cross_study(gtc_root,scientia_receipt):
    from axiom_loop.ir.compiler import import_ff_payload,select_sequential
    from axiom_loop.quantum.model import Circuit
    p12=gtc_root/'reference12-mul.json'; p24=gtc_root/'actual24-mul.json'; p24lin=gtc_root/'actual24-second-linear-mul.json'; pcrt=gtc_root/'reference12-crt-mul.json'; plin=gtc_root/'reference12-scientia-linear-mul.json'; pcl=gtc_root/'reference12-crt-linear-mul.json'; ppack=gtc_root/'reference12-second-packed-mul.json'; pfirstpack=gtc_root/'reference12-packed-linear-mul.json'
    t12,c12,p12cert=import_ff_payload(json.loads(p12.read_bytes()))
    t24,c24,p24cert=import_ff_payload(json.loads(p24.read_bytes()))
    lin24,c24lin,p24linproof=import_ff_payload(json.loads(p24lin.read_bytes())); certify(t24,c24lin)
    crt,ccrt,crtproof=import_ff_payload(json.loads(pcrt.read_bytes()))
    certify(t12,ccrt)
    lin,clin,linproof=import_ff_payload(json.loads(plin.read_bytes())); certify(t12,clin)
    cl,ccl,clproof=import_ff_payload(json.loads(pcl.read_bytes())); certify(t12,ccl)
    pk,cpk,pkproof=import_ff_payload(json.loads(ppack.read_bytes())); certify(t12,cpk)
    fp,cfp,fpproof=import_ff_payload(json.loads(pfirstpack.read_bytes())); certify(t12,cfp)
    sci=json.loads(scientia_receipt.read_bytes())['candidate']
    field12=Bilinear(Field(12,4179),tuple(map(tuple,sci['terms'])))
    sc=Circuit(tuple(range(36)),(),tuple(map(tuple,sci['gates'])))
    scproof=certify(field12,sc)
    # The independent FF12 field proof also binds it to GTC's coordinate map.
    certify(t12,sc)
    opts12=(('gtc',c12),('scientia',sc),('gtc-crt',ccrt),('gtc-scientia-linear',clin),('gtc-crt-linear',ccl),('gtc-second-packed',cpk),('gtc-packed-linear',cfp),*((f'cache-{b}',optimize(t12,b)[0]) for b in range(3)))
    opts24=(('gtc',c24),('gtc-second-linear',c24lin),*((f'cache-{b}',optimize(t24,b)[0]) for b in range(3)))
    # Ambient counts are explicit hypothetical inputs; not measured from DQI.
    feasible=select_sequential([(49,t12,opts12),(49,t24,opts24)],registered_width=840,scratch_cap=49)
    infeasible=select_sequential([(60,t12,opts12),(60,t24,opts24)],registered_width=840,scratch_cap=49)
    return {'scope':'cross-repository FF source receipts; ambient occupancy hypothetical; no actual width reduction',
        'input_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (p12,p24,p24lin,pcrt,plin,pcl,ppack,pfirstpack,scientia_receipt)},
        'gtc_certificates':[p12cert,p24cert,p24linproof,crtproof,linproof,clproof,pkproof,fpproof],'scientia_certificate':scproof,
        'hypothetical_49_ambient':feasible,'r11_60_peak_as_ambient_control':infeasible,
        'whole_decoder_emitted':False}


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--gtc-root',type=Path)
    parser.add_argument('--scientia-receipt',type=Path)
    args=parser.parse_args()
    if bool(args.gtc_root)!=bool(args.scientia_receipt): parser.error('specify both cross-repo inputs')
    root=Path(__file__).resolve().parents[2]/'docs/evidence'
    (root/'axiom-ir-r1-local.json').write_text(json.dumps(run(root),sort_keys=True,separators=(',',':'))+'\n')
    if args.gtc_root:
        (root/'axiom-ir-r1-cross.json').write_text(json.dumps(cross_study(args.gtc_root,args.scientia_receipt),sort_keys=True,indent=2)+'\n')

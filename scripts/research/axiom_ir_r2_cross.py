"""Import exact new GTC regional payloads without changing R1.2 benchmark."""
import argparse,hashlib,json
from pathlib import Path
from axiom_loop.ir.compiler import import_ff_payload,select_sequential,certify


def run(r1,r2):
    paths=[r1/'reference12-second-packed-mul.json',r1/'actual24-second-linear-mul.json',r2/'gf12-r2-final-mul.json',r2/'gf24-r2-final-mul.json']
    old12,old24,new12,new24=[import_ff_payload(json.loads(p.read_bytes())) for p in paths]
    t12,c12,p12=old12;t24,c24,p24=old24;_,q12,x12=new12;_,q24,x24=new24
    certify(t12,q12);certify(t24,q24)
    opts=[(49,t12,(('r1.2',c12),('r2-final',q12))),(49,t24,(('r1.2',c24),('r2-final',q24)))]
    return {'scope':'source-hash binding and exact regional selection; hypothetical 49 ambient scratch, no actual width or full decoder claim','inputs_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},'new_certificates':[x12,x24],'previous_isolated_gates':len(c12.gates)+len(c24.gates),'new_isolated_gates':len(q12.gates)+len(q24.gates),'hypothetical_49_ambient':select_sequential(opts,registered_width=840,scratch_cap=49),'historical_60_ambient_negative_control':select_sequential([(60,t,cs) for _,t,cs in opts],registered_width=840,scratch_cap=49),'whole_decoder_emitted':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('r1',type=Path);p.add_argument('r2',type=Path);p.add_argument('output',type=Path);a=p.parse_args();d=run(a.r1,a.r2);a.output.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n');print({k:d[k] for k in ('previous_isolated_gates','new_isolated_gates')})

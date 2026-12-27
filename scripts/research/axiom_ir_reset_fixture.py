"""Validate reset opcode and basis-value closure against installed official Kickmix."""
import argparse,json,struct,subprocess,tempfile
from pathlib import Path
import kickmix as km


def run(scanner):
    examples=[('plain','X q0\nR q0\n',False,[17,18],'R'),('false','BIT_STORE0 b0\nX q0\nR q0 if b0\n',True,[64,17,146],'END'),('true','BIT_STORE1 b0\nX q0\nR q0 if b0\n',False,[65,17,146],'R')];result=[]
    with tempfile.TemporaryDirectory() as d:
        for name,text,want,opcodes,end in examples:
            circuit=km.Circuit(text);sim=km.Simulator(batch_size=1);sim.do(circuit);got=bool(sim.read_within_shot(km.q(0),shot_index=0))
            if got!=want:raise ValueError('official runtime reset semantics mismatch')
            p=Path(d)/'fixture.kmb';tsv=Path(d)/'life.tsv';circuit.to_file(str(p),format='kmb');data=p.read_bytes();tag,n=struct.unpack_from('<QQ',data,104)
            if tag!=1 or list(data[120:120+n])!=opcodes:raise ValueError('opcode mismatch')
            rr=subprocess.run([str(scanner),str(p),str(tsv)],capture_output=True,check=True,text=True);rows=tsv.read_text().splitlines();
            if len(rows)!=1 or rows[0].split()[-1]!=end:raise ValueError('lifetime mismatch')
            result.append({'case':name,'basis_value':got,'opcodes':opcodes,'interval':rows[0].split(),'scanner':json.loads(rr.stderr)})
    return {'scope':'Kickmix official PyPI 1.0.0 reset fixtures; basis-value only', 'cases':result}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('scanner',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.write_text(json.dumps(run(a.scanner),sort_keys=True,indent=2)+'\n')

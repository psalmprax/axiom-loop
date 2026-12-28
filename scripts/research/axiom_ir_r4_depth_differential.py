"""Differential replay against exact pinned official Kickmix binary."""
import argparse
import hashlib
import json
import random
import subprocess
import struct
import tempfile
from pathlib import Path
import kickmix as km

HERE=Path(__file__).resolve().parent
BIN=None
PIN='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
CHECKS= [
 ('single measurement erased', 'HMR q0 b0\nBIT_STORE0 b0'),
 ('classical guard', 'CCZ q0 q1 q2\nHMR q0 b0\nX q1 if b0\nCCX q1 q3 q4'),
 ('nested guard reset', 'CCZ q0 q1 q2\nHMR q0 b0\nPUSH_CONDITION if b0\nR q2\nHMR q2 b1\nPUSH_CONDITION if b1\nBIT_STORE0 b1\nX q4\nPOP_CONDITION\nPOP_CONDITION\nCCX q4 q3 q5'),
 ('conditional swap', 'CCX q0 q1 q2\nHMR q0 b0\nSWAP q2 q3 if b0\nHMR q3 b1'),
 ('reset shift', 'CCZ q0 q1 q2\nR q0\nR q1\nR q2'),
 ('phase', 'Z_POW q0 0.5\nHMR q0 b0\nZ_POW q1 1.0 if b0'),
 ('bit invert', 'HMR q0 b0\nBIT_INVERT b0\nBIT_INVERT b1 if b0\nCCX q1 q2 q3 if b1'),
 ('cswap', 'CCX q0 q1 q2\nCCZ q3 q4 q5\nCSWAP q2 q4 q5'),
 ('debug ignored', 'CCZ q0 q1 q2\nDEBUG_PRINT b0\nDEBUG_PRINT q0\nDEBUG_PRINT'),
 ('parallel and serial', 'CCX q0 q1 q2\nCCX q3 q4 q5\nCCX q2 q4 q5')
]

def random_circuit(rng,n,qn,bn):
    lines=[]
    depth=0
    ops=['X','Z','R','CX','CZ','SWAP','CCX','CCZ','CSWAP','HMR','BIT_STORE0','BIT_STORE1','BIT_INVERT','Z_POW']
    for i in range(n):
        d=rng.random()
        if d<.08 and depth<8:
            lines.append(f'PUSH_CONDITION if b{rng.randrange(bn)}');depth+=1;continue
        if d<.16 and depth:
            lines.append('POP_CONDITION');depth-=1;continue
        op=rng.choice(ops)
        if op in ['CCX','CCZ','CSWAP']:
            args=' '.join(f'q{x}' for x in rng.sample(range(qn),3))
        elif op in ['CX','CZ','SWAP']:
            args=' '.join(f'q{x}' for x in rng.sample(range(qn),2))
        elif op=='HMR':
            args=f'q{rng.randrange(qn)} b{rng.randrange(bn)}'
        elif op.startswith('BIT_'):
            args=f'b{rng.randrange(bn)}'
        elif op=='Z_POW':
            args=f'q{rng.randrange(qn)} {rng.choice(["0.0","0.25","0.5","1.0","2.0","-1.0","-0.125"])}'
        else:
            args=f'q{rng.randrange(qn)}'
        if rng.random()<.30:
            args+=f' if b{rng.randrange(bn)}'
        lines.append(op+' '+args)
    lines+=['POP_CONDITION']*depth
    return '\n'.join(lines)

def evaluate(text,path):
    c=km.Circuit(text);want=c.reaction_depth();c.to_file(path,format='kmb')
    p=subprocess.run([BIN,path],capture_output=True,text=True,check=True)
    got=json.loads(p.stdout)
    assert got['instructions']==len(c)
    if want!=got['reaction_depth']:
        # Identify earliest failing balanced prefix if necessary.
        raise AssertionError((want,got,text))
    return got

def main():
    global BIN
    parser=argparse.ArgumentParser()
    parser.add_argument('evaluator',type=Path)
    BIN=parser.parse_args().evaluator.resolve()
    digest=hashlib.sha256(Path(km.__file__).read_bytes()).hexdigest()
    assert digest==PIN,digest
    counts={};max_guard=0;total=0
    rng=random.Random(582901)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'fixture.kmb'
        tests=CHECKS+[(f'random-{i}',random_circuit(rng,rng.randint(10,250),rng.randint(3,19),rng.randint(2,15))) for i in range(1200)]
        for label,text in tests:
            try: g=evaluate(text,path)
            except Exception:
                print('FAIL',label,flush=True);raise
            max_guard=max(max_guard,g['max_guard_depth'])
            total+=g['instructions']
            for op,k in g['opcodes'].items():counts[op]=counts.get(op,0)+k
        # Malformed controls: generated valid fixture with no register metadata,
        # thence mutate one field at a time; these must fail before returning a metric.
        km.Circuit('CX q0 q1\nHMR q1 b0\nPUSH_CONDITION if b0\nX q1\nPOP_CONDITION').to_file(path,format='kmb')
        blob=path.read_bytes(); sections={};pos=104
        while pos<len(blob):
            k,n=struct.unpack_from('<QQ',blob,pos);sections[k]=(pos+16,n);pos+=16+n
        def put(off,payload):
            x=bytearray(blob);x[off:off+len(payload)]=payload;return bytes(x)
        negatives={
            'bad_magic':put(0,b'X'),
            'bad_version':put(16,struct.pack('<I',1)),
            'inconsistent_count':put(32,struct.pack('<Q',999)),
            'unsupported_opcode':put(sections[1][0],b'\x23'),
            'aliased_qubits':put(sections[6][0],struct.pack('<I',0)),
            'out_of_range_qubit':put(sections[6][0],struct.pack('<I',9)),
            'out_of_range_bit':put(sections[8][0],struct.pack('<I',9)),
            'out_of_range_guard':put(sections[9][0],struct.pack('<I',9)),
            'unbalanced_guard':put(sections[1][0]+4,b'\x00'),
            'truncated_column':blob[:-1],
            'missing_last_column':blob[:sections[11][0]-16],
            'trailing_bytes':blob+b'XX',
            'unsupported_annotation':put(sections[11][0],struct.pack('<Q',1)),
        }
        for label,mutated in negatives.items():
            path.write_bytes(mutated)
            p=subprocess.run([BIN,path],text=True,capture_output=True)
            assert p.returncode!=0 and not p.stdout,(label,p.stdout,p.stderr)
        print(json.dumps({'negative_controls_rejected':list(negatives)}))
    print(json.dumps({'official_binary_sha256':digest,'cases':len(tests),'operations':total,'max_guard_depth':max_guard,'opcode_counts':counts,'status':'all matched'}))
if __name__=='__main__':main()

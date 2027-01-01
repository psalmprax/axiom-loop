"""Convert remaining ELF GOTPCREL relocations into explicit relocatable pointer slots.

GNU PE linker does not provide ELF GOT semantics (an indirect call otherwise
points at the function's machine bytes). This operates only on trusted locally
built ELF64 x86-64 relocatable objects, preserves addends, and refuses unknown
symbols/relocations. Final pointer slots carry ordinary R_X86_64_64 relocations.
"""
import argparse
import json
from pathlib import Path
import struct
GOT={9,41,42}

def parse(path):
    data=bytearray(path.read_bytes());assert data[:6]==b'\x7fELF\x02\x01'
    assert struct.unpack_from('<HH',data,16)==(1,62)
    off=struct.unpack_from('<Q',data,40)[0];size,n=struct.unpack_from('<HH',data,58);assert size==64 and 0<n<65536 and off+size*n<=len(data)
    sections=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*size) for i in range(n)]
    def names(table):
        _,typ,_,_,so,sz,link,_,_,es=sections[table];assert typ==2 and es==24
        st=sections[link];strs=data[st[4]:st[4]+st[5]];result=[]
        for i in range(so,so+sz,es):
            at,info,other,sh,value,length=struct.unpack_from('<IBBHQQ',data,i);end=strs.index(0,at);result.append((strs[at:end].decode('ascii'),info,sh))
        return result
    rel=[]
    for sec in sections:
        _,typ,_,_,so,sz,link,_,_,es=sec
        if typ!=4:continue
        assert es==24 and sz%24==0 and so+sz<=len(data)
        syms=names(link)
        for i in range(so,so+sz,es):
            address,info,addend=struct.unpack_from('<QQq',data,i);idx,rt=info>>32,info&0xffffffff
            if rt in GOT:rel.append((i,syms[idx],syms,addend))
    return data,rel

def generate(before,asm,mapping):
    _,rel=parse(before);symbols={}
    for _,(name,info,sh),_,_ in rel:
        # External or global named definitions only; no fabricated local symbols.
        assert name and info>>4 in (1,2) and all(c.isalnum() or c in '_.$' for c in name),name
        symbols[name]=None
    for i,name in enumerate(sorted(symbols)):symbols[name]=f'__nx_elf_got_{i}'
    out=['.section .data.nx_explicit_got,"aw",@progbits','.balign 8']
    for name,slot in symbols.items():out += ['.globl '+slot,slot+':','.quad '+name]
    out+=['.section .note.GNU-stack,"",@progbits']
    asm.write_text('\n'.join(out)+'\n');mapping.write_text(json.dumps(symbols,sort_keys=True)+'\n');print(f'{len(rel)} GOT relocations, {len(symbols)} explicit slots')

def resolve(before,mapping,after):
    data,rel=parse(before);symbols=json.loads(mapping.read_text())
    for off,(name,_,_),syms,addend in rel:
        target=symbols[name];indices=[i for i,(s,_,sh) in enumerate(syms) if s==target and sh!=0];assert len(indices)==1,(name,target,indices)
        # PC32 points to actual slot, which retains the original absolute target relocation.
        struct.pack_into('<Q',data,off+8,(indices[0]<<32)|2)
    after.write_bytes(data);_,remaining=parse(after);assert not remaining;print(f'Resolved {len(rel)} indirect references through ordinary relocated slots')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('generate','resolve'));p.add_argument('before',type=Path);p.add_argument('mapping',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    if a.mode=='generate':generate(a.before,a.output,a.mapping)
    else:resolve(a.before,a.mapping,a.output)

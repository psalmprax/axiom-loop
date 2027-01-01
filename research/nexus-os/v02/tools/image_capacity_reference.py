"""Independent R11 FAT32 capacity replay against actual linked EFI bytes."""
import argparse, hashlib, importlib.util, json, struct, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r11_image',HERE/'image_v02.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

def check(efi,output):
    original=efi.read_bytes(); limit=8*1024*1024
    assert original[:2]==b'MZ' and len(original)<=limit
    # PE overlay padding deliberately exceeds 1 MiB while retaining all actual PE sections.
    data=original+b'\x11'*max(0,limit-len(original))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td); p=d/'extended.efi';p.write_bytes(data);base=d/'vm'
        m=module.build(p,base);raw=base/'NEXUS-KERNEL-flat.vmdk';blob=bytearray(raw.read_bytes())
        start=struct.unpack_from('<Q',blob,2*512+32)[0];boot=start*512
        reserved=struct.unpack_from('<H',blob,boot+14)[0];fatsectors=struct.unpack_from('<I',blob,boot+36)[0]
        fst=(start+reserved+2*fatsectors)*512;fat=(start+reserved)*512
        def follow(i):
            visited=[];seen=set();pieces=[]
            while i<0xffffff8:
                assert i>=2 and i not in seen;seen.add(i);visited.append(i);pieces.append(bytes(blob[fst+(i-2)*512:fst+(i-1)*512]));i=struct.unpack_from('<I',blob,fat+4*i)[0]&0xfffffff
            return visited,b''.join(pieces)
        idx=lambda x:struct.unpack_from('<H',x,20)[0]*65536+struct.unpack_from('<H',x,26)[0]
        efi_dir=idx(follow(2)[1][:32]);boot_dir=idx(follow(efi_dir)[1][64:96]);entry=follow(boot_dir)[1][64:96];chain,payload=follow(idx(entry));size=struct.unpack_from('<I',entry,28)[0]
        assert size==len(data) and payload[:size]==data and len(chain)==limit//512 and not any(payload[size:])
        assert (base/'NEXUS-STATE-flat.vmdk').stat().st_size==32*1024*1024
        assert m['pe']['sha256']==hashlib.sha256(data).hexdigest()
        refused=0
        for mutation in ('cycle','early_eoc','wrong_mirror'):
            j=chain[-1] if mutation!='early_eoc' else chain[0]
            for k in range(1 if mutation=='wrong_mirror' else 2):
                at=fat+k*fatsectors*512+j*4
                struct.pack_into('<I',blob,at,j if mutation!='early_eoc' else 0xfffffff)
            raw.write_bytes(blob)
            try:module.v01.verify(raw,data,payload_limit=limit)
            except ValueError:refused+=1
            else:raise AssertionError(mutation)
            for k in range(2):struct.pack_into('<I',blob,fat+k*fatsectors*512+j*4,0xfffffff if j==chain[-1] else j+1)
        try:module.v01.build(data+b'x',d/'refused',payload_limit=limit)
        except ValueError:refused+=1
        else:raise AssertionError('oversize accepted')
        try:module.v01.build(data,d/'old-refused')
        except ValueError:refused+=1
        else:raise AssertionError('old default widened')
    result={'schema':'nexus.r11.image-capacity.v1','actual_efi_bytes':len(original),'actual_efi_sha256':hashlib.sha256(original).hexdigest(),'capacity_bytes':limit,'exact_efi_fat_chain_clusters':len(chain),'state_bytes':32*1024*1024,'refusals':refused,'guest_boot':'separate actual unpadded image proof required'}
    output.write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('efi',type=Path);p.add_argument('output',type=Path);a=p.parse_args();check(a.efi,a.output)

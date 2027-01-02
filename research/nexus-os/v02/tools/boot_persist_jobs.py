"""Actual QEMU durable job cold-continuation acceptance (guest runner)."""
import argparse,json,struct,zlib,shutil,tempfile,time
from pathlib import Path
from boot_v02 import VM,fnv

FIRST=167;END=201;PAY=8192;SLOT=3288;PROGRESS=2184 # path storage 88; source ends at1080; initial1104
SRC1="quantum fn long(){ q=qubits[2](); H(q[0]); CX(q[0],q[1]); e=repeat_independent(q,copies=10003); execute_stream(e); }"
SRC2="quantum fn longtwo(){ q=qubits[2](); X(q[1]); e=repeat_independent(q,copies=12001); execute_stream(e); }"
# Source compiler admits lower-case identifiers and upper-case gate names.
def terminal_source(vm,line,marker):
    after=len(vm.text());vm.key('ret');vm.wait('NX02:COMMAND_READY',after=after)
    plain={' ':'spc','/':'slash','.':'dot','-':'minus','=':'equal',';':'semicolon',',':'comma','[':'bracket_left',']':'bracket_right'}
    shift={'(':'9',')':'0','{':'bracket_left','}':'bracket_right','_':'minus','+':'equal',':':'semicolon'}
    for c in line:
        if c in shift or c.isupper():
            key=shift.get(c,c.lower())
            vm.command('send-key',{'keys':[{'type':'qcode','data':'shift'},{'type':'qcode','data':key}],'hold-time':80})
        else:vm.key(plain.get(c,c))
        time.sleep(.10)
    after=len(vm.text());vm.key('ret');return vm.wait(marker,after=after)
def banks(raw):
    found=[]
    for bank in (0,1):
        offset=(FIRST+17*bank)*512;h=raw[offset:offset+512];p=raw[offset+512:offset+17*512]
        magic,seq,ver,b,n,crc,hcrc,res=struct.unpack_from('<QQIIIIII',h)
        if magic!=0x31424f4a50584e or not seq or (seq-1)%2!=bank or (ver,b,n,res)!=(1,bank,PAY,0):continue
        if zlib.crc32(p)!=crc or zlib.crc32(h[:32]+b'\0'*4+h[36:])!=hcrc:continue
        last,cursor,reserved=struct.unpack_from('<QII',p);assert reserved==0 and cursor<2 and p[16:48]==h[40:72]
        slots=[]
        for k in range(2):
            s=p[48+k*SLOT:48+(k+1)*SLOT]
            id,sh,state,volume,len_,plen=struct.unpack_from('<QQIIII',s)
            if not state:assert not any(s);continue
            path=s[32:32+plen].decode('ascii');source=s[120:120+len_]
            progress=s[PROGRESS:PROGRESS+1104]
            target,done,seed,rng,hash_,cookie=struct.unpack_from('<QQQQQQ',progress,32)
            counts=struct.unpack_from('<32Q',progress,848);assert not cookie and sum(counts)==done
            slots.append(dict(id=id,source_hash=sh,state=state,volume=volume,path=path,source=source.decode(),target=target,done=done,seed=seed,rng=rng,hash=hash_,counts=list(counts)))
        found.append((seq,bank,last,slots))
    assert found
    return max(found,key=lambda r:r[0])
def oracle(n,bell):
    mask=(1<<64)-1;rng=42;h=14695981039346656037;counts=[0]*32
    for _ in range(n):
        rng^=rng>>12;rng^=(rng<<25)&mask;rng^=rng>>27;rng&=mask
        u=((rng*2685821657736338717)&mask)>>32
        label=(3 if u>=1<<31 else 0) if bell else 2
        counts[label]+=1;h=((h^label)*1099511628211)&mask
    return rng,h,counts
def check_slot(s,bell,done):
    assert s['done']==done and (s['rng'],s['hash'],s['counts'])==oracle(done,bell)
def run(disk,state_path,out,firmware,vars_template):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='nx11-jobs-') as td:
        root=Path(td);state=root/'state.raw';shutil.copyfile(state_path,state);virgin=state.read_bytes();assert not any(virgin[FIRST*512:END*512])
        vm=VM(root,disk,state,firmware,vars_template,'jobs-boot1',out)
        try:
            vm.wait('NX02:FRAMEBUFFER_DONE');after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after)
            after=len(vm.text());vm.key('p');vm.wait('NX02:PAUSED',after=after)
            vm.terminal('create /a.nq','NX02:FILE_OK:CREATE');terminal_source(vm,'write /a.nq '+SRC1,'NX02:FILE_OK:WRITE')
            vm.terminal('create /b.nq','NX02:FILE_OK:CREATE');terminal_source(vm,'write /b.nq '+SRC2,'NX02:FILE_OK:WRITE')
            vm.terminal('submit /a.nq',f'NX02:DYNAMIC_SUBMITTED:1:{fnv(SRC1.encode())}:10003')
            vm.terminal('submit /b.nq',f'NX02:DYNAMIC_SUBMITTED:2:{fnv(SRC2.encode())}:12001')
            vm.terminal('submit /b.nq','NX02:DYNAMIC_FULL')
            vm.terminal('jobs-step','NX02:DYNAMIC_BATCH:1:4096:10003:1')
            vm.terminal('jobs-step','NX02:DYNAMIC_BATCH:2:4096:12001:1')
            # Submitted source remains original after file mutation.
            vm.terminal('write /a.nq changed-source','NX02:FILE_OK:WRITE')
        finally:vm.close()
        first=state.read_bytes();seq,bank,last,slots=banks(first);assert last==2 and len(slots)==2
        assert first[:512]==virgin[:512] and first[END*512:]==virgin[END*512:]
        assert slots[0]['source']==SRC1 and slots[1]['source']==SRC2
        check_slot(slots[0],True,4096);check_slot(slots[1],False,4096)
        vm=VM(root,disk,state,firmware,vars_template,'jobs-boot2',out)
        try:
            vm.wait(f'NX11:DYNAMIC_PERSIST_MOUNT:{seq}:2:2')
            _,h1,c1=oracle(10003,True);_,h2,c2=oracle(12001,False)
            vm.wait(f'NX02:DYNAMIC_DONE:1:{h1}');vm.wait(f'NX02:DYNAMIC_DONE:2:{h2}')
            vm.wait('NX02:FRAMEBUFFER_DONE');after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after)
            vm.terminal('result 1',f'NX02:DYNAMIC_RESULT:1:{fnv(SRC1.encode())}:2:10003:{h1}:4:'+':'.join(map(str,c1[:4])))
            vm.terminal('result 2',f'NX02:DYNAMIC_RESULT:2:{fnv(SRC2.encode())}:2:12001:{h2}:4:'+':'.join(map(str,c2[:4])))
            vm.terminal('submit /a.nq','NX02:DYNAMIC_SOURCE_REFUSED')
            after=len(vm.text());vm.key('p');vm.wait('NX02:PAUSED',after=after)
            vm.terminal('submit /b.nq',f'NX02:DYNAMIC_SUBMITTED:3:{fnv(SRC2.encode())}:12001')
            vm.terminal('result 1','NX02:DYNAMIC_RESULT_REFUSED')
            vm.terminal('jobs-step','NX02:DYNAMIC_BATCH:3:4096:12001:1')
            vm.terminal('cancel 3','NX02:DYNAMIC_CANCELLED:3')
            vm.terminal('result 3','NX02:DYNAMIC_RESULT_REFUSED')
        finally:vm.close()
        second=state.read_bytes();seq2,bank2,last2,slots2=banks(second);assert last2==3 and seq2>seq
        assert second[3*512:FIRST*512]==first[3*512:FIRST*512] and second[END*512:]==first[END*512:]
        assert slots2[0]['id']==3 and slots2[0]['state']==3;check_slot(slots2[0],False,4096)
        assert slots2[1]['id']==2 and slots2[1]['state']==2;check_slot(slots2[1],False,12001)
        vm=VM(root,disk,state,firmware,vars_template,'jobs-boot3',out)
        try:
            vm.wait(f'NX11:DYNAMIC_PERSIST_MOUNT:{seq2}:3:4');vm.wait('NX02:FRAMEBUFFER_DONE');after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after)
            vm.terminal('result 3','NX02:DYNAMIC_RESULT_REFUSED')
            _,h2,c2=oracle(12001,False);vm.terminal('result 2',f'NX02:DYNAMIC_RESULT:2:{fnv(SRC2.encode())}:2:12001:{h2}:4:'+':'.join(map(str,c2[:4])))
        finally:vm.close()
        third=state.read_bytes();assert third[FIRST*512:END*512]==second[FIRST*512:END*512]
        # CRC-valid but semantically wrong progress hash must fail without writes.
        tamper=bytearray(third);offset=(FIRST+17*bank2)*512
        h=bytearray(tamper[offset:offset+512]);p=bytearray(tamper[offset+512:offset+17*512]);p[48+PROGRESS+64]^=1
        struct.pack_into('<I',h,28,zlib.crc32(p));h[32:36]=b'\0'*4;struct.pack_into('<I',h,32,zlib.crc32(h))
        tamper[offset:offset+512]=h;tamper[offset+512:offset+17*512]=p;state.write_bytes(tamper)
        vm=VM(root,disk,state,firmware,vars_template,'jobs-tampered',out)
        try:
            vm.wait('NX11:DYNAMIC_PERSIST_REFUSED:-12');vm.wait('NX02:FRAMEBUFFER_DONE');after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after)
            vm.terminal('jobs','NX11:DYNAMIC_OFFLINE')
        finally:vm.close()
        assert state.read_bytes()[FIRST*512:END*512]==tamper[FIRST*512:END*512]
    receipt={"status":"pass","actual_QEMU":True,"cold_active_prefix_replay_batches":2,"exact_resumed_targets":[10003,12001],"cancelled_prefix_replay":4096,"cold_cancelled_result_refused":True,"source_snapshot_survives_file_change":True,"CRC_valid_semantic_tamper_refused":True,"legacy_and_FS2_FS3_bytes_preserved_after_queue_only_ops":True}
    (out/'persist-jobs-acceptance.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('disk',type=Path);p.add_argument('state',type=Path);p.add_argument('out',type=Path);p.add_argument('--firmware',type=Path,default=Path('/usr/share/OVMF/OVMF_CODE_4M.fd'));p.add_argument('--vars',type=Path,default=Path('/usr/share/OVMF/OVMF_VARS_4M.fd'));a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars)

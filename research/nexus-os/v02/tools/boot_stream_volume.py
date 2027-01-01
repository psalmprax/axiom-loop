"""Actual R11 native FS3, GUI byte paging, file submission and QEC proof."""
import argparse, hashlib,json,shutil,tempfile,time,struct,zlib
from pathlib import Path
from boot_v02 import VM,fnv,shell_ppm,expected_file_job
FIXTURE=bytes(32+(i*17)%95 for i in range(65536))
def bank(raw,which):
    start=(1024+33*which)*512;h=raw[start:start+512];p=raw[start+512:start+33*512]
    if h[:8]!=b'NXFSv003':return None
    ver,b,seq,n,c,hc=struct.unpack_from('<IIQIII',h,8)
    if (ver,b,n)!=(3,which,16384) or not seq or (seq-1)%2!=which or any(h[36:]) or c!=zlib.crc32(p) or hc!=zlib.crc32(h[:32]+b'\0'*4+h[36:]):return None
    files={}
    for i in range(128):
        r=p[i*128:(i+1)*128];n,kind,extent,flag,size,crc=struct.unpack_from('<BBBBII',r)
        if not n:assert not any(r);continue
        name=r[16:16+n].decode('ascii');assert n<=80 and kind<=1 and extent<=1 and not flag and size<=65536 and not any(r[12:16]) and not any(r[16+n:96]) and name not in files
        if kind:assert not size and not crc;files[name]=None
        else:
            a=(1090+128*(i*2+extent))*512;data=raw[a:a+size];pad=raw[a+size:a+((size+511)//512)*512]
            assert not any(pad) and zlib.crc32(data)==crc and hashlib.sha256(data).digest()==r[96:];files[name]=data
    return seq,files

def run(disk,state_path,out,firmware,vars_template):
    out.mkdir(parents=True,exist_ok=True);pages=[]
    with tempfile.TemporaryDirectory(prefix='nx11fs-') as td:
        root=Path(td);state=root/'state.raw';shutil.copyfile(state_path,state);virgin=state.read_bytes();assert not any(virgin[1024*512:33858*512]);vm=VM(root,disk,state,firmware,vars_template,'fs3-boot1',out)
        try:
            vm.wait('NX02:FRAMEBUFFER_DONE');old=state.read_bytes();after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after)
            vm.terminal('v3mount','NX11:FS3_OK:MOUNT',timeout=300);vm.terminal('v3mkdir /lab','NX11:FS3_OK:MKDIR');vm.terminal('v3fixture /lab/data.txt','NX11:FS3_OK:FIXTURE')
            vm.terminal('v3stat /lab/data.txt','NX11:FS3_STAT:0:65536:');vm.terminal('v3read /lab/data.txt 65000',f'NX11:FS3_READ:65000:536:{fnv(FIXTURE[65000:])}')
            vm.terminal('v3run /lab/data.txt','NX02:SOURCE_REFUSED');vm.terminal('v3stage /lab/zstage.txt 6','NX11:FS3_TOKEN:2');vm.terminal('v3chunk 2 3 def','NX11:FS3_OK:CHUNK');vm.terminal('v3commit 2','NX11:FS3_REFUSED:COMMIT');vm.terminal('v3chunk 2 3 xxx','NX11:FS3_REFUSED:CHUNK');vm.terminal('v3chunk 2 0 abc','NX11:FS3_OK:CHUNK');vm.terminal('v3commit 2','NX11:FS3_OK:COMMIT');vm.terminal('v3replace /lab/zstage.txt 4','NX11:FS3_TOKEN:3');vm.terminal('v3chunkhex 3 0 00zz','NX11:FS3_REFUSED:CHUNK');vm.terminal('v3chunkhex 3 0 006162ff','NX11:FS3_OK:CHUNK');vm.terminal('v3commit 3','NX11:FS3_OK:COMMIT');vm.terminal('v3example /lab/sample.nq','NX11:FS3_OK:CREATE')
            vm.terminal('v3circuit-example /lab/model.qec','NX11:FS3_OK:CIRCUIT_EXAMPLE')
            expect='NX11:QECCIRCUIT_DONE:3:12:2:1:12:72:8:8:54210:2003764205206896640:9111:17474744432275226624:224:224:4789515317013608167:5491087290121081145'
            vm.terminal('v3qeccircuit /lab/model.qec',expect);time.sleep(.4);pages.append(shell_ppm(vm.shot('desktop-r11-circuit-qec'),'r11-circuit-qec'))
            vm.terminal('v3qeccircuit /lab/data.txt','NX11:QECCIRCUIT_REFUSED');after=len(vm.text());vm.key('p');vm.wait('NX02:PAUSED',after=after)
            after=len(vm.text());vm.key('6');vm.wait('NX02:SHELL_OPEN:5',after=after)
            def click(x,y,marker):
                off=len(vm.text());vm.mouse(1920,1080,x,y);vm.wait(marker,after=off);time.sleep(.3)
            click(1432,153,'NX10:EXPLORER_VOLUME:1');click(1432,153,'NX10:EXPLORER_VOLUME:2');click(600,333,'NX02:FILE_SELECTED:0');click(1249,900,'NX10:EXPLORER_PATH:/lab')
            click(600,333,'NX02:FILE_SELECTED:0');vm.wait(f'NX11:FS3_PREVIEW:0:127:{fnv(FIXTURE[:127])}')
            # Native client geometry: (230+8,75+54,1320-16,865-62), preview fixed action row.
            click(1180,450,f'NX11:FS3_PREVIEW:127:127:{fnv(FIXTURE[127:254])}');pages.append(shell_ppm(vm.shot('desktop-r11-stream-volume'),'r11-stream-volume'))
            click(600,481,'NX02:FILE_SELECTED:2');click(1140,900,'NX02:DYNAMIC_SUBMITTED:1:');vm.wait('NX02:SHELL_OPEN:2');time.sleep(.4);pages.append(shell_ppm(vm.shot('desktop-r11-task-manager'),'r11-task-manager'))
            after=len(vm.text());vm.key('p');vm.wait('NX02:RESUMED',after=after);vm.wait('NX02:DYNAMIC_DONE:1:9892722793334092319')
            after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after);vm.terminal('result 1','NX02:DYNAMIC_RESULT:1:');vm.terminal('v3rename /lab /saved','NX11:FS3_OK:RENAME')
        finally:vm.close()
        first=state.read_bytes();seq,files=max(v for b in range(2) if (v:=bank(first,b)));assert sorted(files)==['/saved','/saved/data.txt','/saved/model.qec','/saved/sample.nq','/saved/zstage.txt'] and files['/saved/data.txt']==FIXTURE and files['/saved']==None and files['/saved/zstage.txt']==b'\x00ab\xff'
        assert first[:512]==virgin[:512] and first[3*512:167*512]==old[3*512:167*512] and first[201*512:1024*512]==virgin[201*512:1024*512] and first[33858*512:]==virgin[33858*512:]
        vm=VM(root,disk,state,firmware,vars_template,'fs3-boot2',out)
        try:
            vm.wait('NX02:FRAMEBUFFER_DONE');after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after);vm.terminal('v3mount','NX11:FS3_OK:MOUNT',timeout=300);vm.terminal('v3read /saved/data.txt 65000',f'NX11:FS3_READ:65000:536:{fnv(FIXTURE[65000:])}');vm.terminal('v3qeccircuit /saved/model.qec',expect)
        finally:vm.close()
        final=state.read_bytes();assert final[1024*512:33858*512]==first[1024*512:33858*512] and final[167*512:201*512]==first[167*512:201*512]
    receipt={'status':'pass','actual_QEMU':True,'exact_65536_byte_payload_sha256':hashlib.sha256(FIXTURE).hexdigest(),'independent_extent_bank_reconstruction':True,'cold_persistence':True,'generation':seq,'entries':sorted(files),'graphical_chunk_preview':True,'graphical_queue_submission':True,'native_exact_QEC_circuit':True,'screen_captures':pages};(out/'stream-volume-acceptance.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('disk',type=Path);p.add_argument('state',type=Path);p.add_argument('out',type=Path);p.add_argument('--firmware',type=Path,default=Path('/usr/share/OVMF/OVMF_CODE_4M.fd'));p.add_argument('--vars',type=Path,default=Path('/usr/share/OVMF/OVMF_VARS_4M.fd'));a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars)

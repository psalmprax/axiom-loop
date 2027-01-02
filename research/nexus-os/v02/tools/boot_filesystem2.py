"""Actual cold hierarchical volume/Explorer/control replay on separate QEMU disk."""
import argparse,hashlib,json,shutil,tempfile,time,struct,zlib
from pathlib import Path
from boot_v02 import VM,fnv,shell_ppm,expected_file_job

def banks(raw):
    found=[]
    for bank in range(2):
        a=(37+65*bank)*512;h=raw[a:a+512];data=raw[a+512:a+65*512]
        # independent disk oracle: exact metadata, CRC and records
        if h[:8]!=b'NXFSv002':continue
        version,which,seq,length,crc,hcrc=struct.unpack_from('<IIQIII',h,8)
        if (version,which,length)!=(2,bank,32768) or zlib.crc32(data)!=crc or zlib.crc32(h[:32]+b'\0'*4+h[36:])!=hcrc:continue
        files={}
        for i in range(32):
            rec=data[1024*i:1024*(i+1)];n=rec[0]
            if not n:assert not any(rec);continue
            size=struct.unpack_from('<H',rec,2)[0];name=rec[4:4+n].decode('ascii');files[name]=(rec[1],rec[64:64+size])
        found.append((seq,files))
    assert found
    return max(found,key=lambda v:v[0])

def run(disk,state_path,out,firmware,vars_template):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='nx10-') as td:
        root=Path(td);state=root/'state.raw';shutil.copyfile(state_path,state)
        virgin=state.read_bytes();assert not any(virgin[37*512:167*512])
        vm=VM(root,disk,state,firmware,vars_template,'fs2-boot1',out)
        pages=[]
        try:
            vm.wait('NX02:FRAMEBUFFER_DONE');legacy=state.read_bytes()[3*512:37*512]
            offset=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=offset)
            vm.terminal('v2mount','NX10:FS2_OK:MOUNT')
            vm.terminal('v2mkdir /project','NX10:FS2_OK:MKDIR')
            vm.terminal('v2mkdir /project/sub','NX10:FS2_OK:MKDIR')
            vm.terminal('v2create /project/notes.txt original','NX10:FS2_OK:CREATE')
            vm.terminal('v2control /project/sub/sum.nq','NX10:FS2_OK:CREATE')
            vm.terminal('v2example /project/sub/sample.nq','NX10:FS2_OK:CREATE')
            vm.terminal('v2call /project/sub/sum.nq 6','NX10:CONTROL_DONE:1:14:6');time.sleep(.4);pages.append(shell_ppm(vm.shot('desktop-r10-control'),'r10-control'))
            vm.terminal('v2call /project/sub/sum.nq 4','NX10:CONTROL_DONE:1:7:4')
            vm.terminal('v2call /project/sub/sum.nq 65','NX10:CONTROL_REFUSED')
            marker,counts,_,_=expected_file_job();after=len(vm.text());text=vm.terminal('v2run /project/sub/sample.nq',counts);assert marker in text[after:] and 'NX10:VOL2_OPT_VOLATILE' in text[after:]
            vm.terminal('v2qec-example /project/sub/model.qec','NX10:FS2_OK:QEC_EXAMPLE')
            vm.terminal('v2qecmodel /project/sub/model.qec','NX10:QECMODEL_DONE:1024:16:0:10010:0:5182:4185:12288:9555199239802831278:15567473145155401509');time.sleep(.4);pages.append(shell_ppm(vm.shot('desktop-r10-qec-model'),'r10-qec-model'))
            vm.terminal('v2delete /project/sub/model.qec','NX10:FS2_OK:DELETE')
            offset=len(vm.text());vm.key('p');vm.wait('NX02:PAUSED',after=offset)
            vm.terminal('v2submit /project/sub/sample.nq','NX02:DYNAMIC_SUBMITTED:1:')
            vm.terminal('v2submit /project/sub/sample.nq','NX02:DYNAMIC_SUBMITTED:2:')
            vm.terminal('v2submit /project/sub/sample.nq','NX02:DYNAMIC_FULL')
            vm.terminal('cancel 1','NX02:DYNAMIC_CANCELLED:1')
            vm.terminal('v2submit /project/sub/sample.nq','NX02:DYNAMIC_SUBMITTED:3:')
            vm.terminal('result 1','NX02:DYNAMIC_RESULT_REFUSED')
            offset=len(vm.text());vm.key('p');vm.wait('NX02:RESUMED',after=offset)
            vm.wait('NX02:DYNAMIC_DONE:2:',after=offset);vm.wait('NX02:DYNAMIC_DONE:3:',after=offset)
            for jid in (2,3):
                off=len(vm.text());vm.terminal(f'result {jid}',f'NX02:DYNAMIC_RESULT:{jid}:')
                match=vm.wait_line(r'NX02:DYNAMIC_RESULT:'+str(jid)+r':(\d+):3:4096:(\d+):8:([0-9:]+)',after=off)
                assert int(match[2])==9892722793334092319 and list(map(int,match[3].split(':')))==[2102,0,0,0,0,1994,0,0]
            time.sleep(.4);pages.append(shell_ppm(vm.shot('desktop-r10-dynamic-queue'),'r10-dynamic-queue'))
            vm.terminal('v2mkdir /missing/orphan','NX10:FS2_REFUSED:MKDIR')
            vm.terminal('v2delete /project','NX10:FS2_REFUSED:DELETE')
            vm.terminal('v2create /.nexus-opt stolen','NX10:FS2_REFUSED:CREATE')
            vm.terminal('v2ls /project','NX10:FS2_LIST:2')
            after=len(vm.text());vm.key('6');vm.wait('NX02:SHELL_OPEN:5',after=after)
            def click(x,y,marker):
                after=len(vm.text());vm.mouse(1920,1080,x,y);vm.wait(marker,after=after);time.sleep(.4)
            click(1432,153,'NX10:EXPLORER_VOLUME:1')
            click(600,333,'NX02:FILE_SELECTED:0');click(1249,900,'NX10:EXPLORER_PATH:/project')
            pages.append(shell_ppm(vm.shot('desktop-fs2-explorer'),'fs2-explorer'))
            after=len(vm.text());vm.key('f3');vm.wait('NX10:EXPLORER_SEARCH',after=after)
            for c in 'notes':vm.key(c);time.sleep(.13)
            after=len(vm.text());vm.key('ret');vm.wait('NX10:EXPLORER_QUERY:notes',after=after)
            time.sleep(.4);pages.append(shell_ppm(vm.shot('desktop-fs2-search'),'fs2-search'))
            click(600,333,'NX02:FILE_SELECTED:0');click(1357,900,'NX02:EDITOR_OPEN');vm.key('end');time.sleep(.2);vm.key('z');time.sleep(.15);after=len(vm.text());vm.key('ret');vm.wait('NX02:FILE_OK:EDIT',after=after)
            vm.terminal('v2read /project/notes.txt',f'NX10:FS2_READ:9:{fnv(b"originalz")}')
            vm.terminal('v2rename /project /saved','NX10:FS2_OK:RENAME')
            vm.terminal('v2read /project/notes.txt','NX10:FS2_REFUSED:READ')
            vm.terminal('v2read /saved/notes.txt',f'NX10:FS2_READ:9:{fnv(b"originalz")}')
        finally:vm.close()
        first=state.read_bytes();seq,entries=banks(first)
        assert sorted(entries)==['/saved','/saved/notes.txt','/saved/sub','/saved/sub/sample.nq','/saved/sub/sum.nq']
        assert entries['/saved/notes.txt']==(0,b'originalz') and entries['/saved'][0]==1
        assert first[:512]==virgin[:512] and first[3*512:37*512]==legacy and first[201*512:]==virgin[201*512:] and any(first[167*512:201*512])
        vm=VM(root,disk,state,firmware,vars_template,'fs2-boot2',out)
        try:
            vm.wait('NX02:FRAMEBUFFER_DONE');after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after)
            vm.terminal('v2mount','NX10:FS2_OK:MOUNT')
            vm.terminal('v2read /saved/notes.txt',f'NX10:FS2_READ:9:{fnv(b"originalz")}')
            vm.terminal('v2call /saved/sub/sum.nq 6','NX10:CONTROL_DONE:1:14:6')
            vm.terminal('v2ls /saved/sub','NX10:FS2_LIST:2')
        finally:vm.close()
        last=state.read_bytes();assert banks(last)==(seq,entries) and last[37*512:167*512]==first[37*512:167*512] and last[3*512:37*512]==legacy and last[167*512:201*512]==first[167*512:201*512]
    receipt={'status':'passed','actual_QEMU':True,'native_control_results':[14,7],'native_control_bound_refusal':True,'native_nested_ring3_execution':True,'native_exact_QEC_model':True,'native_dynamic_queue_lifecycle':True,'legacy_volume_unchanged':True,'cold_persistence':True,'directory_subtree_rename':True,'directory_nonempty_and_missing_parent_refused':True,'direct_Explorer_search_edit':True,'generation':seq,'entries':sorted(entries),'screen_captures':pages}
    (out/'native-fs2-acceptance.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('disk',type=Path);p.add_argument('state',type=Path);p.add_argument('out',type=Path);p.add_argument('--firmware',type=Path,default=Path('/usr/share/OVMF/OVMF_CODE_4M.fd'));p.add_argument('--vars',type=Path,default=Path('/usr/share/OVMF/OVMF_VARS_4M.fd'));a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars)

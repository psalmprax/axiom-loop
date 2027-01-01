"""Actual hosted QEMU acceptance: ring 3, input, graphics, cold checkpoint recovery."""
import argparse
import hashlib
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import zlib

MARKERS=('NEXUS:EFI_ENTRY','NEXUS:EXIT_BOOT_SERVICES_OK','NEXUS:ALLOCATOR_PASS','NX02:OWN_CR3','NX02:IDT_PIT_READY','NX02:RING3_KERNEL_READ_BLOCKED','NX02:RING3_NX_BLOCKED','NX02:RUST_SPARSE_RING3_PASS','NX02:ISOLATED_USER_JOBS','NX02:PS2_MOUSE_READY','NX02:JOURNAL_READY','NX02:TIMER_TICK','NX02:DESKTOP_READY','NX02:ALL_JOBS_DONE','NX02:FRAMEBUFFER_DONE')

def ppm(path, page="overview", *, require_hd=True):
    with path.open('rb') as f:
        if f.readline().strip()!=b'P6':raise RuntimeError('invalid PPM')
        width,height=map(int,f.readline().split())
        if f.readline().strip()!=b'255' or not 640<=width<=16384 or not 400<=height<=16384:raise RuntimeError('invalid graphics mode')
        data=f.read()
        if len(data)!=width*height*3:raise RuntimeError('PPM payload')
    if require_hd and (width<1600 or height<900 or width*9!=height*16):raise RuntimeError(f'expected native 16:9 HD+ mode, got {width}x{height}')
    # Match the guest viewport; check actual dense visual regions not just two pixels.
    vw=min(width,height*1920//1080);vh=min(height,width*1080//1920);vx=(width-vw)//2;vy=(height-vh)//2
    def px(x,y):
        x=vx+x*vw//1920;y=vy+y*vh//1080;off=3*(y*width+x);return tuple(data[off:off+3])
    def region(x0,y0,x1,y1):return Counter(px(x,y) for y in range(y0,y1,5) for x in range(x0,x1,5))
    hist=region(300,170,1880,999); sidebar=region(20,180,260,510)
    if len(hist)<80 or len(sidebar)<30 or sum(hist.values())<20000:raise RuntimeError(f'blank or low-detail page {page}')
    if page!='console' and px(3,10)!=(16,26,42):raise RuntimeError(f'guest sidebar mismatch {page}: {px(3,10)}')
    chart=Counter(px(x,y) for y in range(440,665) for x in range(1320,1870))
    if page in ('overview','circuit','bell','phase') and (chart[(83,225,196)]<8 or chart[(185,169,255)]<1):raise RuntimeError(f'actual measurement bars/ideal markers missing: {page}')
    return {'width':width,'height':height,'page':page,'distinct_main_colors':len(hist),'distinct_sidebar_colors':len(sidebar),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

class VM:
    def __init__(self,root,disk,state,firmware,vars_template,tag,out):
        self.out=out;self.tag=tag;self.serial=out/f'{tag}-serial.log';self.serial.unlink(missing_ok=True);self.stderr=(out/f'{tag}-stderr.log').open('wb');self.qmp=root/f'{tag}.sock';self.vars=root/f'{tag}-vars.fd';shutil.copyfile(vars_template,self.vars)
        qemu=shutil.which('qemu-system-x86_64');assert qemu
        self.proc=subprocess.Popen([qemu,'-machine','pc,accel=tcg','-cpu','qemu64,+nx','-m','256','-smp','1','-display','none','-vga','std','-no-reboot','-no-shutdown','-net','none','-monitor','none','-serial',f'file:{self.serial.resolve()}','-qmp',f'unix:{self.qmp},server=on,wait=off','-drive',f'if=pflash,format=raw,unit=0,readonly=on,file={firmware}','-drive',f'if=pflash,format=raw,unit=1,file={self.vars}','-drive',f'if=ide,index=0,format=raw,file={disk.resolve()},snapshot=on','-drive',f'if=ide,index=1,format=raw,file={state.resolve()}','-boot','order=c'],stdout=subprocess.DEVNULL,stderr=self.stderr)
        self.sock=None
    def text(self):return self.serial.read_text(errors='replace') if self.serial.exists() else ''
    def wait(self,marker,timeout=100,after=0):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            text=self.text()
            if marker in text[after:]:return text
            if self.proc.poll() is not None:raise RuntimeError(f'VM exited: {text[-1200:]}')
            time.sleep(.15)
        raise RuntimeError(f'missing marker {marker}: {self.text()[-1500:]}')
    def command(self,name,arguments=None):
        if self.sock is None:
            self.sock=socket.socket(socket.AF_UNIX);self.sock.settimeout(10);self.sock.connect(str(self.qmp));self.stream=self.sock.makefile('rwb');json.loads(self.stream.readline());self.command('qmp_capabilities')
        obj={'execute':name,'id':name}
        if arguments is not None:obj['arguments']=arguments
        self.stream.write(json.dumps(obj).encode()+b'\n');self.stream.flush()
        while True:
            line=self.stream.readline()
            if not line:raise RuntimeError('QMP disconnected')
            reply=json.loads(line)
            if reply.get('id')==name:
                if 'error'in reply:raise RuntimeError(str(reply['error']))
                return reply
    def shot(self,name):
        path=self.out/f'{name}.ppm';self.command('screendump',{'filename':str(path.resolve())});return path
    def key(self,key):self.command('send-key',{'keys':[{'type':'qcode','data':key}],'hold-time':80})
    def mouse(self,width,height):
        # Move to the origin by saturation, then enter the overview button.
        def move(dx,dy):
            self.command('input-send-event',{'events':[{'type':'rel','data':{'axis':'x','value':dx}},{'type':'rel','data':{'axis':'y','value':dy}}]})
            time.sleep(.06)
        for _ in range(25):move(-100,-100)
        vw=min(width,height*1920//1080);vh=min(height,width*1080//1920)
        dx=(width-vw)//2+100*vw//1920;dy=(height-vh)//2+215*vh//1080
        while dx or dy:
            x=min(100,dx);y=min(100,dy);move(x,y);dx-=x;dy-=y
        self.command('input-send-event',{'events':[{'type':'btn','data':{'down':True,'button':'left'}}]})
        time.sleep(.1);self.command('input-send-event',{'events':[{'type':'btn','data':{'down':False,'button':'left'}}]})
    def close(self):
        if self.sock:self.stream.close();self.sock.close()
        self.proc.terminate()
        try:self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
        self.stderr.close()

def jobs(text,reference):
    found={}
    for i,done,c0,c1,hashv,exp in re.findall(r'NX02:JOB_DONE:(\d+):(\d+):(\d+):(\d+):(\d+):(\d+)',text):found[int(i)]=list(map(int,(done,c0,c1,hashv,exp)))
    full={}
    for i,n,raw in re.findall(r'NX02:COUNTS:(\d+):(\d+)((?::\d+)+)',text):
        values=list(map(int,raw[1:].split(':')));assert len(values)==int(n);full[int(i)]=values
    for i,r in enumerate(reference['examples']):
        assert full.get(i)==r['counts'],f'full native distribution mismatch: {i}: {full}'
        expected=[r['shots'],r['counts'][0],r['counts'][1],r['fnv64'],r['probability_exponent']]
        if found.get(i)!=expected:raise RuntimeError(f'job {i} native/reference mismatch: {found} != {expected}')
    return found

def run(disk,state_path,reference_path,out,firmware,vars_template):
    out.mkdir(parents=True,exist_ok=True);reference=json.loads(reference_path.read_text())
    with tempfile.TemporaryDirectory(prefix='nx02-') as td:
        root=Path(td);state=root/'journal.raw';shutil.copyfile(state_path,state)
        vm=VM(root,disk,state,firmware,vars_template,'boot1',out)
        try:
            text=vm.wait('NX02:FRAMEBUFFER_DONE');positions=[text.index(m) for m in MARKERS];assert positions==sorted(positions)
            result=jobs(text,reference);graphics=ppm(vm.shot('desktop-overview'));pages=[graphics]
            assert f"NX02:GOP:{graphics['width']}:{graphics['height']}" in text
            assert 'NX02:CHECKPOINT_SAVED:1:250000' in text and 'NX02:CHECKPOINT_FAILED' not in text, text
            def capture(key,marker,page):
                after=len(vm.text());vm.key(key);vm.wait(marker,after=after);time.sleep(.6);pages.append(ppm(vm.shot('desktop-'+page),page))
            capture('2','NX02:VIEW:1','circuit');capture('b','NX02:JOB_VIEW:1','bell');capture('c','NX02:JOB_VIEW:2','phase')
            capture('3','NX02:VIEW:2','queue');capture('4','NX02:VIEW:3','system');capture('5','NX02:VIEW:4','terminal');capture('t','NX02:WINDOW_OPEN','console')
            assert len({p['sha256'] for p in pages})==len(pages), 'different views must produce distinct actual framebuffers'
            after=len(vm.text());vm.key('esc');vm.wait('NX02:WINDOW_CLOSED',after=after)
            after=len(vm.text());vm.key('p');vm.wait('NX02:PAUSED',after=after)
            after=len(vm.text());vm.key('p');vm.wait('NX02:RESUMED',after=after)
            after=len(vm.text());vm.mouse(graphics['width'],graphics['height']);vm.wait('NX02:MOUSE_CLICK',after=after);vm.wait('NX02:VIEW:0',after=after)
            after=len(vm.text());vm.key('s');vm.wait('NX02:CHECKPOINT_SAVED:2:250000',after=after)
        finally:vm.close()
        # Corrupt the latest slot and prove that the older CRC-valid checkpoint recovers.
        data=bytearray(state.read_bytes());assert struct.unpack_from('<Q',data,512+16)[0]==1 and struct.unpack_from('<Q',data,1024+16)[0]==2
        for offset in (512,1024):
            rec=bytearray(data[offset:offset+512]);crc=struct.unpack_from('<I',rec,84)[0];struct.pack_into('<I',rec,84,0);assert zlib.crc32(rec)&0xffffffff==crc
        data[1024+120]^=1;state.write_bytes(data)
        vm=VM(root,disk,state,firmware,vars_template,'boot2',out)
        try:
            text=vm.wait('NX02:FRAMEBUFFER_DONE');assert 'NX02:RECOVERED:1:250000' in text;again=jobs(text,reference);assert again==result
            pages.append(ppm(vm.shot('desktop-recovered'),'recovered'))
        finally:vm.close()
        # The CRC is not an authenticity certificate. Forge a valid CRC over a
        # semantically false latest-slot hash and verify replay rejects it.
        data=bytearray(state.read_bytes());assert struct.unpack_from('<Q',data,512+16)[0]==1 and struct.unpack_from('<Q',data,1024+16)[0]==2
        rec=bytearray(data[1024:1536]);struct.pack_into('<Q',rec,48,struct.unpack_from('<Q',rec,48)[0]^1)
        struct.pack_into('<I',rec,84,0);struct.pack_into('<I',rec,84,zlib.crc32(rec)&0xffffffff)
        data[1024:1536]=rec;state.write_bytes(data)
        vm=VM(root,disk,state,firmware,vars_template,'boot3',out)
        try:
            text=vm.wait('NX02:FRAMEBUFFER_DONE');assert 'NX02:RECOVERED:1:250000' in text;assert jobs(text,reference)==result
        finally:vm.close()
        receipt={'status':'passed','emulator':'QEMU TCG pc/OVMF','actual_vmware':False,'native_scope':'ring3 dense and bounded sparse mathematical pilot, not complete V4','native_rust_sparse_probe':True,'graphics':graphics,'actual_page_captures':pages,'full_distribution_match':True,'semantic_mouse_navigation':True,'pause_resume':True,'kernel_markers':list(MARKERS),'native_jobs':result,'keyboard_navigation':True,'mouse_click':True,'console_open_close':True,'checkpoint_save':True,'checkpoint_corruption_fallback_and_cold_restart':True,'checkpoint_crc_valid_semantic_tamper_rejected':True,'kernel_fault_probes':2,'physical_gpu':False,'physical_qpu':False,'native_cpython':False}
        (out/'native-acceptance.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('disk',type=Path);p.add_argument('state',type=Path);p.add_argument('reference',type=Path);p.add_argument('out',type=Path);p.add_argument('--firmware',type=Path,default=Path('/usr/share/OVMF/OVMF_CODE_4M.fd'));p.add_argument('--vars',type=Path,default=Path('/usr/share/OVMF/OVMF_VARS_4M.fd'));a=p.parse_args();run(a.disk,a.state,a.reference,a.out,a.firmware,a.vars)

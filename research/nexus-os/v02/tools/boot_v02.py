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

MARKERS=('NEXUS:EFI_ENTRY','NEXUS:EXIT_BOOT_SERVICES_OK','NEXUS:ALLOCATOR_PASS','NX02:OWN_CR3','NX02:IDT_PIT_READY','NX02:RING3_KERNEL_READ_BLOCKED','NX02:RING3_NX_BLOCKED','NX02:RUST_SPARSE_RING3_PASS','NX02:RUST_KERNEL_POLICY_PASS','NX02:ISOLATED_USER_JOBS','NX02:PS2_MOUSE_READY','NX02:JOURNAL_READY','NX02:INVALID_EXEC_REFUSED','NX02:RUST_QEC_TERMINAL_PASS','NX02:RUST_FS_MOUNT_PASS','NX02:FS_NEGATIVE_PASS','NX02:TIMER_TICK','NX02:DESKTOP_READY','NX02:ALL_JOBS_DONE','NX02:FRAMEBUFFER_DONE')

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

def shell_ppm(path,page):
    with path.open('rb') as f:
        assert f.readline().strip()==b'P6';w,h=map(int,f.readline().split());assert f.readline().strip()==b'255';data=f.read()
    assert w>=1600 and h>=900 and w*9==h*16 and len(data)==w*h*3
    def px(x,y):
        x=x*w//1920;y=y*h//1080;off=3*(y*w+x);return tuple(data[off:off+3])
    assert px(3,10)==(17,29,47), (page,px(3,10))
    hist=Counter(px(x,y) for y in range(60,980,7) for x in range(10,1910,7));dock=Counter(px(x,y) for y in range(1000,1066,2) for x in range(696,1224,3))
    assert len(hist)>300 and len(dock)>30, (page,len(hist),len(dock))
    if page=='shell-launcher':assert hist[(25,40,61)]>200, (page,hist[(25,40,61)])
    if page not in ('shell-home','shell-launcher'):assert hist[(42,61,84)]>100, (page,hist[(42,61,84)])
    return {'width':w,'height':h,'page':page,'distinct_main_colors':len(hist),'distinct_dock_colors':len(dock),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

class VM:
    def __init__(self,root,disk,state,firmware,vars_template,tag,out,bridge=None,net_fd=None,net_model="rtl8139",net_mac="52:54:00:11:22:33",vga="std"):
        self.out=out;self.tag=tag;self.serial=out/f'{tag}-serial.log';self.serial.unlink(missing_ok=True);self.stderr=(out/f'{tag}-stderr.log').open('wb');self.qmp=root/f'{tag}.sock';self.vars=root/f'{tag}-vars.fd';shutil.copyfile(vars_template,self.vars)
        if bridge is not None and Path(bridge).resolve()==self.qmp.resolve():raise ValueError('QMP and COM2 socket paths must be distinct')
        if vga not in ('std','vmware'):raise ValueError('unsupported display fixture')
        if net_model not in ('rtl8139','e1000','virtio-net-pci','vmxnet3'):raise ValueError('unapproved isolated test adapter')
        if net_mac not in ('52:54:00:11:22:33','52:54:00:44:55:66'):raise ValueError('unapproved isolated test MAC')
        qemu=shutil.which('qemu-system-x86_64');assert qemu
        self.proc=subprocess.Popen([qemu,'-machine','pc,accel=tcg','-cpu','qemu64,+nx','-m','256','-smp','1','-display','none','-vga',vga,'-no-reboot','-no-shutdown',*(['-net','none'] if net_fd is None else ['-netdev',f'socket,id=nqnet,fd={net_fd}','-device',f'{net_model},id=nqnic,netdev=nqnet,mac={net_mac}']),'-monitor','none','-serial',f'file:{self.serial.resolve()}',*(['-serial',f'unix:{bridge},server=on,wait=off'] if bridge else []),'-qmp',f'unix:{self.qmp},server=on,wait=off','-drive',f'if=pflash,format=raw,unit=0,readonly=on,file={firmware}','-drive',f'if=pflash,format=raw,unit=1,file={self.vars}','-drive',f'if=ide,index=0,format=raw,file={disk.resolve()},snapshot=on','-drive',f'if=ide,index=1,format=raw,file={state.resolve()}','-boot','order=c'],stdout=subprocess.DEVNULL,stderr=self.stderr,pass_fds=() if net_fd is None else (net_fd,))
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
    def wait_line(self,pattern,after=0,timeout=100):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            text=self.text()[after:];m=re.search(pattern+r'\r?\n',text)
            if m:return m
            if self.proc.poll() is not None:raise RuntimeError('VM exited while waiting for complete serial line')
            time.sleep(.15)
        raise RuntimeError(f'missing complete marker {pattern}: {self.text()[-1500:]}')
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
    def terminal(self,line,marker,timeout=100):
        after=len(self.text());self.key('ret');self.wait('NX02:COMMAND_READY',after=after)
        mapping={' ':'spc','/':'slash','.':'dot','-':'minus'}
        for c in line:
            self.key(mapping.get(c,c));time.sleep(.12)
        after=len(self.text());self.key('ret');return self.wait(marker,after=after,timeout=timeout)
    def _move(self,dx,dy,pause=.08):
        self.command('input-send-event',{'events':[{'type':'rel','data':{'axis':'x','value':dx}},{'type':'rel','data':{'axis':'y','value':dy}}]});time.sleep(pause)
    def move_to(self,width,height,logical_x,logical_y):
        for _ in range(25):self._move(-100,-100)
        vw=min(width,height*1920//1080);vh=min(height,width*1080//1920)
        dx=(width-vw)//2+logical_x*vw//1920;dy=(height-vh)//2+logical_y*vh//1080
        while dx or dy:
            x=min(100,dx);y=min(100,dy);self._move(x,y);dx-=x;dy-=y
        time.sleep(.2)
    def mouse_button(self,down):
        self.command('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}}]});time.sleep(.12)
    def mouse(self,width,height,logical_x=100,logical_y=215):
        self.move_to(width,height,logical_x,logical_y);self.mouse_button(True);self.mouse_button(False)
    def drag(self,width,height,x,y,dx,dy):
        self.move_to(width,height,x,y);self.mouse_button(True)
        dx=dx*width//1920;dy=dy*height//1080
        while dx or dy:
            vx=max(-40,min(40,dx));vy=max(-40,min(40,dy));self._move(vx,vy,.15);dx-=vx;dy-=vy
        self.mouse_button(False)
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

EXAMPLE=b'quantum fn sample()->bits[3]{ q=qubits[3](); H(q[0]); Z(q[2]); H(q[0]); X(q[1]); X(q[1]); H(q[0]); CX(q[0],q[2]); return measure(q);}'
NOTE=b'hello-world'
def fnv(data):
    h=14695981039346656037
    for b in data:h=((h^b)*1099511628211)&((1<<64)-1)
    return h

def expected_file_job():
    # Independent exact 3-wire |000> + |101> distribution, same finite grid.
    mask=(1<<64)-1;x=42;h=14695981039346656037;counts=[0]*8
    for _ in range(4096):
        x^=x>>12;x^=(x<<25)&mask;x^=x>>27
        label=5 if (((x*2685821657736338717)&mask)>>32)>=1<<31 else 0
        counts[label]+=1;h=((h^label)*1099511628211)&mask
    return f'NX02:APP_DONE:3:3:4096:{h}', 'NX02:APP_COUNTS:8:'+':'.join(map(str,counts)),h,counts

def disk_files(data):
    # Independent exact on-disk read-only oracle; not the Rust filesystem reader.
    banks=[]
    for bank,sector in enumerate((3,20)):
        h=bytearray(data[sector*512:(sector+1)*512]);payload=data[(sector+1)*512:(sector+17)*512]
        if h[:8]!=b'NXFSv001':continue
        version,idx,seq,length,pc,hc=struct.unpack_from('<IIQIII',h,8)
        struct.pack_into('<I',h,32,0)
        if version!=1 or idx!=bank or not seq or (seq-1)&1!=bank or length!=8192 or zlib.crc32(payload)!=pc or zlib.crc32(h)!=hc or any(h[36:]):continue
        files={};empty=False;prev=''
        for at in range(0,8192,1024):
            rec=payload[at:at+1024];n=rec[0];sz=struct.unpack_from('<H',rec,2)[0]
            if n==0:assert not any(rec);empty=True;continue
            assert not empty and n<=31 and sz<=960 and not rec[1] and not any(rec[4+n:64]) and not any(rec[64+sz:])
            name=rec[4:4+n].decode('ascii');assert re.fullmatch(r'[A-Za-z0-9._-]+',name) and name not in ('.','..') and name>prev;prev=name
            files['/'+name]=bytes(rec[64:64+sz])
        banks.append((seq,files))
    assert banks,'no valid Rust FS bank';return max(banks,key=lambda x:x[0])

def check_opt(raw,h):
    assert len(raw)==648
    magic,source,shots,result,version,source_len,decision,tests=struct.unpack_from('<QQQQIIII',raw)
    assert (magic,source,shots,result,version,source_len,decision,tests)==(0x4e584f5054303031,fnv(EXAMPLE),4096,h,1,len(EXAMPLE),1,2)
    assert struct.unpack_from('<Q',raw,640)[0]==fnv(raw[:640]) and any(raw[48:80])
    assert struct.unpack_from('<IIIIQ',raw,80)[:4]==(3,7,7,0)
    assert struct.unpack_from('<IIIIQ',raw,360)[:4]==(3,3,7,2)

def run(disk,state_path,reference_path,out,firmware,vars_template):
    out.mkdir(parents=True,exist_ok=True);reference=json.loads(reference_path.read_text())
    with tempfile.TemporaryDirectory(prefix='nx02-') as td:
        root=Path(td);state=root/'journal.raw';shutil.copyfile(state_path,state);virgin=state.read_bytes();assert not any(virgin[3*512:37*512]);app_marker,app_counts,app_hash,counts=expected_file_job()
        vm=VM(root,disk,state,firmware,vars_template,'boot1',out)
        try:
            text=vm.wait('NX02:FRAMEBUFFER_DONE');positions=[text.index(m) for m in MARKERS];assert positions==sorted(positions)
            result=jobs(text,reference);shell_pages=[shell_ppm(vm.shot('desktop-shell-home'),'shell-home')];width,height=shell_pages[0]['width'],shell_pages[0]['height']
            def shell_click(x,y,marker):
                after=len(vm.text());vm.mouse(width,height,x,y);seen=vm.wait(marker,after=after);time.sleep(.4);return seen[after:]
            shell_click(730,1030,'NX02:SHELL_LAUNCHER_OPEN');shell_pages.append(shell_ppm(vm.shot('desktop-shell-launcher'),'shell-launcher'))
            shell_click(1167,772,'NX02:SHELL_OPEN:5');shell_click(1082,1030,'NX02:SHELL_OPEN:4');shell_pages.append(shell_ppm(vm.shot('desktop-shell-overlap'),'shell-overlap'))
            after=len(vm.text());vm.drag(width,height,800,159,50,-50);m=vm.wait_line(r'NX02:SHELL_MOVED:4:(\d+):(\d+)',after=after);x,y=map(int,m.groups());assert x>570 and y<138 and 0<=x<=630 and 50<=y<=176,(x,y)
            after=len(vm.text());vm.drag(width,height,x+1282,y+802,-90,-50);m=vm.wait_line(r'NX02:SHELL_RESIZED:4:(\d+):(\d+)',after=after);ww,hh=map(int,m.groups());assert 860<=ww<1290 and 620<=hh<810,(ww,hh)
            shell_pages.append(shell_ppm(vm.shot('desktop-shell-resized'),'shell-resized'))
            shell_click(x+ww-153+20,y+26,'NX02:SHELL_MINIMIZED:4');shell_click(1082,1030,'NX02:SHELL_OPEN:4')
            shell_click(x+ww-153+47+20,y+26,'NX02:SHELL_MAXIMIZED:4');shell_pages.append(shell_ppm(vm.shot('desktop-shell-maximized'),'shell-maximized'))
            shell_click(8+1904-153+47+20,54+26,'NX02:SHELL_RESTORED:4');shell_click(x+ww-153+94+20,y+26,'NX02:SHELL_CLOSED:4')
            shell_click(230+1320-153+94+20,75+26,'NX02:SHELL_CLOSED:5')
            shell_click(1227,1030,'NX02:SHELL_OPEN:6');shell_pages.append(shell_ppm(vm.shot('desktop-studio-home'),'studio-home'))
            shell_click(1600,905,'NX02:STUDIO_RESULT:0:1:1');shell_pages.append(shell_ppm(vm.shot('desktop-studio-geometry'),'studio-geometry'))
            shell_click(360,303,'NX02:STUDIO_SELECTED:1');after=len(vm.text());vm.key('ret');vm.wait('NX02:STUDIO_RESULT:1:1:2',after=after);time.sleep(.4);shell_pages.append(shell_ppm(vm.shot('desktop-studio-parameter'),'studio-parameter'))
            shell_click(360,375,'NX02:STUDIO_SELECTED:2');after=len(vm.text());vm.key('ret');vm.wait('NX02:STUDIO_RESULT:2:1:3',after=after)
            shell_click(360,447,'NX02:STUDIO_SELECTED:3');after=len(vm.text());vm.key('ret');vm.wait('NX02:STUDIO_RESULT:3:1:4',after=after)
            shell_click(360,519,'NX02:STUDIO_SELECTED:4');after=len(vm.text());vm.key('ret');vm.wait('NX02:STUDIO_RESULT:4:1:5',after=after);vm.wait('NX14:MATH_DONE:1:1:3:4:2:1:3:3:2:0:0:0',after=after);time.sleep(.4);shell_pages.append(shell_ppm(vm.shot('desktop-studio-discovery'),'studio-discovery'))
            shell_click(360,591,'NX02:STUDIO_SELECTED:5');after=len(vm.text());vm.key('ret');vm.wait('NX02:STUDIO_RESULT:5:1:6',after=after);vm.wait('NX14:MATH_SCAN:1:1',after=after)
            after=len(vm.text());vm.key('f1');vm.wait('NX02:STUDIO_HELP',after=after);time.sleep(.4);shell_pages.append(shell_ppm(vm.shot('desktop-studio-guide'),'studio-guide'));after=len(vm.text());vm.key('esc');vm.wait('NX02:STUDIO_HOME',after=after)
            after=len(vm.text());vm.key('f11');vm.wait('NX02:SHELL_FULLSCREEN',after=after);after=len(vm.text());vm.key('1');vm.wait('NX02:VIEW:0',after=after);time.sleep(.4);graphics=ppm(vm.shot('desktop-overview'));pages=[graphics]
            assert f"NX02:GOP:{graphics['width']}:{graphics['height']}" in text
            assert 'NX02:CHECKPOINT_SAVED:1:250000' in text and 'NX02:CHECKPOINT_FAILED' not in text, text
            assert 'NX02:RUST_QEC_TERMINAL_PASS:122956:268435456:1021:2432:2432' in text, text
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
            after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after)
            vm.terminal('create /note.txt','NX02:FILE_OK:CREATE')
            vm.terminal('write /note.txt hello-world','NX02:FILE_OK:WRITE')
            vm.terminal('read /note.txt',f'NX02:FILE_READ:{len(NOTE)}:{fnv(NOTE)}')
            vm.terminal('ls','NX02:FILE_LIST:1')
            after=len(vm.text());vm.terminal('hardware','NX02:HARDWARE_INVENTORY:');m=vm.wait_line(r'NX02:HARDWARE_INVENTORY:([A-Za-z0-9]+):(\d+):(\d+):(\d+):(\d+)',after=after);vendor,flags,buses,devices,retained=m.groups();assert vendor and int(flags)&512 and int(buses)>=1 and int(devices)>=int(retained)>=1
            vm.terminal('stat /note.txt','NX02:FILE_STAT:11:'+hashlib.sha256(NOTE).hexdigest())
            vm.terminal('copy /note.txt /copy.txt','NX02:FILE_OK:COPY');vm.terminal('copy /note.txt /copy.txt','NX02:FILE_REFUSED:COPY');vm.terminal('read /copy.txt',f'NX02:FILE_READ:{len(NOTE)}:{fnv(NOTE)}');vm.terminal('delete /copy.txt','NX02:FILE_OK:DELETE')
            vm.terminal('copy /.nexus-opt /stolen','NX02:FILE_REFUSED:COPY');vm.terminal('stat /.nexus-opt','NX02:FILE_REFUSED:STAT')
            after=len(vm.text());vm.terminal('snapshot','NX02:FS_SNAPSHOT:');sm=vm.wait_line(r'NX02:FS_SNAPSHOT:(\d+):([0-9a-f]{64})',after=after);assert int(sm[1])>=64
            vm.terminal('parameter /parameter.nq','NX02:FILE_OK:PARAMETER_EXAMPLE');vm.terminal('call /parameter.nq 7 -3','NX02:PARAMETER_DONE:2:-20');vm.terminal('call /parameter.nq 7','NX02:PARAMETER_REFUSED');vm.terminal('call /parameter.nq 9223372036854775808 1','NX02:PARAMETER_REFUSED');vm.terminal('delete /parameter.nq','NX02:FILE_OK:DELETE')
            vm.terminal('geometry /geometry.nq','NX02:FILE_OK:GEOMETRY_EXAMPLE');after=len(vm.text());vm.terminal('run /geometry.nq','NX02:GEOMETRY_DONE:8:8:8:2:512:72:');gm=vm.wait_line(r'NX02:GEOMETRY_DONE:8:8:8:2:512:72:([0-9:]+)',after=after);assert list(map(int,gm[1].split(':')))==[t*i for t in range(2,10) for i in range(1,9)];vm.terminal('delete /geometry.nq','NX02:FILE_OK:DELETE')

            vm.terminal('create /bad/name','NX02:FILE_REFUSED:CREATE');vm.terminal('create /extra unwanted','NX02:COMMAND_REFUSED:ARITY')
            vm.terminal('example /sample.nq','NX02:FILE_OK:EXAMPLE');vm.terminal('admit /sample.nq','NX02:TARGET_ADMITTED:3:7:4:1');vm.terminal('admit /note.txt','NX02:TARGET_REFUSED')
            vm.terminal('science','NX02:SCIENCE_CAPABILITIES:NATIVE_STRUCTURED_TERMINAL:HOST_VERIFIED_TOOLS');vm.terminal('simulate /sample.nq 10000000','NX02:STRUCTURED_FACTOR:3:10000000:30000000:1:0:1:1');time.sleep(.4);pages.append(ppm(vm.shot('desktop-structured-science'),'structured-science'));vm.terminal('simulate /sample.nq 1000000000','NX02:STRUCTURED_REFUSED')
            vm.terminal('simulate /sample.nq 0','NX02:STRUCTURED_REFUSED');vm.terminal('simulate /sample.nq -1','NX02:STRUCTURED_REFUSED');vm.terminal('simulate /sample.nq 1000000001','NX02:STRUCTURED_REFUSED')
            vm.terminal('example-zero /zero.nq','NX02:FILE_OK:EXAMPLE');vm.terminal('simulate /zero.nq 2','NX02:STRUCTURED_FACTOR:1:2:2:1:0:0:1');vm.terminal('delete /zero.nq','NX02:FILE_OK:DELETE')
            vm.terminal('example-one /one.nq','NX02:FILE_OK:EXAMPLE');vm.terminal('simulate /one.nq 2','NX02:STRUCTURED_FACTOR:1:2:2:0:0:0:1');vm.terminal('delete /one.nq','NX02:FILE_OK:DELETE')
            vm.terminal('policy /policy.nqd','NX02:FILE_OK:DISCOVERY_EXAMPLE');vm.terminal('plan /policy.nqd /sample.nq','NX02:DISCOVERY_PLAN:32:3:7:1:7:3:HOST_REQUIRED');vm.terminal('delete /policy.nqd','NX02:FILE_OK:DELETE')
            vm.terminal('field /field.nqd','NX02:FILE_OK:FIELD_EXAMPLE');vm.terminal('planfield /field.nqd','NX02:FIELD_PLAN:4096:4179:1:HOST_REQUIRED');vm.terminal('delete /field.nqd','NX02:FILE_OK:DELETE')
            after=len(vm.text());text=vm.terminal('run /sample.nq',app_counts)
            assert app_marker in text[after:] and 'NX02:OPT_PROMOTED:7:3:2' in text[after:] and 'NX02:OPT_CHECKPOINT_SAVED' in text[after:]
            after=len(vm.text());text=vm.terminal('run /sample.nq',app_counts)
            assert app_marker in text[after:] and 'NX02:OPT_REUSED:2' in text[after:] and 'NX02:OPT_PROMOTED' not in text[after:]
            vm.terminal('create /invalid.nq','NX02:FILE_OK:CREATE');vm.terminal('write /invalid.nq not-a-circuit','NX02:FILE_OK:WRITE');vm.terminal('run /invalid.nq','NX02:SOURCE_REFUSED');vm.terminal('simulate /invalid.nq 2','NX02:STRUCTURED_REFUSED')
            vm.terminal('write /invalid.nq classical invalid','NX02:FILE_OK:WRITE');vm.terminal('run /invalid.nq','NX02:CLASSICAL_REFUSED');vm.terminal('write /invalid.nq not-a-circuit','NX02:FILE_OK:WRITE')
            vm.terminal('classical /matrix.nq','NX02:FILE_OK:CLASSICAL_EXAMPLE');after=len(vm.text());vm.key('6');vm.wait('NX02:VIEW:5',after=after);after=len(vm.text());vm.mouse(graphics['width'],graphics['height'],600,444);vm.wait('NX02:FILE_SELECTED:1',after=after);after=len(vm.text());vm.mouse(graphics['width'],graphics['height'],1846,986);vm.wait('NX02:CLASSICAL_DONE:5:2:2:4:5/1:11/1:11/1:25/1',after=after);time.sleep(.4);pages.append(ppm(vm.shot('desktop-classical'),'classical'));vm.terminal('delete /matrix.nq','NX02:FILE_OK:DELETE')
            vm.terminal('ls','NX02:FILE_LIST:3');after=len(vm.text());text=vm.terminal('run /sample.nq',app_counts);assert app_marker in text[after:] and 'NX02:OPT_REUSED:2' in text[after:];time.sleep(.6);pages.append(ppm(vm.shot('desktop-terminal-services'),'terminal-services'))
            capture('6','NX02:VIEW:5','files')
            after=len(vm.text());vm.mouse(graphics['width'],graphics['height'],600,444);vm.wait('NX02:FILE_SELECTED:1',after=after);time.sleep(.6);pages.append(ppm(vm.shot('desktop-file-selected'),'file-selected'))
            after=len(vm.text());vm.mouse(graphics['width'],graphics['height'],1735,986);vm.wait('NX02:EDITOR_OPEN',after=after);vm.key('end');time.sleep(.2);vm.key('minus');time.sleep(.15);vm.key('v');time.sleep(.15);vm.key('2');time.sleep(.15);after=len(vm.text());vm.key('ret');vm.wait('NX02:FILE_OK:EDIT',after=after);vm.terminal('read /note.txt',f'NX02:FILE_READ:14:{fnv(NOTE+b"-v2")}')
            after=len(vm.text());vm.key('6');vm.wait('NX02:VIEW:5',after=after);after=len(vm.text());vm.mouse(graphics['width'],graphics['height'],600,444);vm.wait('NX02:FILE_SELECTED:1',after=after);after=len(vm.text());vm.mouse(graphics['width'],graphics['height'],1735,986);vm.wait('NX02:EDITOR_OPEN',after=after);time.sleep(.4);pages.append(ppm(vm.shot('desktop-editor'),'editor'));vm.key('end');time.sleep(.2)
            for _ in range(3):vm.key('backspace');time.sleep(.15)
            after=len(vm.text());vm.key('ret');vm.wait('NX02:FILE_OK:EDIT',after=after);vm.terminal('read /note.txt',f'NX02:FILE_READ:{len(NOTE)}:{fnv(NOTE)}')

            after=len(vm.text());vm.key('f11');vm.wait('NX02:SHELL_DESKTOP',after=after);after=len(vm.text());vm.key('6');vm.wait('NX02:SHELL_OPEN:5',after=after)
            # R10 direct responsive Explorer client; same actual file operations.
            def file_window_click(ox,oy,marker):
                coords={(500,390):(600,407),(500,457):(600,481),(1560,550):(1357,900),(1750,550):(1466,900)}
                return shell_click(*coords[(ox,oy)],marker)
            file_window_click(500,390,'NX02:FILE_SELECTED:1');file_window_click(1560,550,'NX02:EDITOR_OPEN');vm.key('end');time.sleep(.2);vm.key('z');time.sleep(.15);after=len(vm.text());vm.key('ret');vm.wait('NX02:FILE_OK:EDIT',after=after);vm.terminal('read /note.txt',f'NX02:FILE_READ:12:{fnv(NOTE+b"z")}')
            after=len(vm.text());vm.key('6');vm.wait('NX02:SHELL_OPEN:5',after=after);file_window_click(500,390,'NX02:FILE_SELECTED:1');file_window_click(1560,550,'NX02:EDITOR_OPEN');time.sleep(.4);shell_pages.append(shell_ppm(vm.shot('desktop-shell-editor'),'shell-editor'));vm.key('end');time.sleep(.2);vm.key('backspace');time.sleep(.15);after=len(vm.text());vm.key('ret');vm.wait('NX02:FILE_OK:EDIT',after=after);vm.terminal('read /note.txt',f'NX02:FILE_READ:{len(NOTE)}:{fnv(NOTE)}')
            after=len(vm.text());vm.key('6');vm.wait('NX02:SHELL_OPEN:5',after=after);file_window_click(500,457,'NX02:FILE_SELECTED:2');seen=file_window_click(1750,550,app_counts);assert app_marker in seen and 'NX02:OPT_REUSED:2' in seen;time.sleep(.5);shell_pages.append(shell_ppm(vm.shot('desktop-shell-files-terminal'),'shell-files-terminal'))
            # R20 Files dialogs exercise actual native mouse and keyboard paths,
            # exact durable data, version copy and no-overwrite rename refusal.
            after=len(vm.text());vm.key('6');vm.wait('NX02:SHELL_OPEN:5',after=after)
            shell_click(1183,208,'NX20:FILE_DIALOG_OPEN:315');after=len(vm.text());vm.key('ret');vm.wait('NX20:FILE_DIALOG_DONE:315:/new.txt',after=after)
            after=len(vm.text());vm.key('ret');vm.wait('NX02:EDITOR_OPEN',after=after)
            for c in 'alpha':vm.key(c);time.sleep(.12)
            after=len(vm.text());vm.key('ret');vm.wait('NX02:FILE_OK:EDIT',after=after)
            after=len(vm.text());vm.key('6');vm.wait('NX02:SHELL_OPEN:5',after=after)
            shell_click(1289,208,'NX20:FILE_DIALOG_OPEN:316');after=len(vm.text());vm.key('ret');vm.wait('NX20:FILE_DIALOG_DONE:316:/copy.txt',after=after)
            shell_click(1395,208,'NX20:FILE_DIALOG_OPEN:317')
            def change_dialog(old,new):
                vm.key('end');time.sleep(.15)
                for _ in old:vm.key('backspace');time.sleep(.12)
                for c in new:vm.key({'/':'slash','.':'dot','-':'minus'}.get(c,c));time.sleep(.12)
            change_dialog('/renamed.txt','/gui-version.txt');after=len(vm.text());vm.key('ret');vm.wait('NX20:FILE_DIALOG_DONE:317:/gui-version.txt',after=after)
            shell_click(1395,208,'NX20:FILE_DIALOG_OPEN:317');change_dialog('/renamed.txt','/new.txt')
            after=len(vm.text());vm.key('ret');vm.wait('NX20:FILE_DIALOG_REFUSED:317',after=after)
            shell_click(1183,208,'NX20:FILE_DIALOG_OPEN:315');after=len(vm.text());vm.key('esc');vm.wait('NX20:FILE_DIALOG_CANCEL:315',after=after)
            shell_pages.append(shell_ppm(vm.shot('desktop-r20-files-version'),'r20-files-version'))
            after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after)
            vm.terminal('read /new.txt',f'NX02:FILE_READ:5:{fnv(b"alpha")}');vm.terminal('read /gui-version.txt',f'NX02:FILE_READ:5:{fnv(b"alpha")}')
            vm.terminal('read /copy.txt','NX02:FILE_REFUSED:READ')


        finally:vm.close()
        # Corrupt the latest slot and prove that the older CRC-valid checkpoint recovers.
        data=bytearray(state.read_bytes());assert struct.unpack_from('<Q',data,512+16)[0]==1 and struct.unpack_from('<Q',data,1024+16)[0]==2
        for offset in (512,1024):
            rec=bytearray(data[offset:offset+512]);crc=struct.unpack_from('<I',rec,84)[0];struct.pack_into('<I',rec,84,0);assert zlib.crc32(rec)&0xffffffff==crc
        seq1,files1=disk_files(data);assert set(files1)=={'/.nexus-opt','/invalid.nq','/note.txt','/sample.nq','/new.txt','/gui-version.txt'} and files1['/new.txt']==files1['/gui-version.txt']==b'alpha' and files1['/note.txt']==NOTE and files1['/sample.nq']==EXAMPLE and files1['/invalid.nq']==b'not-a-circuit';check_opt(files1['/.nexus-opt'],app_hash)
        assert data[:512]==virgin[:512] and data[37*512:167*512]==virgin[37*512:167*512] and data[201*512:]==virgin[201*512:]
        data[1024+120]^=1;state.write_bytes(data)
        vm=VM(root,disk,state,firmware,vars_template,'boot2',out)
        try:
            text=vm.wait('NX02:FRAMEBUFFER_DONE');assert 'NX02:RECOVERED:1:250000' in text;again=jobs(text,reference);assert again==result
            after=len(vm.text());vm.key('f11');vm.wait('NX02:SHELL_FULLSCREEN',after=after);time.sleep(.4);pages.append(ppm(vm.shot('desktop-recovered'),'recovered'))
            after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after)
            vm.terminal('read /note.txt',f'NX02:FILE_READ:{len(NOTE)}:{fnv(NOTE)}')
            vm.terminal('ls','NX02:FILE_LIST:5')
            vm.terminal('read /new.txt',f'NX02:FILE_READ:5:{fnv(b"alpha")}')
            vm.terminal('read /gui-version.txt',f'NX02:FILE_READ:5:{fnv(b"alpha")}')
            vm.terminal('delete /new.txt','NX02:FILE_OK:DELETE');vm.terminal('delete /gui-version.txt','NX02:FILE_OK:DELETE')
            after=len(vm.text());text=vm.terminal('run /sample.nq',app_counts);assert app_marker in text[after:] and 'NX02:OPT_REUSED:2' in text[after:] and 'NX02:OPT_PROMOTED' not in text[after:]
            vm.terminal('rename /note.txt /renamed.txt','NX02:FILE_OK:RENAME')
            vm.terminal('read /renamed.txt',f'NX02:FILE_READ:{len(NOTE)}:{fnv(NOTE)}');vm.terminal('read /note.txt','NX02:FILE_REFUSED:READ')
            vm.terminal('delete /invalid.nq','NX02:FILE_OK:DELETE');vm.terminal('delete /renamed.txt','NX02:FILE_OK:DELETE');vm.terminal('ls','NX02:FILE_LIST:1')
        finally:vm.close()
        # The CRC is not an authenticity certificate. Forge a valid CRC over a
        # semantically false latest-slot hash and verify replay rejects it.
        data=bytearray(state.read_bytes());assert struct.unpack_from('<Q',data,512+16)[0]==1 and struct.unpack_from('<Q',data,1024+16)[0]==2
        seq2,files2=disk_files(data);assert seq2>seq1 and files2=={'/.nexus-opt':files1['/.nexus-opt'],'/sample.nq':EXAMPLE};assert data[:512]==virgin[:512] and data[37*512:167*512]==virgin[37*512:167*512] and data[201*512:]==virgin[201*512:]
        rec=bytearray(data[1024:1536]);struct.pack_into('<Q',rec,48,struct.unpack_from('<Q',rec,48)[0]^1)
        struct.pack_into('<I',rec,84,0);struct.pack_into('<I',rec,84,zlib.crc32(rec)&0xffffffff)
        data[1024:1536]=rec;state.write_bytes(data)
        vm=VM(root,disk,state,firmware,vars_template,'boot3',out)
        try:
            text=vm.wait('NX02:FRAMEBUFFER_DONE');assert 'NX02:RECOVERED:1:250000' in text;assert jobs(text,reference)==result
            after=len(vm.text());vm.key('f11');vm.wait('NX02:SHELL_FULLSCREEN',after=after);after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after)
            vm.terminal('ls','NX02:FILE_LIST:1');vm.terminal('read /sample.nq',f'NX02:FILE_READ:{len(EXAMPLE)}:{fnv(EXAMPLE)}')
            after=len(vm.text());text=vm.terminal('run /sample.nq',app_counts);assert app_marker in text[after:] and 'NX02:OPT_REUSED:2' in text[after:] and 'NX02:OPT_PROMOTED' not in text[after:]
        finally:vm.close()
        assert len({s['sha256'] for s in shell_pages})==len(shell_pages)
        final=state.read_bytes();seq3,files3=disk_files(final);assert seq3==seq2 and files3==files2 and final[:512]==virgin[:512] and final[37*512:167*512]==virgin[37*512:167*512] and final[201*512:]==virgin[201*512:]
        (out/'native-filesystem-disk-oracle.json').write_text(json.dumps({'initial_user_files':sorted(k for k in files1 if k!='/.nexus-opt'),'final_user_files':['/sample.nq'],'bank_generations':[seq1,seq2,seq3],'exact_persistent_content':True,'reserved_optimizer_receipt_unchanged':True,'outside_fs_journal_regions_unchanged':True,'file_program_full_counts':counts,'file_program_hash':app_hash,'classical_matrix_exact':[5,11,11,25],'classical_shape':[2,2],'original_gates':7,'selected_gates':3,'comparison_runs':2,'cache_reuses':5,'no_duplicate_comparison':True,'qec_terminal':{'risk_numerator':122956,'risk_denominator':268435456,'span_candidate_visits':1021,'dense_default_visits':2432}},indent=2)+'\n')
        receipt={'status':'passed','emulator':'QEMU TCG pc/OVMF','actual_vmware':False,'native_scope':'bounded file-loaded NEXUS-Q and ring3 dense/sparse pilot, flat Rust filesystem, not complete V4 or general OS','native_rust_sparse_probe':True,'native_rust_kernel_policy':True,'native_rust_qec_terminal':True,'native_persistent_file_service':True,'native_desktop_shell':True,'shell_mouse_window_actions':True,'shell_drag_resize':True,'shell_launcher_and_dock':True,'shell_page_captures':shell_pages,'native_classical_exact_matrix':True,'native_structured_exact_symbolic_event':True,'native_scientific_studio':True,'native_matrix_geometry_exact':True,'native_parameterized_nql':True,'native_readonly_hardware_inventory':{'vendor':vendor,'flags':int(flags),'buses':int(buses),'devices':int(devices),'retained':int(retained)},'native_atomic_copy_stat_snapshot':True,'gui_file_create_edit_version_rename':True,'gui_file_collision_and_cancel_refusal':True,'gui_file_cold_raw_disk_readback':True,'native_declared_target_admission':True,'native_objective_plan_host_required':True,'native_field_plan_host_required':True,'native_text_editor_save_and_revert':True,'windowed_editor_and_run':True,'native_file_manager_run':True,'file_loaded_ring3_program':True,'optimization_exact_cold_resume':True,'graphics':graphics,'actual_page_captures':pages,'full_distribution_match':True,'semantic_mouse_navigation':True,'pause_resume':True,'kernel_markers':list(MARKERS),'native_jobs':result,'keyboard_navigation':True,'mouse_click':True,'console_open_close':True,'checkpoint_save':True,'checkpoint_corruption_fallback_and_cold_restart':True,'checkpoint_crc_valid_semantic_tamper_rejected':True,'kernel_fault_probes':2,'physical_gpu':False,'physical_qpu':False,'native_cpython':False}
        (out/'native-acceptance.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('disk',type=Path);p.add_argument('state',type=Path);p.add_argument('reference',type=Path);p.add_argument('out',type=Path);p.add_argument('--firmware',type=Path,default=Path('/usr/share/OVMF/OVMF_CODE_4M.fd'));p.add_argument('--vars',type=Path,default=Path('/usr/share/OVMF/OVMF_VARS_4M.fd'));a=p.parse_args();run(a.disk,a.state,a.reference,a.out,a.firmware,a.vars)

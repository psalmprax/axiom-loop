"""Actual QEMU/OVMF boot witness. Never reports VMware or native VQC success."""
import argparse
import json
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time

MARKERS=('NEXUS:EFI_ENTRY','NEXUS:EXIT_BOOT_SERVICES_OK','NEXUS:ALLOCATOR_PASS','NEXUS:FRAMEBUFFER_DRAWN','NEXUS:KERNEL_READY')

def ppm_check(path):
    with path.open('rb') as f:
        if f.readline().strip()!=b'P6':raise RuntimeError('QEMU screenshot PPM magic')
        width,height=map(int,f.readline().split())
        if f.readline().strip()!=b'255' or not 320<=width<=16384 or not 200<=height<=16384:raise RuntimeError('screenshot geometry')
        data=f.read()
        if len(data)!=width*height*3:raise RuntimeError('screenshot payload')
    # The kernel owns the drawing after ExitBootServices. Check interior pixels.
    def pixel(x,y):return tuple(data[3*(width*y+x):3*(width*y+x)+3])
    expected={(0,0):(0x17,0x33,0x4b),(0,60):(0x10,0x1b,0x2c),(13,151):(0x17,0x45,0x35)}
    if any(pixel(*p)!=v for p,v in expected.items()):raise RuntimeError(f'framebuffer color mismatch: {[(p,pixel(*p)) for p in expected]}')
    return {'width':width,'height':height,'checked_native_palette_pixels':len(expected)}

def run(disk,evidence,firmware,vars_template):
    qemu=shutil.which('qemu-system-x86_64')
    if not qemu:raise RuntimeError('QEMU is not installed; no boot claim')
    evidence.mkdir(parents=True,exist_ok=True);serial=evidence/'qemu-serial.log';serial.unlink(missing_ok=True)
    screen=evidence/'qemu-framebuffer.ppm';screen.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(prefix='nexus-qemu-') as tmp:
        tmp=Path(tmp);vars_file=tmp/'OVMF_VARS.fd';shutil.copyfile(vars_template,vars_file);qmp=tmp/'qmp.sock'
        args=[qemu,'-machine','q35,accel=tcg','-cpu','qemu64','-m','256','-smp','1','-display','none','-vga','std','-no-reboot','-no-shutdown','-net','none','-monitor','none','-serial',f'file:{serial.resolve()}','-qmp',f'unix:{qmp},server=on,wait=off','-drive',f'if=pflash,format=raw,unit=0,readonly=on,file={firmware}','-drive',f'if=pflash,format=raw,unit=1,file={vars_file}','-drive',f'format=raw,file={disk.resolve()},snapshot=on','-boot','order=c']
        with (evidence/'qemu-stderr.log').open('wb') as err:
            proc=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=err)
            try:
                deadline=time.monotonic()+120;observed=''
                while time.monotonic()<deadline:
                    if serial.exists():observed=serial.read_text(errors='replace')
                    if all(m in observed for m in MARKERS):break
                    if proc.poll() is not None:raise RuntimeError('QEMU exited early')
                    time.sleep(.25)
                else:raise RuntimeError('QEMU did not reach all native boot witnesses')
                positions=[observed.index(m) for m in MARKERS]
                if positions!=sorted(positions):raise RuntimeError('boot markers out of order')
                with socket.socket(socket.AF_UNIX) as sock:
                    sock.settimeout(10);sock.connect(str(qmp))
                    stream=sock.makefile('rwb');json.loads(stream.readline())
                    def command(name,arguments=None):
                        obj={'execute':name,'id':name}
                        if arguments is not None:obj['arguments']=arguments
                        stream.write(json.dumps(obj).encode()+b'\n');stream.flush()
                        while True:
                            line=stream.readline()
                            if not line:raise RuntimeError('QMP disconnected')
                            reply=json.loads(line)
                            if reply.get('id')==name:
                                if 'error' in reply:raise RuntimeError(str(reply['error']))
                                return reply
                    command('qmp_capabilities');command('screendump',{'filename':str(screen.resolve())});stream.close()
                graphics=ppm_check(screen)
                receipt={'emulator':'QEMU TCG','firmware':str(firmware),'vmware':False,'markers':list(MARKERS),'graphics':graphics,'kernel_boot':'passed','native_quantum_runtime':False}
                (evidence/'qemu-boot.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
            finally:
                proc.terminate()
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('disk',type=Path);p.add_argument('evidence',type=Path);p.add_argument('--firmware',type=Path,default=Path('/usr/share/OVMF/OVMF_CODE_4M.fd'));p.add_argument('--vars',type=Path,default=Path('/usr/share/OVMF/OVMF_VARS_4M.fd'));a=p.parse_args();run(a.disk,a.evidence,a.firmware,a.vars)

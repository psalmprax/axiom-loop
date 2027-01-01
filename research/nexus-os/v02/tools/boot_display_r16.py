"""Actual SVGA-II resize and fallback tests; VMware host RPC isn't emulated."""
import argparse,hashlib,json,re,shutil,tempfile,time
from pathlib import Path
from boot_v02 import VM

def image(path,w,h):
    with path.open('rb') as f:
        assert f.readline().strip()==b'P6'
        line=f.readline()
        while line.startswith(b'#'):line=f.readline()
        got=tuple(map(int,line.split()))
        assert got==(w,h), (got,w,h)
        assert f.readline().strip()==b'255'
        b=f.read()
    assert len(b)==w*h*3
    # Distinct sampled colors confirm actual display update (not blank frame).
    colors=len({b[i:i+3] for i in range(0,len(b),3*97)})
    assert colors>100,colors
    return {'size':[w,h],'colors':colors,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def run(disk,state_path,out,firmware,vars_template):
    out.mkdir(parents=True,exist_ok=True)
    records=[]
    with tempfile.TemporaryDirectory(prefix='nx16-display-') as td:
        root=Path(td)
        for vga in ('vmware','std'):
            state=root/f'{vga}-state.raw';shutil.copyfile(state_path,state)
            vm=VM(root,disk,state,firmware,vars_template,f'display-r16-{vga}',out,vga=vga)
            try:
                vm.wait('NX02:FRAMEBUFFER_DONE',timeout=120)
                if vga=='vmware':
                    m=vm.wait_line(r'NX16:SVGA_READY:(\d+):(\d+)',timeout=5)
                else:
                    m=vm.wait_line(r'NX02:GOP:(\d+):(\d+)')
                    assert 'NX16:SVGA_READY' not in vm.text()
                w,h=map(int,m.groups())
                time.sleep(.5)
                records.append({'adapter':vga,'initial':image(vm.shot(f'display-r16-{vga}-initial'),w,h)})
                off=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=off)
                vm.terminal('display info',f'NX16:DISPLAY_INFO:{w}:{h}')
                if vga=='std':
                    vm.terminal('display 1280 720','NX16:DISPLAY_REFUSED')
                    records.append({'adapter':vga,'refused':True,'unchanged':image(vm.shot('display-r16-std-fallback'),w,h)})
                else:
                    # Three live transitions with no reboot; preserve file/quantum service.
                    for x,y in [(1280,720),(1024,768),(1920,1080),(1600,900)]:
                        if (w,h)==(x,y):continue
                        vm.terminal(f'display {x} {y}',f'NX16:RESIZED:{x}:{y}',timeout=25)
                        time.sleep(.7)
                        records.append({'adapter':vga,'changed':image(vm.shot(f'display-r16-{x}x{y}'),x,y)})
                        vm.terminal('display info',f'NX16:DISPLAY_INFO:{x}:{y}')
                        w,h=x,y
                    for bad in ['display 99999 99999','display 0 0','display 1920 1080 x']:
                        vm.terminal(bad,'NX16:DISPLAY_REFUSED')
                    time.sleep(.5)
                    records.append({'adapter':vga,'invalid_refused':3,'unchanged':image(vm.shot('display-r16-refused'),w,h)})
                    # Input, window controls and native computation survive dimensions.
                    off=len(vm.text());vm.key('7');vm.wait('NX02:VIEW:6',after=off)
                    off=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=off)
                    vm.terminal('dynamic-example /resize.nqd','NX02:FILE_OK:DYNAMIC_EXAMPLE')
                    vm.terminal('dynamiceval /resize.nqd','NX11:DYNAMIC_NQL_DONE:3:3:15:16:4:4:4:4:0:0:0:0')
                assert 'PANIC' not in vm.text()
                assert 'NX16:TCLO_OPEN' not in vm.text()
            finally:vm.close()
    report={'schema':'nexus.r16.svga.actual.v1','actual_qemu':True,'actual_vmware_host_rpc':False,'records':records}
    (out/'r16-svga-acceptance.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('disk',type=Path);p.add_argument('state',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--firmware',type=Path,default=Path('/usr/share/OVMF/OVMF_CODE_4M.fd'));p.add_argument('--vars',type=Path,default=Path('/usr/share/OVMF/OVMF_VARS_4M.fd'))
    a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars)

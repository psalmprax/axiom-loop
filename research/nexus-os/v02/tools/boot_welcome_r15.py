"""Actual QEMU launch of the newcomer dashboard and its executable app cards."""
import argparse,json,shutil,tempfile,time
from pathlib import Path
from boot_v02 import VM,shell_ppm

GROVER=[10,16,4,1,1,1,1000000000,0,3,1000000000,3,1000000000,0,0,250000000,250000000,500000000,2]
def run(disk,state_path,out,firmware,vars_template):
    out.mkdir(parents=True,exist_ok=True)
    screens=[];actions=[]
    with tempfile.TemporaryDirectory(prefix='nx15welcome-') as td:
        root=Path(td);state=root/'state.raw';shutil.copyfile(state_path,state)
        vm=VM(root,disk,state,firmware,vars_template,'welcome-r15',out)
        try:
            m=vm.wait_line(r'NX02:GOP:(\d+):(\d+)')
            width,height=map(int,m.groups())
            vm.wait('NX02:FRAMEBUFFER_DONE');time.sleep(.4)
            assert 'NX15:GOP_SELECTED:' in vm.text()
            screens.append(shell_ppm(vm.shot('desktop-r15-welcome'),'shell-home'))
            def click(x,y,marker):
                off=len(vm.text());vm.mouse(width,height,x,y);return vm.wait(marker,after=off)
            def card(x,y,k,opened):
                off=len(vm.text());vm.mouse(width,height,x,y);vm.wait('NX15:WELCOME_ACTION:'+str(k),after=off);vm.wait('NX02:SHELL_OPEN:'+str(opened),after=off);actions.append(k);return off
            off=card(1234,450,2,4)
            expect='NX12:ALGORITHM_DONE:'+':'.join(map(str,GROVER))
            vm.wait(expect,after=off);vm.wait('NX12:ALGORITHM_PAGE:3',after=off)
            time.sleep(.4);screens.append(shell_ppm(vm.shot('desktop-r15-welcome-grover'),'welcome-grover'))
            # Minimized Terminal input must not be overwritten by a second demo.
            off=len(vm.text());vm.key('ret');vm.wait('NX02:COMMAND_READY',after=off)
            vm.key('h');time.sleep(.2)
            click(1727,164,'NX02:SHELL_MINIMIZED:4')
            off=len(vm.text());vm.mouse(width,height,1234,450);vm.wait('NX15:WELCOME_DEMO_DEFERRED',after=off)
            assert 'NX12:ALGORITHM_DONE:' not in vm.text()[off:]
            vm.key('esc');time.sleep(.2)
            click(1821,164,'NX02:SHELL_CLOSED:4')
            off=card(700,450,1,6)
            time.sleep(.4);screens.append(shell_ppm(vm.shot('desktop-r15-welcome-science'),'welcome-science'))
            click(1681,90,'NX02:SHELL_CLOSED:6')
            card(700,650,3,5);time.sleep(.4);screens.append(shell_ppm(vm.shot('desktop-r15-welcome-files'),'welcome-files'))
            click(1511,101,'NX02:SHELL_CLOSED:5')
            off=card(1234,650,4,3)
            vm.wait('NX15:NET_UI:',after=off)
            time.sleep(.4);screens.append(shell_ppm(vm.shot('desktop-r15-welcome-system'),'welcome-system'))
            assert actions==[2,1,3,4]
            assert 'NX02:PANIC' not in vm.text() and 'NEXUS:PANIC' not in vm.text() and 'NX02:ATA_PHASE_FAILURE' not in vm.text()
        finally: vm.close()
    report={'schema':'nexus.r15.welcome.actual.v1','actual_QEMU':True,'viewport':[width,height],
        'card_actions':actions,'pending_input_demo_deferred':True,'actual_grover_receipt':GROVER,'all_four_routes_opened':True,'screenshots':screens}
    (out/'r15-welcome-acceptance.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('disk',type=Path);p.add_argument('state',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--firmware',type=Path,default=Path('/usr/share/OVMF/OVMF_CODE_4M.fd'));p.add_argument('--vars',type=Path,default=Path('/usr/share/OVMF/OVMF_VARS_4M.fd'))
    a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars)

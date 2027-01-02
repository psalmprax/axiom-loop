"""Actual R15 graphical Science Studio: mouse-led discovery, edit, save and replay."""
import argparse,json,shutil,tempfile,time
from pathlib import Path
from boot_v02 import VM,shell_ppm,fnv

P=[1,1,3,4,2,1,3,3,2,0,0,0]
R=[2,1,2,5,2,1,1,1,0,0,0,0]
L=[3,1,3,3,2,1,1,2,-1,0,0,0]
CUSTOM=[1,1,3,4,2,1,2,3,2,0,0,0]
ABSTAIN=[1,2,0,4,2,0,0,0,0,0,0,0]
P_SOURCE='math-discover poly 4 3 6 11 18 27 38'
CUSTOM_SOURCE='math-discover poly 4 2 5 10 17 26 37'
CUSTOM_BAD='math-discover poly 4 2 5 10 17 26 38'
PATH='/studio-poly.nq'
CSV_PATH='/studio-poly.csv'
CSV=b'value\n2\n5\n10\n17\n26\n37\n'
REV_PATH='/studio-rev.csv'
REV=b'value\n2\n5\n10\n17\n26\n38\n'
CERT=CUSTOM_SOURCE+' expect '+' '.join(map(str,CUSTOM))

# Default unmaximized Studio window is (200,64,1520,900), derived from actual
# shell_raise and scientific layout. Mouse hits exercise the actual shared
# layout—not an alternate test-only backend or a browser mock-up.
NAV_DISC=(360,519);NAV_SCAN=(360,591)
POLY=(770,317);REC=(1127,317);CONIC=(1485,317)
EDIT=(865,410);STARTER=(1400,410);SAVE_CSV=(865,462);IMPORT_CSV=(1400,462);SAVE=(865,826);REPLAY=(1400,826)
RUN=(1605,910);GUIDE=(1458,910);BACK=(628,910)
SCAN_EDIT=(865,359)

def receipt(r):return 'NX14:MATH_DONE:'+':'.join(map(str,r))+'\n'
def click(vm,xy,marker):
    after=len(vm.text());vm.mouse(1920,1080,*xy);vm.wait(marker,after=after);return after

def enter(vm,marker):
    after=len(vm.text());vm.key('ret');vm.wait(marker,after=after);return after

def open_studio(vm):
    vm.wait('NX02:FRAMEBUFFER_DONE');after=len(vm.text());vm.key('7');vm.wait('NX02:VIEW:6',after=after)
    click(vm,NAV_DISC,'NX02:STUDIO_SELECTED:4')

def replace_editor(vm,old,new):
    # Editor starts at end; backspace is native cursor-aware. No injected
    # memory writes or host-side replacement of guest file bytes.
    vm.key('end');time.sleep(.15)
    for _ in old:vm.key('backspace');time.sleep(.12)
    mapping={' ':'spc','/':'slash','.':'dot','-':'minus'}
    for c in new:vm.key(mapping.get(c,c));time.sleep(.12)

def capture(vm,name):
    time.sleep(.4);return shell_ppm(vm.shot(name),name.removeprefix('desktop-'))

def safe(vm):
    assert 'NX02:PANIC' not in vm.text() and 'NEXUS:PANIC' not in vm.text() and 'NX02:ATA_PHASE_FAILURE' not in vm.text()

def run(disk,state_path,out,firmware,vars):
    out.mkdir(parents=True,exist_ok=True);checks=[];shots=[]
    with tempfile.TemporaryDirectory(prefix='nx15studio-') as td:
        root=Path(td);state=root/'state.raw';shutil.copyfile(state_path,state)
        vm=VM(root,disk,state,firmware,vars,'r15-studio-boot1',out)
        try:
            open_studio(vm)
            before=click(vm,RUN,receipt(P));vm.wait('NX15:STUDIO_EQUATION:y(n) = 3 + 3*n',after=before);vm.wait('NX15:STUDIO_EQUATION: + 2*C(n,2)',after=before);checks.append({'mouse_discovery':'polynomial','receipt':P});shots.append(capture(vm,'desktop-r15-studio-poly'))
            click(vm,REC,'NX15:STUDIO_MATH_FAMILY:2');before=click(vm,RUN,receipt(R));vm.wait('NX15:STUDIO_EQUATION:y(n) = y(n-1) + y(n-2)',after=before);checks.append({'mouse_discovery':'recurrence','receipt':R});shots.append(capture(vm,'desktop-r15-studio-recurrence'))
            click(vm,CONIC,'NX15:STUDIO_MATH_FAMILY:3');before=click(vm,RUN,receipt(L));vm.wait('NX15:STUDIO_EQUATION:1 + 2*x',after=before);vm.wait('NX15:STUDIO_EQUATION: - y = 0',after=before);checks.append({'mouse_discovery':'line/conic','receipt':L});shots.append(capture(vm,'desktop-r15-studio-conic'))
            # Custom data through the native in-memory editor. Enter returns
            # directly to the Studio, not a second unexplained terminal step.
            click(vm,POLY,'NX15:STUDIO_MATH_FAMILY:1');click(vm,EDIT,'NX15:STUDIO_EDITOR_OPEN:1');replace_editor(vm,P_SOURCE,CUSTOM_SOURCE)
            before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait(receipt(CUSTOM),after=before);checks.append({'custom_editor_discovery':True,'receipt':CUSTOM});shots.append(capture(vm,'desktop-r15-studio-custom'))
            # Mouse-driven CSV authoring persists the customized observations;
            # save does not disable the independently admitted certificate.
            click(vm,SAVE_CSV,'NX15:STUDIO_EDITOR_OPEN:5');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait('NX19:STUDIO_DATASET_SAVED:'+CSV_PATH,after=before)
            shots.append(capture(vm,'desktop-r19-studio-dataset-saved'))
            click(vm,SAVE_CSV,'NX15:STUDIO_EDITOR_OPEN:5');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait('NX19:STUDIO_DATASET_SAVE_REFUSED',after=before)
            click(vm,IMPORT_CSV,'NX15:STUDIO_EDITOR_OPEN:6');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait(receipt(CUSTOM),after=before);vm.wait('NX19:STUDIO_DATASET_IMPORTED:'+CSV_PATH,after=before)
            checks.append({'gui_csv_create_import':True,'no_overwrite':True,'receipt':CUSTOM})
            shots.append(capture(vm,'desktop-r19-studio-dataset-import'))
            click(vm,SAVE,'NX15:STUDIO_EDITOR_OPEN:3');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait('NX15:STUDIO_CERTIFICATE_SAVED:'+PATH,after=before);checks.append({'mouse_save':PATH});shots.append(capture(vm,'desktop-r15-studio-saved'))
            click(vm,REPLAY,'NX15:STUDIO_EDITOR_OPEN:4');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait('NX15:STUDIO_CERTIFICATE_REPLAYED:'+PATH,after=before);vm.wait(receipt(CUSTOM),after=before);checks.append({'mouse_replay':True,'receipt':CUSTOM})
            # Holdout mutation must deliberately abstain and disable save.
            click(vm,EDIT,'NX15:STUDIO_EDITOR_OPEN:1');replace_editor(vm,CUSTOM_SOURCE,CUSTOM_BAD);before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait(receipt(ABSTAIN),after=before);checks.append({'abstained_after_custom_edit':True,'receipt':ABSTAIN});shots.append(capture(vm,'desktop-r15-studio-abstain'))
            before=len(vm.text());vm.mouse(1920,1080,*SAVE);time.sleep(.4);assert 'NX15:STUDIO_EDITOR_OPEN:3' not in vm.text()[before:]
            # Persist an edited, failing dataset under a distinct new name;
            # import must abstain and leave the incumbent dataset untouched.
            click(vm,SAVE_CSV,'NX15:STUDIO_EDITOR_OPEN:5');replace_editor(vm,CSV_PATH,REV_PATH)
            before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait('NX19:STUDIO_DATASET_SAVED:'+REV_PATH,after=before)
            click(vm,IMPORT_CSV,'NX15:STUDIO_EDITOR_OPEN:6');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN')
            vm.wait(receipt(ABSTAIN),after=before);vm.wait('NX19:STUDIO_DATASET_IMPORTED:'+REV_PATH,after=before)
            before=len(vm.text());vm.mouse(1920,1080,*SAVE);time.sleep(.4);assert 'NX15:STUDIO_EDITOR_OPEN:3' not in vm.text()[before:]
            checks.append({'gui_csv_revision_abstained':True,'previous_file_preserved':True,'receipt':ABSTAIN})

            click(vm,REPLAY,'NX15:STUDIO_EDITOR_OPEN:4');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait(receipt(CUSTOM),after=before);checks.append({'disabled_stale_save_then_recovered':True,'receipt':CUSTOM})
            # Edit+cancel must keep previous result and not execute anything.
            click(vm,EDIT,'NX15:STUDIO_EDITOR_OPEN:1');replace_editor(vm,CUSTOM_SOURCE,CUSTOM_BAD);before=len(vm.text());vm.key('esc');vm.wait('NX15:STUDIO_EDITOR_CANCELLED',after=before);vm.wait('NX15:STUDIO_EDITOR_RETURN',after=before);assert 'NX14:MATH_DONE:' not in vm.text()[before:]
            click(vm,RUN,receipt(CUSTOM));checks.append({'cancel_kept_previous_input':True})
            # Exact native multi-family scan, no false global promotion.
            click(vm,NAV_SCAN,'NX02:STUDIO_SELECTED:5');before=click(vm,RUN,'NX15:STUDIO_SCAN_RESULT:1:1:3:2');vm.wait('NX14:MATH_SCAN:1:1',after=before);checks.append({'native_scan_both_fit':True});shots.append(capture(vm,'desktop-r15-studio-scan'))
            click(vm,SCAN_EDIT,'NX15:STUDIO_EDITOR_OPEN:2');replace_editor(vm,'3 1 1 1 1 1','5 1 1 2 3 5 8 13');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait('NX15:STUDIO_SCAN_RESULT:0:1:5:2',after=before);checks.append({'native_scan_custom_recurrence_only':True});shots.append(capture(vm,'desktop-r15-studio-scan-edit'))
            click(vm,GUIDE,'NX02:STUDIO_HELP');shots.append(capture(vm,'desktop-r15-studio-host-guide'));click(vm,BACK,'NX02:STUDIO_HOME')
            # Actual file bytes are read by native filesystem (not host writing).
            after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after);data=CERT.encode();vm.terminal('read '+PATH,f'NX02:FILE_READ:{len(data)}:{fnv(data)}');vm.terminal('read '+CSV_PATH,f'NX02:FILE_READ:{len(CSV)}:{fnv(CSV)}');vm.terminal('read '+REV_PATH,f'NX02:FILE_READ:{len(REV)}:{fnv(REV)}');safe(vm)
        finally:vm.close()
        vm=VM(root,disk,state,firmware,vars,'r15-studio-cold',out)
        try:
            open_studio(vm)
            click(vm,IMPORT_CSV,'NX15:STUDIO_EDITOR_OPEN:6');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait(receipt(CUSTOM),after=before);vm.wait('NX19:STUDIO_DATASET_IMPORTED:'+CSV_PATH,after=before)
            checks.append({'cold_gui_csv_import':True,'receipt':CUSTOM})
            shots.append(capture(vm,'desktop-r19-studio-cold-import'))
            click(vm,REPLAY,'NX15:STUDIO_EDITOR_OPEN:4');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait('NX15:STUDIO_CERTIFICATE_REPLAYED:'+PATH,after=before);vm.wait(receipt(CUSTOM),after=before);checks.append({'cold_mouse_replay':True,'receipt':CUSTOM});shots.append(capture(vm,'desktop-r15-studio-cold'))
            after=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=after);data=CERT.encode();vm.terminal('read '+PATH,f'NX02:FILE_READ:{len(data)}:{fnv(data)}');vm.terminal('copy '+PATH+' /bad.nq','NX02:FILE_OK:COPY');bad=CUSTOM.copy();bad[6]+=1;vm.terminal('write /bad.nq '+CUSTOM_SOURCE+' expect '+' '.join(map(str,bad)), 'NX02:FILE_OK:WRITE')
            after=len(vm.text());vm.key('7');vm.wait('NX02:VIEW:6',after=after);click(vm,NAV_DISC,'NX02:STUDIO_SELECTED:4');click(vm,REPLAY,'NX15:STUDIO_EDITOR_OPEN:4');replace_editor(vm,PATH,'/bad.nq');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait('NX14:MATH_REFUSED:5',after=before);vm.wait('NX15:STUDIO_CERTIFICATE_REPLAY_REFUSED',after=before);checks.append({'tamper_gui_replay_refused':True})
            click(vm,REPLAY,'NX15:STUDIO_EDITOR_OPEN:4');before=enter(vm,'NX15:STUDIO_EDITOR_RETURN');vm.wait(receipt(CUSTOM),after=before);checks.append({'cold_recovery_after_tamper':True});safe(vm)
        finally:vm.close()
    report={'schema':'nexus.r15.native-science-studio.v1','actual_QEMU':True,'mouse_first_discovery':3,'custom_data_editor':True,'native_scan':True,'gui_saved_certificate':True,'gui_csv_authoring_import_revision':True,'gui_csv_cold_import':True,'gui_cold_replay':True,'gui_tamper_refusal':True,'gui_stale_save_disabled':True,'gui_cancel_retained_input':True,'checks':checks,'screenshots':shots,'scope':'Bounded exact finite-data hypothesis; no universal theorem or actual hardware claim.'}
    (out/'r15-science-studio-acceptance.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('disk',type=Path);p.add_argument('state',type=Path);p.add_argument('out',type=Path);p.add_argument('--firmware',type=Path,default=Path('/usr/share/OVMF/OVMF_CODE_4M.fd'));p.add_argument('--vars',type=Path,default=Path('/usr/share/OVMF/OVMF_VARS_4M.fd'));a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars)

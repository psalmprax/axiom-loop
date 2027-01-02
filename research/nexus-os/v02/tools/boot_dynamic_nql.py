"""Actual guest exact mid-circuit measurement and classical feed-forward."""
import argparse,json,shutil,tempfile,time
from pathlib import Path
from boot_v02 import VM,shell_ppm

def run(disk,state_path,out,firmware,vars_template):
 out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix="nx11dynamic-") as td:
  root=Path(td);state=root/"state.raw";shutil.copyfile(state_path,state);vm=VM(root,disk,state,firmware,vars_template,"dynamic-nql",out)
  try:
   vm.wait("NX02:FRAMEBUFFER_DONE");off=len(vm.text());vm.key("5");vm.wait("NX02:VIEW:4",after=off)
   vm.terminal("dynamic-example /teleport.nqd","NX02:FILE_OK:DYNAMIC_EXAMPLE")
   expected="NX11:DYNAMIC_NQL_DONE:3:3:15:16:4:4:4:4:0:0:0:0"
   vm.terminal("dynamiceval /teleport.nqd",expected);time.sleep(.4);shot=shell_ppm(vm.shot("desktop-r11-dynamic-teleport"),"r11-dynamic-teleport")
   vm.terminal("run /teleport.nqd",expected)
   vm.terminal("dynamic-invalid-example /bad.nqd","NX02:FILE_OK:DYNAMIC_EXAMPLE");vm.terminal("dynamiceval /bad.nqd","NX11:DYNAMIC_NQL_REFUSED")
   vm.terminal("dynamiceval /teleport.nqd",expected)
   assert "NX02:PANIC" not in vm.text() and "NEXUS:PANIC" not in vm.text()
  finally:vm.close()
 report={"schema":"nexus.r11.dynamic-native.v1","actual_QEMU":True,"exact_teleport_plus_i_joint_numerators":[4,4,4,4,0,0,0,0],"denominator":16,"native_grammar_future_record_refusal":True,"native_file_run_dispatch":True,"screen_capture":shot}
 (out/"dynamic-nql-acceptance.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("disk",type=Path);p.add_argument("state",type=Path);p.add_argument("out",type=Path);p.add_argument("--firmware",type=Path,default=Path("/usr/share/OVMF/OVMF_CODE_4M.fd"));p.add_argument("--vars",type=Path,default=Path("/usr/share/OVMF/OVMF_VARS_4M.fd"));a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars)

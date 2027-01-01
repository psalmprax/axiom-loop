"""Actual guest exercises all seven optimized algorithm challengers, source files and refusal paths."""
import argparse,json,shutil,tempfile,time
from pathlib import Path
from boot_v02 import VM,shell_ppm

def marker(row):return 'NX12:ALGORITHM_DONE:'+':'.join(map(str,[row['kind'],len(row['values']),*row['values']]))+'\n'
def run(disk,state_path,out,firmware,vars_template,cases):
 out.mkdir(parents=True,exist_ok=True);rows=json.loads(cases.read_bytes())['cases'];screens=[];checks=[]
 assert len(rows)==14 and [row['kind'] for row in rows[:7]]==list(range(8,15))
 with tempfile.TemporaryDirectory(prefix='nx13alg-') as td:
  root=Path(td);state=root/'state.raw';shutil.copyfile(state_path,state);vm=VM(root,disk,state,firmware,vars_template,'algorithm-challengers',out)
  try:
   vm.wait('NX02:FRAMEBUFFER_DONE');off=len(vm.text());vm.key('5');vm.wait('NX02:VIEW:4',after=off)
   vm.terminal('algorithms','NX13:ALGORITHM_CHALLENGERS:7')
   for row in rows:
    name=row['command'].split()[0];expected=marker(row)
    vm.terminal('algo '+row['command'],expected,timeout=180);checks.append({'command':row['command'],'route':'native terminal','values':row['values']})
    if row['primary']:
     # showing selected meaningful page, not an external screenshot mock-up.
     page={'qft':1,'qpe':1,'grover':3,'shor':5,'vqe':1,'qaoa':3,'hhl':3}[name.removeprefix('opt-')]
     vm.terminal('algo-result '+str(page),'NX12:ALGORITHM_PAGE:'+str(page));time.sleep(.4);screens.append(shell_ppm(vm.shot('desktop-r13-'+name),'r13-'+name))
     vm.terminal('algo-example '+name+' /a.nqa','NX02:FILE_OK:ALGORITHM_EXAMPLE')
     vm.terminal('run /a.nqa',expected,timeout=180);checks.append({'command':row['command'],'route':'saved NEXUS-Q source','values':row['values']})
     vm.terminal('delete /a.nqa','NX02:FILE_OK:DELETE')
   for cmd in ['algo opt-qft 9 0 0 0','algo opt-qpe 3 2 2','algo opt-grover 3 1 2 1 1','algo opt-shor 15 3 4','algo opt-vqe 1 1 1 1 -10001','algo opt-qaoa 3 0','algo opt-hhl 2 0 1 1','algo opt-unknown 1']:
    vm.terminal(cmd,'NX12:ALGORITHM_REFUSED:');checks.append({'refused':cmd})
   vm.terminal('algo-result 1','NX12:ALGORITHM_PAGE_REFUSED')
   vm.terminal('create /bad.nqa','NX02:FILE_OK:CREATE');vm.terminal('write /bad.nqa algorithm opt-qft 2 4 0 0','NX02:FILE_OK:WRITE');vm.terminal('run /bad.nqa','NX12:ALGORITHM_REFUSED:');checks.append({'refused_saved_source':True})
   vm.terminal('algo '+rows[2]['command'],marker(rows[2]));checks.append({'post_refusal_recovery':True})
   assert 'NX02:PANIC' not in vm.text() and 'NEXUS:PANIC' not in vm.text()
  finally:vm.close()
 report={'schema':'nexus.r13.native-challengers.v1','actual_QEMU':True,'native_algorithms':7,'direct_successes':14,'saved_source_successes':7,'bad_direct_inputs':8,'bad_source_inputs':1,'stale_result_refused':True,'checks':checks,'screenshots':screens}
 (out/'challengers-acceptance.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('disk',type=Path);p.add_argument('state',type=Path);p.add_argument('out',type=Path);p.add_argument('cases',type=Path);p.add_argument('--firmware',type=Path,default=Path('/usr/share/OVMF/OVMF_CODE_4M.fd'));p.add_argument('--vars',type=Path,default=Path('/usr/share/OVMF/OVMF_VARS_4M.fd'));a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars,a.cases)

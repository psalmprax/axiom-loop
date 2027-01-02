"""Actual QEMU guest: discover hypotheses, holdout refusal, save and cold replay."""
import argparse
import json
import shutil
import tempfile
import time
from math import comb
from pathlib import Path
from boot_v02 import VM, fnv, shell_ppm


def row(kind, family, train, values, ncoeff, den, coeff, status=1):
    hold = (len(values) // 2 if kind == 3 else len(values)) - train
    return {'cmd': 'math-discover ' + family + ' ' + str(train) + ' ' + ' '.join(map(str, values)),
            'receipt': [kind, status, ncoeff, train, hold, den, *coeff, *([0] * (6-len(coeff)))]}


# Explicit exact identities, independent of the Rust solver and C result parser.
P = row(1, 'poly', 4, [3+3*n+2*comb(n, 2) for n in range(6)], 3, 1, [3, 3, 2])
R = row(2, 'recurrence', 5, [1, 1, 2, 3, 5, 8, 13], 2, 1, [1, 1])
L = row(3, 'conic', 3, [v for x in range(5) for v in (x, 2*x+1)], 3, 1, [1, 2, -1])
NEG_P = row(1, 'poly', 3, [-2-3*n for n in range(5)], 2, 1, [-2, -3])
RATIONAL = row(2, 'recurrence', 4, [64, 32, 16, 8, 4, 2], 1, 2, [1])
C = row(3, 'conic', 6, [3,4,-3,4,3,-4,-3,-4,4,3,4,-3,-4,3,-4,-3], 6, 1, [25,0,0,-1,0,-1])
CONSTANT_P = row(1, 'poly', 3, [1]*5, 1, 1, [1])
CONSTANT_R = row(2, 'recurrence', 3, [1]*5, 1, 1, [1])
ABSTAIN = [row(1, 'poly', 4, [3,6,11,18,28,38], 0, 0, [], 2),
           row(2, 'recurrence', 5, [1,1,2,3,5,8,14], 0, 0, [], 2),
           row(3, 'conic', 3, [0,1,1,3,2,5,3,8,4,9], 0, 0, [], 2)]
BAD = ['math-discover unknown 3 1 2 3 4 5', 'math-discover poly 2 0 1 2 1000001',
       'math-discover poly 2 0 1 2 9223372036854775808', 'math-discover conic 3 0 1 1 3 2 5 3 7 4',
       'math-discover recurrence 2 1 2 4 8', 'math-discover poly 99 0 1 2 3 4',
       'math-discover poly 2 1 - 3 4', 'math-discover poly 2 1 2 3 4 unexpected']


def marker(r, prefix='NX14:MATH_DONE'):
    return prefix + ':' + ':'.join(map(str, r['receipt'])) + '\n'


def saved(r):
    return r['cmd'] + ' expect ' + ' '.join(map(str, r['receipt']))


def open_terminal(vm):
    vm.wait('NX02:FRAMEBUFFER_DONE')
    off = len(vm.text()); vm.key('5'); vm.wait('NX02:VIEW:4', after=off)


def safe(vm):
    assert 'NX02:PANIC' not in vm.text() and 'NEXUS:PANIC' not in vm.text()
    assert 'NX02:ATA_PHASE_FAILURE' not in vm.text()


def run(disk, state_path, out, firmware, vars_template):
    out.mkdir(parents=True, exist_ok=True)
    screens, checks = [], []
    with tempfile.TemporaryDirectory(prefix='nx14math-') as td:
        root = Path(td); state = root/'state.raw'; shutil.copyfile(state_path, state)
        vm = VM(root, disk, state, firmware, vars_template, 'math-discovery-boot1', out)
        try:
            open_terminal(vm); vm.terminal('math-discoveries', 'NX14:MATH_CATALOG:3')
            for i, r in enumerate([P, R, L, NEG_P, RATIONAL, C]):
                vm.terminal(r['cmd'], marker(r)); checks.append({'route': 'native', **r})
                if i < 3 or i == 5:
                    vm.terminal('math-result 2', 'NX14:MATH_PAGE:2'); time.sleep(.4)
                    screens.append(shell_ppm(vm.shot(f'desktop-r14-math-{i}'), f'r14-math-{i}'))
            for family, r in [('poly',P),('recurrence',R),('conic',L)]:
                vm.terminal('math-example '+family+' /example.nq', 'NX02:FILE_OK:MATH_EXAMPLE')
                vm.terminal('run /example.nq', marker(r)); checks.append({'route':'saved example', **r})
                vm.terminal('delete /example.nq','NX02:FILE_OK:DELETE')
            after = len(vm.text())
            vm.terminal('math-scan sequence 3 1 1 1 1 1','NX14:MATH_SCAN:1:1\n')
            scan = vm.text()[after:]
            assert marker(CONSTANT_P,'NX14:MATH_SCAN_RECEIPT') in scan and marker(CONSTANT_R,'NX14:MATH_SCAN_RECEIPT') in scan
            checks.append({'route':'scan', 'two_supported_hypotheses':True,'receipts':[CONSTANT_P['receipt'],CONSTANT_R['receipt']]})
            vm.terminal('math-result 1','NX14:MATH_PAGE_REFUSED'); vm.terminal('math-save /none.nq','NX14:MATH_SAVE_REFUSED')
            for r in ABSTAIN:
                before = len(vm.text()); vm.terminal(r['cmd'], marker(r)); vm.wait('NX14:MATH_ABSTAIN', after=before)
                vm.terminal('math-result 1','NX14:MATH_PAGE_REFUSED'); checks.append({'route':'valid input, abstain', **r})
            for command in BAD:
                vm.terminal(command, 'NX14:MATH_REFUSED:'); checks.append({'route':'malformed input','cmd':command})
            vm.terminal('math-result 1','NX14:MATH_PAGE_REFUSED')
            # Persist the actual discovered conic and its exact canonical receipt.
            vm.terminal(C['cmd'],marker(C)); vm.terminal('math-save /conic.nq','NX02:FILE_OK:MATH_CERTIFICATE')
            data=saved(C).encode(); vm.terminal('read /conic.nq',f'NX02:FILE_READ:{len(data)}:{fnv(data)}')
            before=len(vm.text()); vm.terminal('run /conic.nq',marker(C)); vm.wait('NX14:MATH_CERTIFICATE_REPLAYED',after=before)
            checks.append({'route':'immediate certificate replay','exact_file_readback':True,**C})
            # R18: actual user dataset, canonical CSV and automatic certificate
            # persisted through the real native filesystem, not the IO double.
            csv=b'value\n3\n6\n11\n18\n27\n38\n'
            vm.terminal('math-data-help','NX18:DATASET_HELP')
            vm.terminal('math-dataset poly /obs.csv 3 6 11 18 27 38',f'NX18:DATASET_SAVED:1:6:{len(csv)}')
            vm.terminal('read /obs.csv',f'NX02:FILE_READ:{len(csv)}:{fnv(csv)}')
            before=len(vm.text());vm.terminal('math-import poly 4 /obs.csv /obs.nq','NX18:DATASET_CERTIFICATE_SAVED')
            assert marker(P) in vm.text()[before:]
            cert=saved(P).encode();vm.terminal('read /obs.nq',f'NX02:FILE_READ:{len(cert)}:{fnv(cert)}')
            vm.terminal('math-dataset poly /obs.csv 42','NX18:DATASET_REFUSED')
            vm.terminal('math-dataset-revise poly /obs.csv /obs2.csv 3 6 11 18 28 38','NX18:DATASET_SAVED:1:6:')
            before=len(vm.text());vm.terminal('math-import poly 4 /obs2.csv /no.nq','NX18:DATASET_CERTIFICATE_REFUSED')
            assert 'NX14:MATH_ABSTAIN' in vm.text()[before:]
            vm.terminal('math-result 1','NX14:MATH_PAGE_REFUSED')
            vm.terminal('read /obs.csv',f'NX02:FILE_READ:{len(csv)}:{fnv(csv)}')
            vm.terminal('delete /obs2.csv','NX02:FILE_OK:DELETE')
            checks.append({'route':'R18 native CSV user dataset, versioned revision, holdout refusal, no-overwrite and saved certificate','dataset_bytes':len(csv),'receipt_bytes':len(cert)})
            safe(vm)
        finally: vm.close()
        vm = VM(root,disk,state,firmware,vars_template,'math-discovery-cold',out)
        try:
            open_terminal(vm)
            vm.terminal('math-result 1','NX14:MATH_PAGE_REFUSED')
            data=saved(C).encode();vm.terminal('read /conic.nq',f'NX02:FILE_READ:{len(data)}:{fnv(data)}')
            before=len(vm.text());vm.terminal('run /conic.nq',marker(C));vm.wait('NX14:MATH_CERTIFICATE_REPLAYED',after=before)
            checks.append({'route':'cold certificate replay','exact_file_readback':True,**C})
            vm.terminal('read /obs.csv',f'NX02:FILE_READ:{len(csv)}:{fnv(csv)}')
            vm.terminal('math-import poly 4 /obs.csv',marker(P))
            before=len(vm.text());vm.terminal('run /obs.nq',marker(P));vm.wait('NX14:MATH_CERTIFICATE_REPLAYED',after=before)
            checks.append({'route':'R18 actual cold dataset import and certificate replay','exact_file_readback':True,**P})
            vm.terminal('run /conic.nq',marker(C))
            vm.terminal('math-result 4','NX14:MATH_PAGE:4');time.sleep(.4)
            screens.append(shell_ppm(vm.shot('desktop-r14-math-cold'),'r14-math-cold'))
            # A syntactically valid but wrong stored receipt must not be trusted.
            vm.terminal('copy /conic.nq /bad.nq','NX02:FILE_OK:COPY')
            bad=dict(C);bad['receipt']=list(C['receipt']);bad['receipt'][6]+=1
            vm.terminal('write /bad.nq '+saved(bad),'NX02:FILE_OK:WRITE')
            vm.terminal('run /bad.nq','NX14:MATH_REFUSED:5\n')
            vm.terminal('math-result 1','NX14:MATH_PAGE_REFUSED');vm.terminal('math-save /stale.nq','NX14:MATH_SAVE_REFUSED')
            checks.append({'route':'saved receipt tamper rejected','changed_coefficient':6,'stale_model_refused':True})
            vm.terminal('run /conic.nq',marker(C)); checks.append({'route':'recovery after refusal',**C})
            safe(vm)
        finally: vm.close()
    report={'schema':'nexus.r14.native-math-discovery.v1','actual_QEMU':True,'families':3,'direct_admitted':6,'examples_admitted':3,
            'valid_abstentions':3,'malformed_inputs':len(BAD),'sequence_cross_family_ambiguity_tested':True,
            'exact_saved_replay':True,'cold_saved_replay':True,'mutated_receipt_refused':True,'stale_result_refused':True,
            'checks':checks,'screenshots':screens,'science_scope':'Finite exact hypotheses; no universal equation or physical law inferred.'}
    (out/'math-discovery-acceptance.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))


if __name__ == '__main__':
    p=argparse.ArgumentParser(); p.add_argument('disk',type=Path);p.add_argument('state',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--firmware',type=Path,default=Path('/usr/share/OVMF/OVMF_CODE_4M.fd'));p.add_argument('--vars',type=Path,default=Path('/usr/share/OVMF/OVMF_VARS_4M.fd'))
    a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars)

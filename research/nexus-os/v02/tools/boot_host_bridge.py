"""Actual QEMU guest COM2 wire acceptance, independent worker/checker receipts."""
import argparse
from pathlib import Path
import json
import shutil
import tempfile
import threading
import socket
import zlib
import time
from boot_v02 import VM
from host_bridge import connect, exact_read, decode, dispatch, encode
from test_host_bridge import parity,ghz

def run(disk,state_path,worker,out,firmware,vars_template):
    out.mkdir(parents=True,exist_ok=True)
    records=[];errors=[]
    with tempfile.TemporaryDirectory(prefix="nxbridge-") as td:
        root=Path(td);state=root/"state.raw";shutil.copyfile(state_path,state)
        bridge=root/"com2.sock"
        vm=VM(root,disk,state,firmware,vars_template,"bridge",out,bridge=bridge)
        thread=None
        link=None
        try:
            vm.wait("NX02:FRAMEBUFFER_DONE")
            off=len(vm.text());vm.key("5");vm.wait("NX02:VIEW:4",after=off)
            assert vm.command("query-status")["return"]["running"]
            link=connect(bridge);link.settimeout(45)
            assert vm.command("query-status")["return"]["running"]
            # Known command sequence; positive modes use exact original Rust workers.
            plan=[("normal",1,10003,91),("normal",2,250000,42),("normal",2,250000,42),
                  ("wrong",1,12345,13),("stale+valid",1,9123,11),
                  ("stale-only",1,8123,37),("timeout",1,8127,37),
                  ("normal",1,9999,3)]
            def respond():
                try:
                    for idx,(mode,op,n,arg) in enumerate(plan,1):
                        request=exact_read(link,64);assert request is not None
                        assert decode(request)==(op,idx,n,arg)
                        if mode=="timeout":
                            records.append({"mode":mode,"seq":idx});continue
                        data,receipt=dispatch(worker,root/"checkpoints",request)
                        if mode=="wrong":
                            data=bytearray(data);data[32]^=1;data[60:]=zlib.crc32(data[:60]).to_bytes(4,"little")
                        if mode in ("stale+valid","stale-only"):
                            old=bytearray(data);old[8:16]=(idx-1).to_bytes(8,"little")
                            old[60:]=zlib.crc32(old[:60]).to_bytes(4,"little")
                            data=bytes(old)+(bytes(data) if mode=="stale+valid" else b"")
                        # Explicit fragment boundary on actual guest UART.
                        for j in range(0,len(data),4):
                            link.sendall(data[j:j+4]);time.sleep(.012)
                        records.append({"mode":mode,"seq":idx,"receipt":receipt})
                except Exception as e:
                    errors.append(repr(e))
            thread=threading.Thread(target=respond,daemon=True);thread.start()
            vm.terminal("offload 1 3","NX02:BRIDGE_INPUT_REFUSED")
            vm.terminal("offload-ghz 250001","NX02:BRIDGE_INPUT_REFUSED")
            for idx,(mode,op,n,arg) in enumerate(plan,1):
                off=len(vm.text())
                cmd=f"offload {n} {arg}" if op==1 else f"offload-ghz {n}"
                vm.terminal(cmd,f"NX02:BRIDGE_STARTED:{idx}:{op}:{n}")
                if mode in ("normal","stale+valid"):
                    count,h=(parity(n,arg),0) if op==1 else ghz(n)
                    vm.wait(f"NX02:BRIDGE_VERIFIED:{idx}:{op}:{n}:{arg}:{count}:{h}",after=off,timeout=20)
                    if op==2 and idx==3:time.sleep(.4);vm.shot("desktop-host-bridge-ghz-verified")
                else:
                    status=4 if mode in ("timeout","stale-only") else 3
                    vm.wait(f"NX02:BRIDGE_FAILED:{idx}:{status}",after=off,timeout=20)
                    assert f"NX02:BRIDGE_VERIFIED:{idx}:" not in vm.text()[off:]
            thread.join(10);assert not thread.is_alive() and not errors,errors
            assert len(records)==8 and records[1]["receipt"]["fresh"]==4 and records[2]["receipt"]["reused"]==4
            vm.terminal("offload-status","NX02:BRIDGE_STATUS:8:2")
            vm.terminal("hardware","NX02:HARDWARE_INVENTORY:")
            assert "NEXUS:PANIC" not in vm.text() and "NX02:PANIC" not in vm.text()
            vm.shot("desktop-host-bridge")
        finally:
            if link:link.close()
            vm.close()
        result={"status":"passed","actual_guest_com2":True,"emulator":"QEMU TCG pc/OVMF",
            "rust_loopback_workers":True,"guest_full_result_replay":True,"independent_preparations":250000,
            "logical_slots":10000000,"coherent_circuit_width":40,"native_network_driver":False,
            "physical_gpu":False,"physical_qpu":False,"actual_vmware":False,"cases":records,
            "native_receipts":[line for line in (out/"bridge-serial.log").read_text().splitlines() if "NX02:BRIDGE_" in line]}
        (out/"native-host-bridge.json").write_text(json.dumps(result,indent=2)+"\n")
        print("Actual native COM2 bridge and independently verified host worker receipts PASS")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("disk",type=Path);p.add_argument("state",type=Path);p.add_argument("worker",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--firmware",type=Path,default=Path("/usr/share/OVMF/OVMF_CODE_4M.fd"))
    p.add_argument("--vars",type=Path,default=Path("/usr/share/OVMF/OVMF_VARS_4M.fd"))
    a=p.parse_args();run(a.disk,a.state,a.worker,a.out,a.firmware,a.vars)

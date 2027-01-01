"""Actual QEMU RTL8139 DMA + guest Ethernet/ARP/IP/UDP private wire test."""
import argparse,json,threading,socket,tempfile,shutil,time,hashlib,traceback
from pathlib import Path
from boot_v02 import VM
from host_net import *

def run(disk,state_path,out,firmware,vars_template):
    out.mkdir(parents=True,exist_ok=True)
    records=[];errors=[];bootlog=[];host_frames=0
    plan=[("normal",10003,91),("wrong",12345,13),("stale+valid",9123,11),
          ("bad-checksum+valid",8123,37),("timeout",8127,37),("ring-wrap",8888,255),("normal",9999,3)]
    with tempfile.TemporaryDirectory(prefix="nx11net-") as td:
        root=Path(td);state=root/"state.raw";shutil.copyfile(state_path,state)
        parent,child=socket.socketpair();parent.settimeout(45)
        vm=VM(root,disk,state,firmware,vars_template,"native-net",out,net_fd=child.fileno())
        child.close()
        def responder():
            nonlocal host_frames
            expected=0
            try:
                while expected<len(plan):
                    frame=recv_eth(parent)
                    if frame is None:raise EOFError("guest link closed")
                    host_frames+=1
                    if host_frames>400:raise ValueError("fixture frame budget")
                    if frame[12:14]==b"\x08\x06":
                        try:x=arp_reply(frame)
                        except ValueError:
                            bootlog.append(frame[:42].hex());continue
                        send_eth(parent,x);continue
                    try:seq,n,mask=parse_guest(frame)
                    except (ValueError,AssertionError):
                        bootlog.append(frame[:90].hex());continue
                    mode,nn,mm=plan[expected];expected+=1
                    assert (seq,n,mask)==(expected,nn,mm),(expected,seq,n,mask)
                    count=parity_brute(n,mask);good=reply_frame(seq,n,mask,count)
                    records.append({"mode":mode,"seq":seq,"n":n,"mask":mask,"count":count})
                    if mode=="timeout":continue
                    if mode=="wrong":send_eth(parent,reply_frame(seq,n,mask,count^1));continue
                    if mode=="stale+valid":
                        send_eth(parent,reply_frame(seq-1,n,mask,count));time.sleep(.03)
                    if mode=="bad-checksum+valid":
                        bad=bytearray(good);bad[-1]^=1;send_eth(parent,bytes(bad));time.sleep(.03)
                    if mode=="ring-wrap":
                        bad=bytearray(good);bad[-1]^=1
                        # 104 received records of 100 bytes each force the 8KiB
                        # RX ring over its boundary. Pace below guest poll rate.
                        for j in range(104):
                            send_eth(parent,bytes(bad));time.sleep(.012)
                    send_eth(parent,good)
            except Exception:
                errors.append(traceback.format_exc())
        thread=threading.Thread(target=responder,daemon=True);thread.start()
        def entry(line):
            after=len(vm.text());vm.key("ret");vm.wait("NX02:COMMAND_READY",after=after)
            for c in line:
                vm.key({" ":"spc","-":"minus"}.get(c,c));time.sleep(.12)
            after=len(vm.text());vm.key("ret")
            m=vm.wait_line(r"(NX11:NET_(?:STARTED:[0-9]+:[0-9]+|UNAVAILABLE:[0-9]+|INPUT_REFUSED|BUSY))",after=after,timeout=15)
            return m[1],after
        try:
            vm.wait("NX02:FRAMEBUFFER_DONE")
            pci=vm.command("query-pci")["return"]
            (out/"native-net-pci.json").write_text(json.dumps(pci,indent=2)+"\n")
            assert any(dev.get("id",{}).get("vendor")==0x10ec and dev.get("id",{}).get("device")==0x8139 for bus in pci for dev in bus.get("devices",[]))
            off=len(vm.text());vm.key("5");vm.wait("NX02:VIEW:4",after=off)
            assert entry("netcalc 0 1")[0]=="NX11:NET_INPUT_REFUSED"
            assert entry("netcalc 100000001 1")[0]=="NX11:NET_INPUT_REFUSED"
            for seq,(mode,n,mask) in enumerate(plan,1):
                started,off=entry(f"netcalc {n} {mask}")
                assert started==f"NX11:NET_STARTED:{seq}:{n}",started
                if mode in ("wrong","timeout"):
                    status=4 if mode=="wrong" else 5
                    vm.wait_line(rf"NX11:NET_FAILED:{seq}:{status}:[0-9]+:[0-9]+:[0-9]+:[0-9]+",after=off,timeout=20)
                    assert f"NX11:NET_VERIFIED:{seq}:" not in vm.text()[off:]
                else:
                    count=parity_brute(n,mask)
                    m=vm.wait_line(rf"NX11:NET_VERIFIED:{seq}:{n}:{mask}:{count}:([0-9]+):([0-9]+):([0-9]+)",after=off,timeout=20)
                    tx,rx,ignored=map(int,m.groups())
                    assert tx>=2 and rx>=2,(tx,rx,ignored)
                    if mode=="stale+valid" or mode=="bad-checksum+valid":assert ignored>=1
                    if mode=="ring-wrap":
                        assert ignored>=104 and rx>=106,(tx,rx,ignored)
                        vm.shot("desktop-r11-native-udp-ring")
                    if seq==len(plan):vm.shot("desktop-r11-native-udp-verified")
            thread.join(10);assert not thread.is_alive() and not errors and len(records)==len(plan),(errors,records)
            vm.terminal("netstatus",f"NX11:NET_STATUS:{len(plan)}:3:0")
            assert "NX02:PANIC" not in vm.text() and "NEXUS:PANIC" not in vm.text()
        finally:
            parent.close();vm.close()
            (out/"native-net-host-frames.json").write_text(json.dumps({"records":records,"errors":errors,"ignored_boot_frames":bootlog,"total_rx_frames":host_frames},indent=2)+"\n")
        # No device must fail closed in a normal offline VM.
        virgin=root/"offline-state.raw";shutil.copyfile(state_path,virgin)
        offline=VM(root,disk,virgin,firmware,vars_template,"native-net-offline",out)
        try:
            offline.wait("NX02:FRAMEBUFFER_DONE")
            off=len(offline.text());offline.key("5");offline.wait("NX02:VIEW:4",after=off)
            offline.terminal("netcalc 100 1","NX11:NET_UNAVAILABLE:")
        finally:offline.close()
        lines=[l for l in (out/"native-net-serial.log").read_text().splitlines() if l.startswith("NX11:NET_")]
        result={"status":"passed","actual_QEMU_RTL8139_DMA":True,"actual_Ethernet_ARP_IPv4_UDP":True,
                "physical_device":False,"internet_route":False,"native_TCP_stack":False,"qpu":False,
                "validated_requests":5,"wrong_refused":1,"timeout_refused":1,"ring_wrap_104_ignored":True,
                "offline_device_refused":True,"native_receipts":lines,"host_requests":records,
                "screenshots":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (out/"desktop-r11-native-udp-ring.ppm",out/"desktop-r11-native-udp-verified.ppm")}}
        (out/"native-net-acceptance.json").write_text(json.dumps(result,indent=2)+"\n")
        print("Actual native RTL8139 DMA Ethernet/ARP/IPv4/UDP verified private link PASS")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("disk",type=Path);p.add_argument("state",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--firmware",type=Path,default=Path("/usr/share/OVMF/OVMF_CODE_4M.fd"));p.add_argument("--vars",type=Path,default=Path("/usr/share/OVMF/OVMF_VARS_4M.fd"));a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars)

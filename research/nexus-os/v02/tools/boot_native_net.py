"""Actual QEMU RTL8139/E1000 DMA + guest Ethernet/ARP/IP/UDP private wire test."""
import argparse,json,threading,socket,tempfile,shutil,time,hashlib,traceback
from pathlib import Path
from boot_v02 import VM
from host_net import *

def dimensions(path):
    with path.open('rb') as f:
        assert f.readline().strip()==b'P6';w,h=map(int,f.readline().split())
        assert f.readline().strip()==b'255' and len(f.read())==w*h*3
    return w,h

def panel(vm,tag,adapter,devices):
    w,h=dimensions(vm.shot(tag+"-before"))
    off=len(vm.text());vm.mouse(w,h,logical_x=1230,logical_y=25)
    m=vm.wait_line(r'NX15:NET_UI:(\d+):(\d+):(\d+):(\d+):(\d+):(\d+):(\d+):(\d+)',after=off)
    vm.wait("NX15:NETWORK_PANEL_OPEN",after=off);vm.wait("NX02:SHELL_OPEN:3",after=off)
    version,count,a,link,driver,flags,vendor,device=map(int,m.groups())
    assert (version,count,a)==(1,devices,adapter),(tag,m.groups())
    assert link in (0,1,2)
    if not adapter:assert (link,driver,flags,vendor,device)==(0,0,0,0,0)
    if adapter==4:assert (link,driver,flags)==(0,0,0)
    vm.shot(tag)
    return dict(adapter=a,devices=count,link=link,driver=driver,flags=flags,vendor=vendor,device=device,
                panel_screenshot=tag+".ppm")

def netinfo(vm,expected_adapter,expected_count,expected_mac=GUEST):
    off=len(vm.text());vm.terminal("netinfo","NX15:NET_INVENTORY:",timeout=15)
    p=vm.wait_line(r'NX15:NET_INVENTORY:(\d+):(\d+):(\d+):(\d+):(\d+):(\d+):(\d+):(\d+):(\d+):(\d+):'
                   r'(\d+):(\d+):(\d+):(\d+):(\d+):(\d+)',after=off,timeout=15)
    n,a,link,driver,flags,v,d,b,sl,f,*mac=map(int,p.groups())
    assert (a,n)==(expected_adapter,expected_count)
    assert all(0<=x<=255 for x in mac) and link in (0,1,2)
    if flags&2:assert bytes(mac)==expected_mac
    else:assert mac==[0]*6
    return dict(adapter=a,devices=n,link=link,driver=driver,flags=flags,vendor=v,device=d,bus=b,slot=sl,function=f,mac=mac)

def run(disk,state_path,out,firmware,vars_template,model="rtl8139"):
    adapter,pci_id=(1,(0x10ec,0x8139)) if model=="rtl8139" else (2,(0x8086,0x100e))
    inventory={}

    out.mkdir(parents=True,exist_ok=True)
    records=[];errors=[];bootlog=[];host_frames=0
    plan=[("normal",10003,91),("wrong",12345,13),("stale+valid",9123,11),
          ("bad-checksum+valid",8123,37),("timeout",8127,37),("ring-wrap",8888,255),("normal",9999,3)]
    with tempfile.TemporaryDirectory(prefix="nx11net-") as td:
        root=Path(td);state=root/"state.raw";shutil.copyfile(state_path,state)
        parent,child=socket.socketpair();parent.settimeout(45)
        vm=VM(root,disk,state,firmware,vars_template,"native-net",out,net_fd=child.fileno(),net_model=model)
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
            assert any((dev.get("id",{}).get("vendor"),dev.get("id",{}).get("device"))==pci_id for bus in pci for dev in bus.get("devices",[]))
            if model=="e1000":
                inventory["panel"]=panel(vm,"desktop-r15-e1000-network",adapter,1)
                assert inventory["panel"]["driver"] in (1,2)
                # Compare actual carrier changes when the device status is
                # safely observable. Unknown initial status remains honest.
                if inventory["panel"]["link"]==2:
                    vm.command("set_link",{"name":"nqnic","up":False});time.sleep(.4)
                    inventory["link_down"]=panel(vm,"desktop-r15-e1000-link-down",adapter,1)
                    assert inventory["link_down"]["link"]==1
                    vm.command("set_link",{"name":"nqnic","up":True});time.sleep(.4)
                    inventory["link_up"]=panel(vm,"desktop-r15-e1000-link-up",adapter,1)
                    assert inventory["link_up"]["link"]==2
            off=len(vm.text());vm.key("5");vm.wait("NX02:VIEW:4",after=off)
            if model=="e1000":inventory["native"]=netinfo(vm,adapter,1)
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
            if model=="e1000":inventory["after_fixture"]=netinfo(vm,adapter,1)
            assert "NX02:PANIC" not in vm.text() and "NEXUS:PANIC" not in vm.text()
        finally:
            parent.close();vm.close()
            (out/"native-net-host-frames.json").write_text(json.dumps({"records":records,"errors":errors,"ignored_boot_frames":bootlog,"total_rx_frames":host_frames},indent=2)+"\n")
        # No device must fail closed in a normal offline VM.
        virgin=root/"offline-state.raw";shutil.copyfile(state_path,virgin)
        offline=VM(root,disk,virgin,firmware,vars_template,"native-net-offline",out)
        try:
            offline.wait("NX02:FRAMEBUFFER_DONE")
            if model=="e1000":inventory["offline_panel"]=panel(offline,"desktop-r15-no-network",0,0)
            off=len(offline.text());offline.key("5");offline.wait("NX02:VIEW:4",after=off)
            if model=="e1000":inventory["offline_native"]=netinfo(offline,0,0)
            offline.terminal("netcalc 100 1","NX11:NET_UNAVAILABLE:")
        finally:offline.close()
        if model=="e1000":
            # A different real emulated NIC is detected but not silently
            # considered usable. All links remain private socketpair wires.
            other_state=root/"other-state.raw";shutil.copyfile(state_path,other_state)
            parent2,child2=socket.socketpair()
            other=VM(root,disk,other_state,firmware,vars_template,"native-net-unsupported",out,net_fd=child2.fileno(),net_model="virtio-net-pci")
            child2.close()
            try:
                other.wait("NX02:FRAMEBUFFER_DONE")
                inventory["unsupported_panel"]=panel(other,"desktop-r15-unsupported-network",4,1)
                off=len(other.text());other.key("5");other.wait("NX02:VIEW:4",after=off)
                inventory["unsupported_native"]=netinfo(other,4,1)
                other.terminal("netcalc 100 1","NX11:NET_UNAVAILABLE:")
                assert "NX11:NET_STARTED:" not in other.text() and "NX11:NET_VERIFIED:" not in other.text()
            finally:parent2.close();other.close()
        if model=="e1000":
            # QEMU generic MAC is visible as Ethernet/status only, not the
            # dedicated fixed-MAC calculator transport. No external network.
            gen_state=root/"generic-state.raw";shutil.copyfile(state_path,gen_state)
            parent3,child3=socket.socketpair();parent3.settimeout(.2)
            gen=VM(root,disk,gen_state,firmware,vars_template,"native-net-generic-e1000",out,net_fd=child3.fileno(),
                   net_model="e1000",net_mac="52:54:00:44:55:66")
            child3.close()
            try:
                gen.wait("NX02:FRAMEBUFFER_DONE")
                inventory["generic_panel"]=panel(gen,"desktop-r15-generic-e1000",2,1)
                assert inventory["generic_panel"]["driver"]==2
                off=len(gen.text());gen.key("5");gen.wait("NX02:VIEW:4",after=off)
                inventory["generic_native"]=netinfo(gen,2,1,bytes.fromhex("525400445566"))
                assert inventory["generic_native"]["driver"]==2
                gen.terminal("netcalc 100 1","NX11:NET_UNAVAILABLE:4")
                assert "NX11:NET_STARTED:" not in gen.text() and "NX11:NET_VERIFIED:" not in gen.text()
                packets=[]
                try:
                    for _ in range(32):
                        p=recv_eth(parent3)
                        if p is None:break
                        packets.append(p)
                except socket.timeout:pass
                for p in packets:
                    try:
                        arp_reply(p)
                    except ValueError:pass
                    else:raise AssertionError("generic adapter emitted fixed fixture ARP")
                    try:
                        parse_guest(p)
                    except (ValueError,AssertionError):pass
                    else:raise AssertionError("generic adapter emitted fixed fixture UDP")
                inventory["generic_fixed_fixture_frames"]=0
            finally:parent3.close();gen.close()
        lines=[l for l in (out/"native-net-serial.log").read_text().splitlines() if l.startswith("NX11:NET_")]
        result={"status":"passed","actual_QEMU_RTL8139_DMA":model=="rtl8139","actual_QEMU_E1000_DMA":model=="e1000","actual_Ethernet_ARP_IPv4_UDP":True,
                "physical_device":False,"internet_route":False,"native_TCP_stack":False,"qpu":False,
                "validated_requests":5,"wrong_refused":1,"timeout_refused":1,"ring_wrap_104_ignored":True,
                "offline_device_refused":True,"inventory":inventory,"native_receipts":lines,"host_requests":records,
                "screenshots":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (out/"desktop-r11-native-udp-ring.ppm",out/"desktop-r11-native-udp-verified.ppm")}}
        (out/"native-net-acceptance.json").write_text(json.dumps(result,indent=2)+"\n")
        print(f"Actual native {model} DMA Ethernet/ARP/IPv4/UDP verified private link PASS")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("disk",type=Path);p.add_argument("state",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--model",choices=("rtl8139","e1000"),default="rtl8139");p.add_argument("--firmware",type=Path,default=Path("/usr/share/OVMF/OVMF_CODE_4M.fd"));p.add_argument("--vars",type=Path,default=Path("/usr/share/OVMF/OVMF_VARS_4M.fd"));a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars,a.model)

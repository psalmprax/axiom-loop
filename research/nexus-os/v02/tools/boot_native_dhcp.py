"""Actual QEMU-only R17 device test, private socket Ethernet (no external network).
A valid result establishes DORA + gateway ARP + teardown, not an installed route."""
import argparse,json,threading,socket,tempfile,shutil,time,traceback,re,select
from pathlib import Path
from boot_v02 import VM
from host_net import recv_eth,send_eth
from host_dhcp import *
MAC=bytes.fromhex("525400445566")
ADDRESS=ip("10.47.0.17")
MASK=ip("255.255.255.0")
ROUTER=ip("10.47.0.1")
DNS=ip("10.47.0.53")
SERVER=ip("10.47.0.2")
LEASE=600

def busy_probe(root,disk,state,firmware,vars_template,out):
    """Ordinary E1000 boot is the prior-firmware DMA refusal control.
    No packet is answered, and no guest/hypervisor PCI write is attempted."""
    before=[];after=[];errors=[];stop=threading.Event()
    parent,child=socket.socketpair();parent.settimeout(45)
    vm=VM(root,disk,state,firmware,vars_template,"native-dhcp-busy",out,
          net_fd=child.fileno(),net_model="e1000",net_mac="52:54:00:44:55:66")
    child.close()
    def observer():
        try:
            while not stop.is_set():
                if not select.select([parent],[],[],.1)[0]:continue
                f=recv_eth(parent)
                if f is None:break
                (after if "NEXUS:EXIT_BOOT_SERVICES_OK" in vm.text() else before).append(f.hex())
                assert len(before)+len(after)<=100
        except Exception:
            if not stop.is_set():errors.append(traceback.format_exc())
    th=threading.Thread(target=observer,daemon=True);th.start()
    try:
        vm.wait("NX02:FRAMEBUFFER_DONE")
        vm.key("5");vm.wait("NX02:VIEW:4")
        vm.terminal("netdhcp","NX17:DHCP_UNAVAILABLE:8",timeout=10)
        vm.terminal("netip","NX17:DHCP_IP:0:7:0")
        time.sleep(.5)
        assert not after and not errors and "NX17:DHCP_STARTED:" not in vm.text(),(after,errors)
    finally:
        stop.set();vm.close();parent.close();th.join(2)
        (out/"native-dhcp-busy-wire.json").write_text(json.dumps({"firmware_pre_exit_frames":before,
              "post_exit_packet_hex":after,"errors":errors,"serial":vm.text()},indent=2)+"\n")

def run(disk,state_path,out,firmware,vars_template):
    out.mkdir(parents=True,exist_ok=True)
    records=[];errors=[];frames=[];firmware_frames=[];unexpected=[];xids={};stop=threading.Event()
    with tempfile.TemporaryDirectory(prefix="nx17dhcp-") as td:
        root=Path(td);state=root/"state.raw";shutil.copyfile(state_path,state)
        busy_probe(root,disk,state,firmware,vars_template,out)
        parent,child=socket.socketpair();parent.settimeout(45)
        vm=VM(root,disk,state,firmware,vars_template,"native-dhcp-r17",out,
              net_fd=child.fileno(),net_model="e1000",net_mac="52:54:00:44:55:66",no_nic_rom=True)
        child.close()
        # The BIOS/OVMF may emit PXE or other frames before ExitBootServices.
        # Neither classify nor answer them as the guest protocol. Admission on
        # the private wire is keyed to the exact guest-emitted started receipt.
        armed=[0]
        def responder():
            try:
                while not stop.is_set():
                    if not select.select([parent],[],[],.1)[0]:continue
                    f=recv_eth(parent)
                    if f is None:break
                    serial=vm.text()
                    if "NEXUS:EXIT_BOOT_SERVICES_OK" not in serial:
                        firmware_frames.append(f.hex())
                        assert len(firmware_frames)<=100,"firmware frame budget"
                        continue
                    frames.append(f.hex());assert len(frames)<=100
                    # A post-EBS unsolicited frame during idle/default refusal
                    # is a failure, even if it is not DHCP. Never answer it.
                    if not armed[0]:
                        unexpected.append({"phase":"post-EBS-idle","frame":f.hex()})
                        continue
                    match=re.search(r"NX17:DHCP_STARTED:"+str(armed[0])+r":(\d+)\r?\n",serial)
                    if not match:
                        unexpected.append({"phase":"before-started","frame":f.hex()})
                        continue
                    expected_xid=int(match[1])
                    if f[12:14]==b"\x08\x06":
                        assert armed[0]==1 and xids.get(expected_xid)==1 and f[22:28]==MAC and f[28:32]==ipv(ADDRESS) and f[38:42]==ipv(ROUTER)
                        send_eth(parent,arp(MAC,ADDRESS,ROUTER+1));time.sleep(.03)
                        send_eth(parent,arp(MAC,ADDRESS,ROUTER));records.append("arp");continue
                    xid,fields=parse_client(f,MAC)
                    assert xid==expected_xid,(xid,expected_xid)
                    mode=xids.setdefault(xid,armed[0]);assert mode==armed[0] and mode<=3
                    typ=fields[53][0]
                    if mode==3:continue
                    if typ==1:
                        send_eth(parent,reply(MAC,xid^1));time.sleep(.03)
                        send_eth(parent,reply(MAC,xid));records.append("offer")
                    else:
                        assert typ==3 and fields[50]==ipv(ADDRESS) and fields[54]==ipv(SERVER)
                        send_eth(parent,reply(MAC,xid,5,source_mac=GATEWAY_MAC));time.sleep(.03)
                        send_eth(parent,reply(MAC,xid,5 if mode==1 else 6));records.append("ack" if mode==1 else "nak")
            except Exception:
                if not stop.is_set():errors.append(traceback.format_exc())
        th=threading.Thread(target=responder,daemon=True);th.start()
        try:
            vm.wait("NX02:FRAMEBUFFER_DONE")
            vm.key("5");vm.wait("NX02:VIEW:4")
            vm.terminal("netip","NX17:DHCP_IP:0:0:0")
            vm.terminal("netcalc 100 1","NX11:NET_UNAVAILABLE:4")
            # Require a quiet post-EBS idle/default command window before
            # arming the responder. Firmware frames have their own journal.
            time.sleep(.5)
            assert not frames and not unexpected and not errors,(frames,unexpected,errors)
            armed[0]=1
            off=len(vm.text());vm.terminal("netdhcp","NX17:DHCP_STARTED:1:")
            m=vm.wait_line(r"NX17:DHCP_VERIFIED:1:(\d+):(\d+):(\d+):(\d+):(\d+):(\d+):(\d+):(\d+):(\d+):(\d+)",after=off,timeout=30)
            a,mask,g,dns,server,lease,tx,rx,ignored,stopped=map(int,m.groups())
            assert (a,mask,g,dns,server,lease)==(ADDRESS,MASK,ROUTER,DNS,SERVER,LEASE)
            assert tx>=3 and rx>=6 and ignored>=3 and stopped==1
            armed[0]=0
            vm.terminal("netip","NX17:DHCP_IP:1:4:1");vm.shot("desktop-dhcp-receipt")
            armed[0]=2
            off=len(vm.text());vm.terminal("netdhcp","NX17:DHCP_STARTED:2:")
            m=vm.wait_line(r"NX17:DHCP_FAILED:2:5:(\d+):(\d+):(\d+):(\d+):(\d+)",after=off,timeout=30)
            assert int(m[5])==1
            armed[0]=0
            vm.terminal("netip","NX17:DHCP_IP:0:5:2")
            armed[0]=3
            off=len(vm.text());vm.terminal("netdhcp","NX17:DHCP_STARTED:3:")
            m=vm.wait_line(r"NX17:DHCP_FAILED:3:6:(\d+):(\d+):(\d+):(\d+):(\d+)",after=off,timeout=30)
            assert int(m[2])==3 and int(m[5])==1
            armed[0]=0
            vm.terminal("netip","NX17:DHCP_IP:0:6:3")
            time.sleep(.5)
            assert len(xids)==3 and not errors and not unexpected,(errors,unexpected)
        finally:
            stop.set();vm.close();parent.close();th.join(2)
            # Failure evidence must be retained too (previously the journal
            # was written only after every assertion had passed).
            (out/"native-dhcp-wire.json").write_text(json.dumps({"firmware_pre_exit_frames":firmware_frames,
                "post_exit_packet_hex":frames,"unexpected":unexpected,"errors":errors,
                "events":records,"xids":xids},indent=2)+"\n")
        # No adapter must refuse, preserving a clean idle result.
        absent=VM(root,disk,state,firmware,vars_template,"native-dhcp-absent",out)
        try:
            absent.wait("NX02:FRAMEBUFFER_DONE");absent.key("5");absent.wait("NX02:VIEW:4")
            absent.terminal("netdhcp","NX17:DHCP_UNAVAILABLE:3")
            absent.terminal("netip","NX17:DHCP_IP:0:7:0")
        finally:absent.close()
    print("R17 actual QEMU generic E1000 DORA/ARP, stale/wrong-peer refusal, NAK, timeout, prior-DMA/absent adapter refusal and DMA teardown: PASS")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("disk","state","out"):p.add_argument(name,type=Path)
    p.add_argument("--firmware",type=Path,default=Path("/usr/share/OVMF/OVMF_CODE_4M.fd"))
    p.add_argument("--vars",type=Path,default=Path("/usr/share/OVMF/OVMF_VARS_4M.fd"))
    a=p.parse_args();run(a.disk,a.state,a.out,a.firmware,a.vars)

"""Host C protocol vs independent packet builder and exact state/lease oracle."""
import ctypes as C
import argparse,random,json
from host_dhcp import *
P=C.POINTER(C.c_uint8)
class Config(C.Structure):
    _fields_=[(s,C.c_uint32) for s in ("address","mask","router","dns","server","lease_seconds")]
class State(C.Structure):
    _fields_=[(s,C.c_uint64) for s in ("seq","started","phase_start","last_send","lease_tick")]+[(s,C.c_uint32) for s in ("xid","status","attempts","tx","rx","ignored","diagnostic","dma_stopped")]+[(s,C.c_uint8*6) for s in ("mac","server_mac","gateway_mac")]+[("pad",C.c_uint8*2),("candidate",Config),("lease",Config)]
def buf(data):return (C.c_uint8*len(data)).from_buffer_copy(data)
def run(lib):
    l=C.CDLL(lib)
    S=C.POINTER(State);U=C.c_uint32;T=C.c_uint64
    for name,args,ret in [("begin",[S,P,U,T],C.c_int),("frame",[S,T,P,U],U),("sent",[S,T],C.c_int),("receive",[S,P,U,T],U),("deadline",[S,T],U),("receipt_valid",[S,T],C.c_int),("fail",[S,U],U)]:
        f=getattr(l,"nx_dhcp_"+name);f.argtypes=args;f.restype=ret
    begin,frame,sent,receive,deadline,valid,fail=[getattr(l,"nx_dhcp_"+a) for a in ("begin","frame","sent","receive","deadline","receipt_valid","fail")]
    r=random.Random(83041);counts={"transactions":0,"hostile":0,"truncation":0,"timer":0,"random_frames":0}
    def send(s,t):
        out=(C.c_uint8*1514)();n=frame(s,t,out,len(out));assert n in (60,342);assert sent(s,t)==1
        return bytes(out[:n])
    def rx(s,p,t):return receive(s,buf(p),len(p),t)
    for case in range(120):
        mac=b"\x02"+r.randbytes(5);xid=r.getrandbits(32) or 1
        subnet=(10<<24)|((case%250+1)<<16);prefix=16+case%15;mask=(0xffffffff<<(32-prefix))&0xffffffff
        address=subnet+2;router=subnet+1;server=subnet+3 if prefix<=30 else router;dns=ip("10.100.0.53")
        lease=60+case*10;t=1000+case*30
        kwargs=dict(address=address,mask=mask,router=router,server=server,dns=dns,lease=lease)
        s=State();assert begin(s,buf(mac),xid,t);offer=reply(mac,xid,**kwargs)
        assert rx(s,offer,t)==1;assert s.ignored==1
        wire=send(s,t);x,fields=parse_client(wire,mac);assert x==xid and fields[53]==b"\x01" and 50 not in fields
        assert not frame(s,t+99,buf(bytes(1514)),1514);assert not sent(s,t+99)
        hostile=[reply(mac,xid^1,**kwargs),reply(mac,xid,frag=0x2000,**kwargs),reply(mac,xid,source_ip=router+8,**kwargs),
                 reply(mac,xid,chaddr=b"\x02"+r.randbytes(5),**kwargs),reply(mac,xid,dest_mac=b"\x02"+r.randbytes(5),**kwargs),
                 reply(mac,xid,**(kwargs|{"mask":0xffffff01})),reply(mac,xid,**(kwargs|{"router":address})),
                 reply(mac,xid,options=b"\x35\x01\x02\x36\x04"+ipv(server)+b"\x34\x01\x01\xff",**kwargs)]
        opt=opts(2,server,address,mask,router,dns,lease)
        hostile.extend([reply(mac,xid,options=opt[:-1]+tlv(53,b"\x02")+b"\xff",**kwargs),
                        reply(mac,xid,options=opt+b"\x01",**kwargs),reply(mac,xid,options=opt[:-1],**kwargs),
                        reply(mac,xid,options=opt[:-1]+b"\xff\x01\x04\x00",**kwargs)])
        bad=bytearray(offer);bad[-1]^=1;hostile.append(bytes(bad))
        for p in hostile:
            assert rx(s,p,t+1)==1 and not s.candidate.address;counts["hostile"]+=1
        for n in range(len(offer)):
            assert rx(s,offer[:n],t+1)==1, n;counts["truncation"]+=1
        for _ in range(100):
            assert rx(s,r.randbytes(r.randrange(1515)),t+1)==1;counts["random_frames"]+=1
        assert rx(s,offer,t+2)==2
        wire=send(s,t+2);x,fields=parse_client(wire,mac);assert x==xid and fields[53]==b"\x03" and fields[50]==ipv(address) and fields[54]==ipv(server)
        for p in (reply(mac,xid,5,source_mac=GATEWAY_MAC,**kwargs),reply(mac,xid,5,**(kwargs|{"address":router})),reply(mac,xid,5,**(kwargs|{"dns":dns+1}))):
            assert rx(s,p,t+3)==2 and not s.lease.address;counts["hostile"]+=1
        assert rx(s,reply(mac,xid,5,**kwargs),t+3)==3
        assert not valid(s,t+3);wire=send(s,t+3)
        assert wire[:22]==BROADCAST+mac+b"\x08\x06\x00\x01\x08\x00\x06\x04\x00\x01" and wire[28:32]==ipv(address) and wire[38:42]==ipv(router)
        assert rx(s,arp(mac,address,router+1),t+4)==3;counts["hostile"]+=1
        assert rx(s,arp(mac,address,router),t+4)==4
        assert not valid(s,t+4);s.dma_stopped=1
        assert valid(s,t+4) and not valid(s,t+3+lease*100)
        assert tuple(getattr(s.lease,z) for z,_ in Config._fields_)==(address,mask,router,dns,server,lease)
        assert bytes(s.gateway_mac)==GATEWAY_MAC and s.tx==3
        counts["transactions"]+=1
    s=State();mac=bytes.fromhex("025400123456");xid=42
    assert begin(s,buf(mac),xid,1000);send(s,1000)
    assert deadline(s,999)==6;counts["timer"]+=1
    assert begin(s,buf(mac),xid+1,2000);send(s,2000);send(s,2100);send(s,2200)
    assert not frame(s,2300,buf(bytes(1514)),1514);assert deadline(s,2599)==1 and deadline(s,2600)==6;counts["timer"]+=1
    assert begin(s,buf(mac),xid,3000);send(s,3000);assert rx(s,reply(mac,xid),3001)==2;send(s,3001)
    assert rx(s,reply(mac,xid,6),3002)==5 and not s.lease.address;counts["hostile"]+=1
    assert begin(s,buf(mac),xid+1,4000);send(s,4000);assert fail(s,8)==8 and not valid(s,4000)
    print(json.dumps(counts,sort_keys=True));return counts
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("lib");a=p.parse_args();run(a.lib)
